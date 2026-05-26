# Ruby Adapter MOD 使用与开发指南

本文档面向开发者，说明如何在 Neo-MoFox 中使用和开发 Ruby Adapter 的 mod（模块化扩展能力）。

## 1. 适用范围

## 2. 术语说明

## 3. 目录与职责

目录位置：plugins/multilingual_adapters/ruby_adapter

- plugin.py：Python 侧适配器主入口
- config.py：配置定义
- manifest.json：插件元信息与组件声明
- ruby_bridge：Ruby 示例服务

## 4. 快速使用

### 4.1 启动 Ruby Bridge

```bash
cd plugins/multilingual_adapters/ruby_adapter/ruby_bridge
```

默认监听端口为 18087。

### 4.2 启动 Neo-MoFox

```bash
uv run main.py
```

### 4.3 配置检查

配置文件路径：config/plugins/ruby_adapter/config.toml

重点字段：

- bridge.base_url：Ruby Bridge 地址，默认 http://127.0.0.1:18087
- bridge.poll_interval_seconds：轮询间隔
- bridge.request_timeout_seconds：请求超时
- bridge.token：可选鉴权 token

### 4.4 发送测试事件

```bash
curl -X POST http://127.0.0.1:18087/ingest -H "Content-Type: application/json" -d '{"messageId":"m-1","userId":"u-1","text":"hello from ruby"}'
```

## 5. 当前接口契约

### 5.1 Ruby Bridge HTTP 接口

- GET /health：健康检查
- GET /bot-info：获取 bot 基本信息
- POST /ingest：写入平台事件队列
- GET /poll：批量拉取事件
- POST /send：接收 Python 侧下行消息

### 5.2 平台事件最小字段

- messageId
- userId
- text

### 5.3 Python 侧消息映射入口

- 上行映射：RubyBridgeAdapter.from_platform_message
- 下行映射：RubyBridgeAdapter._send_platform_message

## 6. 如何开发一个新 mod

## 7. 开发约束与建议

## 8. 常见问题排查

### 问题 1：看不到上行消息

1. Ruby 服务是否启动，health 是否返回 ok
2. bridge.base_url 是否配置正确
3. /ingest 是否成功入队
4. /poll 是否能拉到 events

### 问题 2：下行消息未发送

1. _send_platform_message 是否被触发
2. /send 是否收到请求

### 问题 3：配置修改未生效

1. 是否修改了正确路径下的 config.toml
2. 配置字段名是否与 config.py 定义一致

## 9. 推荐迭代路线

- 第 1 步：文本消息全链路稳定
- 第 2 步：图片/语音等多模态消息
- 第 3 步：平台鉴权、签名校验、重试策略
- 第 4 步：统一错误码与可观测性指标
