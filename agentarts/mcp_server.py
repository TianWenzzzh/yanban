"""AgentArts 可接入的 MCP 工具服务（Streamable HTTP）。

启动：
    cd code/yanban
    uv run python -m agentarts.mcp_server

公网暴露时必须同时设置 AGENTARTS_MCP_HOST=0.0.0.0 和 AGENTARTS_MCP_TOKEN，
否则进程会拒绝启动，避免无鉴权工具被直接访问。
"""

from __future__ import annotations

import os
import secrets

import uvicorn
from mcp.server.mcpserver import MCPServer
from starlette.responses import JSONResponse

from agentarts import tools

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8043
DEFAULT_PATH = "/mcp"


def _env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    if not raw:
        return default
    return raw in {"1", "true", "yes", "on"}


class BearerAuthMiddleware:
    """为 Streamable HTTP MCP 加一层最小 Bearer 校验；健康检查放行。"""

    def __init__(self, app, token: str, exempt_paths: set[str] | None = None) -> None:
        self.app = app
        self.token = token
        self.exempt_paths = exempt_paths or set()

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http" or scope.get("path") in self.exempt_paths:
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers") or [])
        supplied = headers.get(b"authorization", b"").decode("latin-1")
        expected = f"Bearer {self.token}"
        if not secrets.compare_digest(supplied, expected):
            response = JSONResponse({"detail": "unauthorized"}, status_code=401)
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


def create_server() -> MCPServer:
    server = MCPServer(
        name="yanban-evidence-tools",
        title="研伴科研证据工具",
        description="检索真实学术文献，并核对结论是否有原文依据。",
        version="0.1.0",
        instructions=(
            "先用 search_literature 获取论文清单；写作后调用 ground_claims，"
            "把带 [n] 引用标记的结论回连到论文原文或摘要。"
            "ground_claims 返回 coverage、true_gap 与逐句 rows；没有依据的结论必须如实标记。"
        ),
    )

    @server.tool(
        name="search_literature",
        description="检索真实学术文献（Crossref/arXiv/OpenAlex/Semantic Scholar），返回结构化论文清单。",
    )
    async def search_literature(query: str, limit: int = 8, year_from: int | None = None) -> dict:
        return await tools.search_literature(query, limit=limit, year_from=year_from)

    @server.tool(
        name="ground_claims",
        description="核对带 [n] 引用标记的结论能否在给定论文原文/摘要中找到依据；返回逐句台账。",
    )
    async def ground_claims(text: str, papers: list[dict], bilingual: bool = False) -> dict:
        return tools.ground_claims(text, papers, bilingual=bilingual)

    @server.custom_route("/health", methods=["GET"])
    async def health(_request) -> JSONResponse:
        return JSONResponse({"status": "ok", "service": "yanban-agentarts-mcp"})

    return server


def build_app():
    host = os.environ.get("AGENTARTS_MCP_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
    token = os.environ.get("AGENTARTS_MCP_TOKEN", "").strip()
    if host not in {"127.0.0.1", "localhost", "::1"} and not token:
        raise SystemExit(
            "拒绝启动：AGENTARTS_MCP_HOST 不是本机地址时必须设置 AGENTARTS_MCP_TOKEN"
        )
    server = create_server()
    app = server.streamable_http_app(
        streamable_http_path=os.environ.get("AGENTARTS_MCP_PATH", DEFAULT_PATH).strip() or DEFAULT_PATH,
        json_response=_env_bool("AGENTARTS_MCP_JSON", False),
        stateless_http=_env_bool("AGENTARTS_MCP_STATELESS", False),
        host=host,
    )
    if token:
        app = BearerAuthMiddleware(app, token, exempt_paths={"/health"})
    return app


app = build_app()


def main() -> None:
    uvicorn.run(
        app,
        host=os.environ.get("AGENTARTS_MCP_HOST", DEFAULT_HOST),
        port=int(os.environ.get("AGENTARTS_MCP_PORT", DEFAULT_PORT)),
        log_level=os.environ.get("AGENTARTS_MCP_LOG_LEVEL", "info"),
    )


if __name__ == "__main__":
    main()
