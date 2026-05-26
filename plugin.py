"""Ruby Bridge ????????"""

from __future__ import annotations

import asyncio
import time
from typing import Any, cast

import httpx
from mofox_wire import CoreSink, MessageEnvelope

from src.app.plugin_system.api.log_api import get_logger
from src.core.components.base import BaseAdapter, BasePlugin
from src.core.components.loader import register_plugin
from src.kernel.concurrency import get_task_manager

from .config import RubyAdapterConfig

logger = get_logger("ruby_adapter")


class RubyBridgeAdapter(BaseAdapter):
    """?? HTTP ? Ruby ?????????"""

    adapter_name = "ruby_bridge_adapter"
    adapter_version = "0.1.0"
    adapter_description = "Ruby Bridge HTTP Adapter"
    platform = "ruby"

    def __init__(self, core_sink: CoreSink, plugin: RubyAdapterPlugin | None = None, **kwargs: Any) -> None:
        """???????"""
        super().__init__(core_sink, plugin=plugin, **kwargs)
        self._poll_task_info: Any | None = None
        self._stop_polling = False

    async def on_adapter_loaded(self) -> None:
        """???????"""
        self._stop_polling = False
        tm = get_task_manager()
        self._poll_task_info = tm.create_task(
            self._poll_bridge_loop(),
            name="ruby_adapter_poll_loop",
            daemon=True,
        )
        logger.info("RubyBridgeAdapter ???????")

    async def on_adapter_unloaded(self) -> None:
        """???????"""
        self._stop_polling = True
        if self._poll_task_info is not None:
            tm = get_task_manager()
            try:
                tm.cancel_task(self._poll_task_info.task_id)
            except Exception as exc:
                logger.warning(f"????????: {exc}")
            self._poll_task_info = None
        logger.info("RubyBridgeAdapter ???")

    async def _poll_bridge_loop(self) -> None:
        """??? Ruby Bridge ???????"""
        while not self._stop_polling:
            try:
                config = self._get_config()
                if not config.plugin.enabled:
                    await asyncio.sleep(1.0)
                    continue

                timeout_ms = max(int(config.bridge.poll_interval_seconds * 1000), 100)
                payload = await self._bridge_get("/poll", params={"timeoutMs": timeout_ms, "max": 20})
                events = payload.get("events", [])

                if isinstance(events, list):
                    for event in events:
                        if not isinstance(event, dict):
                            continue
                        envelope = await self.from_platform_message(event)
                        if envelope is not None:
                            await self.core_sink.send(envelope)

            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.warning(f"?? Ruby Bridge ??: {exc}")

            sleep_seconds = self._get_config().bridge.poll_interval_seconds
            await asyncio.sleep(max(sleep_seconds, 0.1))

    def _get_config(self) -> RubyAdapterConfig:
        """???????"""
        if not self.plugin or not self.plugin.config:
            raise RuntimeError("RubyAdapterConfig ???")
        return cast(RubyAdapterConfig, self.plugin.config)

    def _build_headers(self) -> dict[str, str]:
        """?? HTTP ????"""
        headers: dict[str, str] = {}
        config = self._get_config()
        token = config.bridge.token.strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    async def _bridge_get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """?? Ruby Bridge GET ???"""
        config = self._get_config()
        url = f"{config.bridge.base_url.rstrip('/')}{path}"
        timeout = config.bridge.request_timeout_seconds
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(url, params=params or {}, headers=self._build_headers())
            response.raise_for_status()
            data = response.json()
            return data if isinstance(data, dict) else {}

    async def _bridge_post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        """?? Ruby Bridge POST ???"""
        config = self._get_config()
        url = f"{config.bridge.base_url.rstrip('/')}{path}"
        timeout = config.bridge.request_timeout_seconds
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(url, json=payload, headers=self._build_headers())
            response.raise_for_status()
            data = response.json()
            return data if isinstance(data, dict) else {}

    async def from_platform_message(self, raw: Any) -> MessageEnvelope | None:  # type: ignore[override]
        """? Ruby ????? MessageEnvelope?"""
        if not isinstance(raw, dict):
            return None

        text = str(raw.get("text", "")).strip()
        if not text:
            return None

        message_id = str(raw.get("messageId", raw.get("message_id", ""))).strip() or str(int(time.time() * 1000))
        user_id = str(raw.get("userId", raw.get("user_id", "unknown")))
        group_id = str(raw.get("groupId", raw.get("group_id", ""))).strip()

        message_info: dict[str, Any] = {
            "platform": self.platform,
            "message_id": message_id,
            "time": float(raw.get("timestamp", time.time())),
            "user_info": {
                "platform": self.platform,
                "user_id": user_id,
                "nickname": str(raw.get("nickname", "ruby_user")),
            },
        }
        if group_id:
            message_info["group_info"] = {
                "platform": self.platform,
                "group_id": group_id,
                "name": str(raw.get("groupName", "ruby_group")),
            }

        envelope: MessageEnvelope = {
            "direction": "incoming",  # type: ignore[typeddict-item]
            "message_info": message_info,
            "message_segment": {
                "type": "text",
                "data": text,
            },
            "raw_message": raw,  # type: ignore[typeddict-item]
        }
        return envelope

    def _segment_to_text(self, segment: Any) -> str:
        """???????????"""
        if isinstance(segment, list):
            text_parts = [self._segment_to_text(item) for item in segment]
            return "".join(text_parts)

        if not isinstance(segment, dict):
            return str(segment)

        seg_type = str(segment.get("type", "text"))
        data = segment.get("data", "")

        if seg_type == "text":
            return str(data)
        if seg_type == "seglist" and isinstance(data, list):
            return "".join(self._segment_to_text(item) for item in data)
        if seg_type == "at":
            return f"@{data}"
        if seg_type in {"image", "audio", "video"}:
            return f"[{seg_type}]"
        if seg_type == "command":
            return f"[command]{data}"
        if seg_type == "adapter_command":
            return "[adapter_command]"
        return str(data)

    async def _send_platform_message(self, envelope: MessageEnvelope) -> None:  # type: ignore[override]
        """?????????? Ruby Bridge?"""
        message_info = envelope.get("message_info", {})
        segment = envelope.get("message_segment", {})
        content_text = self._segment_to_text(segment)

        group_info = message_info.get("group_info", {}) if isinstance(message_info, dict) else {}
        user_info = message_info.get("user_info", {}) if isinstance(message_info, dict) else {}

        payload = {
            "platform": self.platform,
            "target": {
                "groupId": str(group_info.get("group_id", "")),
                "userId": str(user_info.get("user_id", "")),
            },
            "content": {
                "type": "text",
                "text": content_text,
            },
            "source": {
                "messageId": str(message_info.get("message_id", "")),
            },
        }

        await self._bridge_post("/send", payload)

    async def get_bot_info(self) -> dict[str, Any]:  # type: ignore[override]
        """?? Bot ???"""
        config = self._get_config()
        try:
            data = await self._bridge_get("/bot-info")
            return {
                "bot_id": str(data.get("botId", config.bot.bot_id)),
                "bot_name": str(data.get("botName", config.bot.bot_name)),
                "platform": str(data.get("platform", config.bot.platform)),
            }
        except Exception:
            return {
                "bot_id": config.bot.bot_id,
                "bot_name": config.bot.bot_name,
                "platform": config.bot.platform,
            }


@register_plugin
class RubyAdapterPlugin(BasePlugin):
    """Ruby Bridge Adapter ??????"""

    plugin_name = "ruby_adapter"
    plugin_description = "?? HTTP ? Ruby ??????????"
    plugin_version = "0.1.0"
    configs = [RubyAdapterConfig]

    def get_components(self) -> list[type]:
        """??????????"""
        return [RubyBridgeAdapter]
