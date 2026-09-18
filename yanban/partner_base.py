"""研伴 Partner 通用基座：AIP RPC 骨架 + AMP + FastAPI 工厂。

各 Partner 只需实现 skill 函数（text, state) -> output）和可选的缺参判定。
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Awaitable, Callable

from acps_sdk.aip import Product, TaskCommand, TaskResult, TaskState, TextDataItem
from acps_sdk.aip.aip_rpc_server import (
    CommandHandlers,
    DefaultHandlers,
    TaskManager,
    add_aip_rpc_router,
)
from acps_sdk.amp import (
    AccessBody,
    AccessEmitter,
    AccessParticipant,
    AccessRequest,
    AccessResponse,
    ErrorInfo,
    HeartbeatEmitter,
)
from fastapi import FastAPI, Request

from acps_sdk.aip.access_status import status_from_rpc_response
from acps_sdk.aip.aip_rpc_model import RpcResponse
from acps_sdk.aip.aip_rpc_server import handle_rpc_request

AMP_LOG_DIR = Path(__file__).parent / "logs"
AMP_LOG_DIR.mkdir(parents=True, exist_ok=True)


def create_partner_app(
    *,
    name: str,
    aic: str,
    port: int,
    run_skill: Callable[[str], Awaitable[str]],
    needs_input: Callable[[str], bool] | None = None,
    input_hint: str = "请补充必要信息。",
    identity_binding: bool | None = None,  # None=按 YANBAN_IDENTITY_MODE（R21）；显式传值可覆盖
) -> FastAPI:
    if identity_binding is None:
        from identity_mode import identity_binding_enabled
        identity_binding = identity_binding_enabled()
    heartbeat = HeartbeatEmitter(AMP_LOG_DIR / f"amp_heartbeat_{name}.jsonl", aic=aic)
    access_emitter = AccessEmitter(AMP_LOG_DIR / f"amp_access_{name}.jsonl", aic=aic)
    hb_task: asyncio.Task | None = None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        nonlocal hb_task
        hb_task = asyncio.create_task(heartbeat.run_periodic(15), name=f"hb-{name}")
        yield
        hb_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await hb_task

    app = FastAPI(title=f"研伴·{name}", lifespan=lifespan)
    _original_inputs: dict[str, str] = {}

    def _sender(task: TaskResult) -> TaskResult:
        task.senderId = aic
        return task

    def _text_of(command: TaskCommand) -> str:
        for item in command.dataItems or []:
            if isinstance(item, TextDataItem):
                return item.text
        return ""

    async def on_start(command: TaskCommand, task: TaskResult | None) -> TaskResult:
        if task:
            return _sender(task)
        raw = _text_of(command)
        _original_inputs[command.taskId] = raw
        if needs_input and needs_input(raw):
            return _sender(TaskManager.create_task(
                command, initial_state=TaskState.AwaitingInput,
                data_items=[TextDataItem(text=input_hint)],
            ))
        task = TaskManager.create_task(command, initial_state=TaskState.Working)
        try:
            content = await run_skill(raw)
        except Exception as exc:  # noqa: BLE001
            return _sender(TaskManager.update_task_status(
                task.taskId, TaskState.Failed, data_items=[TextDataItem(text=f"能力执行失败：{exc}")],
            ))
        TaskManager.set_products(
            task.taskId,
            [Product(id=f"{name}-{task.taskId[:8]}", name=name, dataItems=[TextDataItem(text=content)])],
        )
        return _sender(TaskManager.update_task_status(task.taskId, TaskState.AwaitingCompletion))

    async def on_continue(command: TaskCommand, task: TaskResult) -> TaskResult:
        """awaiting-input → 补充信息与原始输入拼接后重新执行能力。"""
        TaskManager.add_command_to_history(task.taskId, command)
        combined = _original_inputs.get(command.taskId, "") + "\n" + _text_of(command)
        _original_inputs[command.taskId] = combined
        if needs_input and needs_input(combined):
            return _sender(TaskManager.update_task_status(
                task.taskId, TaskState.AwaitingInput,
                data_items=[TextDataItem(text=input_hint)],
            ))
        try:
            content = await run_skill(combined)
        except Exception as exc:  # noqa: BLE001
            return _sender(TaskManager.update_task_status(
                task.taskId, TaskState.Failed, data_items=[TextDataItem(text=f"能力执行失败：{exc}")],
            ))
        TaskManager.set_products(
            task.taskId,
            [Product(id=f"{name}-{task.taskId[:8]}", name=name, dataItems=[TextDataItem(text=content)])],
        )
        return _sender(TaskManager.update_task_status(task.taskId, TaskState.AwaitingCompletion))

    handlers = CommandHandlers(
        on_start=on_start,
        on_continue=on_continue,
        on_get=DefaultHandlers.get,
        on_cancel=DefaultHandlers.cancel,
        on_complete=DefaultHandlers.complete,
    )
    # 注意：不调用 add_aip_rpc_router（它会先注册 /rpc 抢路由），审计由下方自定义端点统一包装
    @app.post("/rpc", response_model=RpcResponse)
    async def rpc_endpoint(request: Request) -> RpcResponse:
        raw = await request.body()
        resp: RpcResponse | None = None
        error_info = None
        t0 = time.monotonic()
        try:
            resp = await handle_rpc_request(
                request, handlers, local_aic=aic, identity_binding_enabled=identity_binding,
            )
            code = status_from_rpc_response(resp)
        except Exception as exc:  # noqa: BLE001
            error_info = ErrorInfo(code=500, message=str(exc))
            raise
        finally:
            with contextlib.suppress(Exception):
                await access_emitter.emit(
                    AccessBody(
                        request=AccessRequest(method="rpc", url="/rpc", route="/rpc", bodySizeBytes=len(raw)),
                        response=AccessResponse(statusCode=code, bodySizeBytes=len(resp.model_dump_json()) if resp else 0),
                        caller=AccessParticipant(aic="yanban-leader", serviceName="yanban-leader"),
                        callee=AccessParticipant(aic=aic, serviceName=name),
                        error=error_info,
                        durationMs=int((time.monotonic() - t0) * 1000),
                    )
                )
        return resp

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "agent": name, "aic": aic}

    return app
