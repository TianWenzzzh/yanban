"""上游 MCP Server 注册表与连接治理（网关 v1.1 核心）。

职责：
- 按 config.toml 管理多个上游 MCP Server（stdio / streamable-http）
- 每个上游一个专属 owner task（anyio cancel scope 限制）+ 探活循环
- 失联自动"撤架"（从聚合 ACS 中移除该 server 的工具），恢复自动"上架"
- 聚合工具目录：`{ns}__{tool}` 全局唯一，反向解析路由到对应 session
"""

from __future__ import annotations

import asyncio
import contextlib
import os
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from gateway.translator import tools_to_acs

GATEWAY_NAME = "研伴·MCP工具网关"
GATEWAY_DESC = (
    "MCP↔AIP 协议适配网关：把多个上游 MCP Server 的工具零改动翻译为 AIP 国标 Partner 能力，"
    "自动生成 ACS、命名空间隔离、失联自动撤架。梧桐平台上的 Leader 智能体发现本网关后，"
    "即可通过 AIP 任务调用整个 MCP 工具生态。"
)


@dataclass
class ServerSpec:
    ns: str
    transport: str  # stdio | http
    description: str = ""
    command: str = ""
    args: list[str] = field(default_factory=list)
    env: dict[str, str] = field(default_factory=dict)
    url: str = ""
    include_tools: list[str] = field(default_factory=list)  # 工具白名单（空=全部上架）
    exclude_tools: list[str] = field(default_factory=list)  # 工具黑名单（优先于白名单）


@dataclass
class ServerState:
    spec: ServerSpec
    online: bool = False
    tools: dict[str, Any] = field(default_factory=dict)  # tool.name -> Tool
    error: str = ""


