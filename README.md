# Ruby Adapter 插件

这是一个独立目录的 Neo-MoFox 适配器插件，用于把 Ruby 服务接入现有插件系统。

## 目录结构

- plugin.py：Python 侧 Adapter（继承 BaseAdapter）
- config.py：插件配置定义
- manifest.json：插件声明
- ruby_bridge/：Ruby 侧桥接服务示例

## 工作方式

1. Ruby 服务通过 POST /ingest 写入平台事件。
2. Python Adapter 定时调用 GET /poll 拉取事件，转换为 MessageEnvelope 推给 Core。
3. Core 下发消息后，Adapter 调用 POST /send 转发给 Ruby 服务。

## 使用步骤

```bash
cd plugins/multilingual_adapters/ruby_adapter/ruby_bridge
```

```bash
uv run main.py
```

- config/plugins/ruby_adapter/config.toml
- bridge.base_url 默认是 http://127.0.0.1:18087

```bash
curl -X POST http://127.0.0.1:18087/ingest -H "Content-Type: application/json" -d '{"messageId":"m-1","userId":"u-1","text":"hello from ruby"}'
```
