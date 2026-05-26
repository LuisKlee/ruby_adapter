"""{Lang} Adapter ???????"""

from __future__ import annotations

from typing import ClassVar

from src.core.components.base.config import BaseConfig, Field, SectionBase, config_section


class {Lang}AdapterConfig(BaseConfig):
    """{Lang} Adapter ???"""

    config_name: ClassVar[str] = "config"
    config_description: ClassVar[str] = "{Lang} Bridge ?????"

    @config_section("plugin", title="????", tag="plugin", order=0)
    class PluginSection(SectionBase):
        enabled: bool = Field(default=True, description="???? {Lang} ???", label="?????", tag="plugin", order=0)
        config_version: str = Field(default="0.1.0", description="??????", label="????", disabled=True, tag="plugin", order=1)

    @config_section("bridge", title="{Lang} Bridge", tag="network", order=10)
    class BridgeSection(SectionBase):
        base_url: str = Field(default="http://127.0.0.1:18087", description="{Lang} Bridge ????", label="Bridge ??", placeholder="http://127.0.0.1:18087", tag="network", order=0)
        token: str = Field(default="", description="??????", label="Bridge Token", input_type="password", placeholder="??", tag="security", order=1)
        poll_interval_seconds: float = Field(default=1.0, description="???????", label="????", ge=0.1, le=30.0, step=0.1, input_type="slider", tag="network", order=2)
        request_timeout_seconds: float = Field(default=10.0, description="???????", label="????", ge=1.0, le=120.0, step=1.0, input_type="slider", tag="network", order=3)

    @config_section("bot", title="Bot ??", tag="user", order=20)
    class BotSection(SectionBase):
        bot_id: str = Field(default="ruby-bot", description="Bot ID", label="Bot ID", tag="user", order=0)
        bot_name: str = Field(default="Ruby Bridge Bot", description="Bot ??", label="Bot ??", tag="user", order=1)
        platform: str = Field(default="ruby", description="????", label="??", tag="user", order=2)

    plugin: PluginSection = Field(default_factory=PluginSection)
    bridge: BridgeSection = Field(default_factory=BridgeSection)
    bot: BotSection = Field(default_factory=BotSection)
