"""AgentArts 后端代理骨架。

前端只调用本服务，AgentArts 地址与密钥只从环境变量读取，不进入浏览器。
本代理按原样转发 JSON/SSE，不猜测 AgentArts 的请求字段；具体 payload 由前端/上层适配。
"""

from __future__ import annotations

import os
from urllib.parse import urlsplit

import httpx
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response, StreamingResponse

PREFIX = (os.environ.get("AGENTARTS_PROXY_PREFIX", "/agentarts").strip() or "/agentarts").rstrip("/")
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8042


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, str(default)))
    except ValueError:
        return default


def _auth_headers() -> dict[str, str]:
    key = os.environ.get("AGENTARTS_API_KEY", "").strip()
    if not key:
        return {}
    header = os.environ.get("AGENTARTS_AUTH_HEADER", "Authorization").strip() or "Authorization"
    scheme = os.environ.get("AGENTARTS_AUTH_SCHEME", "Bearer").strip()
    return {header: f"{scheme} {key}".strip()}


def _configured() -> bool:
    return bool(os.environ.get("AGENTARTS_API_URL", "").strip() and os.environ.get("AGENTARTS_API_KEY", "").strip())


def _upstream_label() -> str:
    raw = os.environ.get("AGENTARTS_API_URL", "").strip()
    if not raw:
        return ""
    parts = urlsplit(raw)
    return f"{parts.scheme}://{parts.netloc}" if parts.scheme and parts.netloc else "configured"


def _origins() -> list[str]:
    raw = os.environ.get("AGENTARTS_ALLOW_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [item.strip() for item in raw.split(",") if item.strip()]


app = FastAPI(title="研伴 AgentArts Demo Proxy", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins(),
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.get(f"{PREFIX}/health")
def health() -> dict:
    return {
        "status": "ok",
        "configured": _configured(),
        "upstream": _upstream_label(),
        "mode": "transparent-proxy",
    }


@app.post(f"{PREFIX}/invoke")
async def invoke(request: Request):
    upstream_url = os.environ.get("AGENTARTS_API_URL", "").strip()
    if not _configured():
        raise HTTPException(
            status_code=503,
            detail="AgentArts 未配置：请设置 AGENTARTS_API_URL 与 AGENTARTS_API_KEY",
        )

    body = await request.body()
    headers = {"Content-Type": request.headers.get("content-type", "application/json")}
    headers.update(_auth_headers())
    timeout = _env_float("AGENTARTS_TIMEOUT_S", 120.0)

    client = httpx.AsyncClient(timeout=timeout)
    upstream_request = client.build_request("POST", upstream_url, content=body, headers=headers)
    try:
        upstream = await client.send(upstream_request, stream=True)
    except httpx.HTTPError as exc:
        await client.aclose()
        raise HTTPException(status_code=502, detail=f"AgentArts upstream error: {type(exc).__name__}") from exc
    content_type = upstream.headers.get("content-type", "")

    if content_type.startswith("text/event-stream"):
        async def stream():
            try:
                async for chunk in upstream.aiter_raw():
                    yield chunk
            finally:
                await upstream.aclose()
                await client.aclose()

        return StreamingResponse(
            stream(),
            status_code=upstream.status_code,
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    content = await upstream.aread()
    await upstream.aclose()
    await client.aclose()
    media_type = content_type.split(";", 1)[0].strip() or "application/json"
    return Response(content=content, status_code=upstream.status_code, media_type=media_type)


@app.get(PREFIX or "/")
def index() -> JSONResponse:
    return JSONResponse(
        {
            "service": "yanban-agentarts-proxy",
            "health": f"{PREFIX}/health",
            "invoke": f"{PREFIX}/invoke",
            "note": "POST /invoke 会按原样转发请求体到 AGENTARTS_API_URL",
        }
    )


def main() -> None:
    uvicorn.run(
        "agentarts.proxy:app",
        host=os.environ.get("AGENTARTS_PROXY_HOST", DEFAULT_HOST),
        port=int(os.environ.get("AGENTARTS_PROXY_PORT", DEFAULT_PORT)),
        log_level=os.environ.get("AGENTARTS_PROXY_LOG_LEVEL", "info"),
    )


if __name__ == "__main__":
    main()
