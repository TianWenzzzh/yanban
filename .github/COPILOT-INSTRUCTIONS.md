# 给 AI 助手的项目上下文（必读）

你是「研伴」项目的开发助手。项目：基于 AIP 国标（GB/Z 185 / ACPs v2.2.0）的科研协作多智能体系统 + MCP↔AIP 协议适配网关，参加 2026 AIC 智能体互联算法主题赛（截止 2026-10-15）。

## 开始任何工作前
1. 读 `docs/HANDOFF.md` 最新一节（当前进度）
2. 读 `docs/DECISIONS.md`（架构红线，不许违反）
3. 读 `docs/TEAM-WORKFLOW.md`（协作协议）

## 系统速览
- `yanban/`：Leader 编排（orchestrator.py/leader.py，端口 8041，工作台 /ui）+ 5 科研 Partner（8031-8035）+ 质量闭环（quality_gate.py）+ SOP 模板（workflows.toml）
- `mcp-aip-gateway/`：MCP↔AIP 协议适配网关（8021，4 上游 17 工具，DESIGN.md 是设计文档）
- LLM：智谱 glm-4-flash（OpenAI 兼容，key 走 .env，**绝不入库**）

## 环境事实（Windows，全踩过坑）
- Python 依赖一律 `UV_DEFAULT_INDEX=https://mirrors.aliyun.com/pypi/simple/ uv ...`
- MCP SDK 2.x：FastMCP→MCPServer、snake_case、stdio 需单 owner task、initialize() 不可省
- 容器网络里服务间用 compose 服务名（YANBAN_NET=compose 时自动切换）
- 大文件下载走代理 http://127.0.0.1:33210（Clash，会抖动，重试即可）

## 完成工作后
更新 `docs/HANDOFF.md` 顶部（做了什么/怎么验证/下一步），commit + push。
