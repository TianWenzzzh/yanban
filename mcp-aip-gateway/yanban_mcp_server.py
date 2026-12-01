"""研伴 B2 文献库 stdio MCP 适配器。

复用主仓 companion.library.LIBRARY_TOOLS 的只读契约与 endpoint function，
不复制检索/读取实现。默认读取 ../yanban/data/yanban.db；YANBAN_DB_PATH 可
指向隔离数据库（测试使用）。文献库三个操作均为离线确定性读取，不调用模型。
"""
from __future__ import annotations

import json
import os
import sys
from functools import partial
from pathlib import Path

import anyio
import jsonschema
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

YANBAN_ROOT = Path(__file__).resolve().parent.parent / "yanban"
sys.path.insert(0, str(YANBAN_ROOT))

from companion import db, library  # noqa: E402

if db_path := os.environ.get("YANBAN_DB_PATH"):
    db.DB_PATH = Path(db_path)

_ENDPOINTS = {
    "library.search": library.library_search,
    "library.get": library.library_get,
    "library.annotations": library.library_annotations,
}
_SPECS = {spec["name"]: spec for spec in library.LIBRARY_TOOLS}
if set(_SPECS) != set(_ENDPOINTS) or any(
    _SPECS[name]["endpoint_function"] is not fn for name, fn in _ENDPOINTS.items()
):
    raise RuntimeError("研伴 LIBRARY_TOOLS 契约漂移：拒绝注册非预期或非只读工具")

_READ_ONLY = types.ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)
_TOOLS = [
    types.Tool(
        name=name,
        description=_SPECS[name]["description"],
        input_schema=_SPECS[name]["inputSchema"],
        annotations=_READ_ONLY,
    )
    for name in _ENDPOINTS
]


def _error(text: str) -> types.CallToolResult:
    return types.CallToolResult(
        content=[types.TextContent(type="text", text=text)],
        is_error=True,
    )


async def _list_tools(ctx, params) -> types.ListToolsResult:
    return types.ListToolsResult(tools=_TOOLS)


async def _call_tool(ctx, params) -> types.CallToolResult:
    name = params.name
    if name not in _ENDPOINTS:
        return _error(f"未知文献库工具: {name}")
    arguments = params.arguments or {}
    try:
        jsonschema.validate(arguments, _SPECS[name]["inputSchema"])
    except jsonschema.ValidationError as exc:
        return _error(f"参数不符合 {name} 契约: {exc.message}")
    try:
        result = await anyio.to_thread.run_sync(partial(_ENDPOINTS[name], **arguments))
        text = json.dumps(result, ensure_ascii=False, allow_nan=False)
    except Exception as exc:  # noqa: BLE001 — MCP 边界显式回传工具执行错误
        return _error(f"{name} 执行失败: {exc}")
    return types.CallToolResult(content=[types.TextContent(type="text", text=text)])


server = Server(
    "yanban-library",
    version="1.0.0",
    description="研伴 B2 开放文献库只读工具（真实 companion.library service）",
    on_list_tools=_list_tools,
    on_call_tool=_call_tool,
)


async def _run() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    anyio.run(_run)
