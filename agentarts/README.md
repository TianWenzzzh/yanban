# AgentArts 适配层

独立于现有 8041 Companion 的加法层，包含：

- `tools.py`：两个可复用工具，`search_literature` 与 `ground_claims`。
- `mcp_server.py`：把两个工具暴露为 Streamable HTTP MCP 服务。
- `proxy.py`：`/agentarts` 后端透明代理，AgentArts 密钥只留在服务端。

不改 `leader.py`、`orchestrator.py`、`partner_*.py` 的主流程，也不接管 8041。

## 安装

```bash
cd code/yanban
uv sync --extra agentarts
```

`agentarts` 是可选依赖组，不安装时 8041 原有功能不受影响。

## 启动 MCP 工具服务

本机调试：

```bash
cd code/yanban
uv run python -m agentarts.mcp_server
```

默认地址：`http://127.0.0.1:8043/mcp`，健康检查：`http://127.0.0.1:8043/health`。

公网给 AgentArts 调用时：

```bash
export AGENTARTS_MCP_HOST=0.0.0.0
export AGENTARTS_MCP_PORT=8043
export AGENTARTS_MCP_PATH=/mcp
export AGENTARTS_MCP_TOKEN='<随机长 token>'
uv run python -m agentarts.mcp_server
```

只要 `AGENTARTS_MCP_HOST` 不是本机地址且 `AGENTARTS_MCP_TOKEN` 为空，进程会拒绝启动。

AgentArts 侧创建 MCP 服务时填：

- 传输：Streamable HTTP
- URL：`https://<你的域名>/mcp`
- Header：`Authorization: Bearer <同一个 token>`

## 启动 /agentarts 后端代理

```bash
cd code/yanban
export AGENTARTS_API_URL='<AgentArts 发布后的应用 API 地址>'
export AGENTARTS_API_KEY='<AgentArts 调用密钥>'
uv run uvicorn agentarts.proxy:app --host 127.0.0.1 --port 8042
```

- 健康检查：`GET http://127.0.0.1:8042/agentarts/health`
- 透明转发：`POST http://127.0.0.1:8042/agentarts/invoke`
- 代理不猜测 AgentArts 的 JSON 字段，请求体会原样转发；SSE 也会原样透传。

密钥不要写进前端、SVG、README 或聊天记录，只通过环境变量注入。

公网暴露 `/agentarts` 之前，在 Caddy/Nginx 侧加 Basic Auth、IP 白名单或限流。代理本身只负责隐藏密钥，不提供终端用户鉴权。

## 测试

```bash
cd code/yanban
uv run pytest tests2/test_agentarts_tools.py -v
```

测试不调用真实模型，也不访问外网。

本机 Windows 若启动后检索全部失败并出现 `Invalid port: ':1]'`，先把 `NO_PROXY` 清掉再跑；这是本机代理变量格式问题，不是工具代码问题。

## 与 8041 的边界

- 8041 的 Companion / 全球校园展示版保持原样。
- 本目录单独起进程，建议用 Caddy 子路径 `/agentarts` 或独立端口对外。
- 若需要把 AgentArts 结果嵌入现有前端，只新增路由/页面，不改已有 `/companion` 路由。