class McpRegistry:
    def __init__(self, config_path: Path, endpoint_url: str, gateway_aic: str) -> None:
        raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
        self.specs: list[ServerSpec] = [self._parse(s) for s in raw.get("server", [])]
        self.probe_interval = float(raw.get("gateway", {}).get("probe_interval_seconds", 30))
        self.states: dict[str, ServerState] = {s.ns: ServerState(spec=s) for s in self.specs}
        self._sessions: dict[str, Any] = {}
        self._owner_tasks: list[asyncio.Task] = []
        self._probe_task: asyncio.Task | None = None
        self._all_ready = asyncio.Event()
        self._shutdown = asyncio.Event()
        self._endpoint_url = endpoint_url
        self._gateway_aic = gateway_aic
        self._reload_event = asyncio.Event()

    @staticmethod
    def _parse(s: dict[str, Any]) -> ServerSpec:
        return ServerSpec(
            ns=str(s["ns"]),
            transport=str(s.get("transport", "stdio")),
            description=str(s.get("description", "")),
            command=str(s.get("command", "")),
            args=list(s.get("args", [])),
            env=dict(s.get("env", {})),
            url=str(s.get("url", "")),
            include_tools=[str(t) for t in s.get("include_tools", [])],
            exclude_tools=[str(t) for t in s.get("exclude_tools", [])],
        )

    # ── 生命周期 ────────────────────────────────────────────────────────────

    async def start(self) -> None:
        for state in self.states.values():
            self._owner_tasks.append(asyncio.create_task(self._owner(state), name=f"mcp-{state.spec.ns}"))
        self._probe_task = asyncio.create_task(self._probe_loop(), name="mcp-probe")
        await self._all_ready.wait()

    async def stop(self) -> None:
        self._shutdown.set()
        for t in self._owner_tasks + ([self._probe_task] if self._probe_task else []):
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await t

    async def _owner(self, state: ServerState) -> None:
        """单一任务持有该上游的 MCP 连接与重连循环。"""
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        spec = state.spec
        try:
            if spec.transport == "stdio":
                env = {**os.environ, **spec.env}
                # Windows 下子进程 PATH 里未必有 python/uvx；"python" 一律解析为当前解释器
                command = sys.executable if spec.command in ("python", "python3") else spec.command
                params = StdioServerParameters(command=command, args=spec.args, env=env)
                async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
                    await self._serve(state, session)
            elif spec.transport in ("http", "streamable-http"):
                from mcp.client.streamable_http import streamable_http_client

                async with streamable_http_client(spec.url) as ctx:
                    # SDK 2.x 返回 (read, write[, get_session_id])，按实际长度解包
                    read, write = ctx[0], ctx[1]
                    async with ClientSession(read, write) as session:
                        await self._serve(state, session)
            else:
                raise ValueError(f"transport {spec.transport!r} 不支持")
        except Exception as exc:  # noqa: BLE001
            # anyio 会把真实异常包成 ExceptionGroup，解开取根因便于排障
            while isinstance(exc, BaseExceptionGroup) and exc.exceptions:
                exc = exc.exceptions[0]
            state.online = False
            state.error = f"{type(exc).__name__}: {exc}"
            state.tools.clear()
            self._sessions.pop(spec.ns, None)
            self._reload_event.set()
            self._all_ready.set()
            print(f"[registry] 上游 {spec.ns} 不可用并已撤架: {state.error}", file=sys.stderr, flush=True)

    async def _serve(self, state: ServerState, session: Any) -> None:
        """握手 → 上架 → 周期探活（由 _owner 的连接上下文调用）。"""
        await session.initialize()
        self._sessions[state.spec.ns] = session
        await self._refresh(state, session)
        self._all_ready.set()
        while not self._shutdown.is_set():
            await asyncio.sleep(self.probe_interval)
            await self._refresh(state, session)

    async def _refresh(self, state: ServerState, session: Any) -> None:
        """list_tools 探活：成功→上架并刷新工具表；失败→抛异常进入撤架。"""
        result = await session.list_tools()
        new_tools = {t.name: t for t in result.tools}
        # 工具白/黑名单过滤（黑名单优先）：控制生态规模与暴露面
        if state.spec.exclude_tools:
            new_tools = {n: t for n, t in new_tools.items() if n not in state.spec.exclude_tools}
        if state.spec.include_tools:
            new_tools = {n: t for n, t in new_tools.items() if n in state.spec.include_tools}
        changed = set(new_tools) != set(state.tools)
        state.tools = new_tools
        if not state.online or changed:
            state.online = True
            state.error = ""
            self._reload_event.set()
            print(f"[registry] 上游 {state.spec.ns} 在线，{len(new_tools)} 工具: {sorted(new_tools)}", flush=True)

    async def _probe_loop(self) -> None:
        """观测撤架信号并通知 ACS 重建（owner 内部的 refresh 已做探活，这里只做信号消费）。"""
        while not self._shutdown.is_set():
            with contextlib.suppress(asyncio.TimeoutError):
                await asyncio.wait_for(self._reload_event.wait(), timeout=5)
            self._reload_event.clear()

    # ── 查询面 ─────────────────────────────────────────────────────────────

    def online_states(self) -> list[ServerState]:
        return [s for s in self.states.values() if s.online]

    def all_tools(self) -> dict[str, tuple[ServerState, Any]]:
        """聚合目录：完整 skill id（ns__tool）→ (server, Tool)。"""
        catalog: dict[str, tuple[ServerState, Any]] = {}
        for state in self.online_states():
            for tool_name, tool in state.tools.items():
                catalog[f"{state.spec.ns}__{tool_name}"] = (state, tool)
        return catalog

    def resolve(self, skill_id: str) -> tuple[ServerState, Any] | None:
        """支持完整 id（ns__tool）或裸工具名（唯一时）。"""
        catalog = self.all_tools()
        if skill_id in catalog:
            return catalog[skill_id]
        bare = [(k, v) for k, v in catalog.items() if k.split("__", 1)[1] == skill_id]
        if len(bare) == 1:
            return bare[0][1]
        return None

    async def call(self, ns: str, tool_name: str, arguments: dict[str, Any]) -> Any:
        session = self._sessions.get(ns)
        if session is None:
            raise RuntimeError(f"上游 {ns} 不在线")
        return await session.call_tool(tool_name, arguments)

    def build_acs(self) -> dict[str, Any]:
        """按当前在线上游重建聚合 ACS（失联的自动不在列，即'撤架'）。"""
        import datetime as _dt

        skills = []
        for state in self.online_states():
            acs_one = tools_to_acs(
                agent_name=GATEWAY_NAME,
                description=GATEWAY_DESC,
                server_ns=state.spec.ns,
                tools=list(state.tools.values()),
                endpoint_url=self._endpoint_url,
                aic=self._gateway_aic,
            )
            skills.extend(acs_one["skills"])
        return {
            "aic": self._gateway_aic,
            "active": True,
            "lastModifiedTime": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "protocolVersion": "02.02",
            "name": GATEWAY_NAME,
            "description": GATEWAY_DESC
            + " 当前聚合上游："
            + "、".join(f"{s.spec.ns}（{len(s.tools)} 工具）" for s in self.online_states()),
            "version": "1.1.0",
            "provider": {"organization": "研伴科研协作团队", "department": "", "url": "", "license": ""},
            "securitySchemes": {"mtls": {"type": "mutualTLS", "description": "智能体间mTLS双向认证"}},
            "endPoints": [{"url": self._endpoint_url, "transport": "JSONRPC", "security": [{"mtls": []}]}],
            "capabilities": {"streaming": False, "notification": False, "messageQueue": []},
            "defaultInputModes": ["text/plain", "application/json"],
            "defaultOutputModes": ["text/plain", "application/json"],
            "skills": skills,
        }
