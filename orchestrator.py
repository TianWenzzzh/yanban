"""研伴 Leader 编排器。

流程：自然语言任务 → LLM 分解为子任务 JSON（指定 Partner+输入）→ asyncio.gather 并发下发
→ 各子任务独立状态机轮询（含 awaiting-input 自动补参重试一次）→ LLM 聚合最终 Markdown 报告。

AIP 契约：与 Partner 之间走标准 AIP Direct RPC（AipRpcClient）。
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import tomllib

from acps_sdk.aip import AipRpcClient, TaskState, TextDataItem

from llm import LLMError, chat, chat_json

POLL_INTERVAL = 2.0
SUBTASK_TIMEOUT = 300.0


@dataclass
class SubTaskResult:
    partner: str
    state: str = "pending"
    output: str = ""
    error: str = ""
    duration_ms: int = 0
    rpc_calls: int = 0


@dataclass
class OrchestrationResult:
    task_id: str
    query: str
    status: str = "running"  # running | completed | failed
    plan: list[dict] = field(default_factory=list)
    subresults: list[SubTaskResult] = field(default_factory=list)
    final_report: str = ""
    error: str = ""
    started_at: float = 0.0
    finished_at: float = 0.0


def load_partners(config_path: Path) -> tuple[list[dict], str]:
    raw = tomllib.loads(config_path.read_text(encoding="utf-8"))
    return raw.get("partner", []), raw.get("leader", {}).get("aic", "yanban-leader")


DECOMPOSE_SYSTEM = (
    "你是科研任务编排助手。把用户的科研需求分解为 1-4 个可并发执行的子任务。"
    "可用的 Partner 及能力：\n{partner_hints}\n"
    '严格输出 JSON 数组：[{{"partner": "<partner名>", "input": "<给该Partner的完整任务文本>"}}]。'
    "input 必须是自包含的（Partner 看不到原对话），需要网页就显式给出 URL，需要数据就说明用示例数据。"
    "只输出 JSON，不要任何其他文字。"
)

AGGREGATE_SYSTEM = (
    "你是科研报告撰写专家。把多个 Partner 的产出整合为一份结构化 Markdown 报告："
    "## 摘要（3 句内）→ ## 主要发现（按主题归纳，标明来自哪个 Partner）→ ## 结论与建议。"
    "忠实于 Partner 产出内容，不要编造；某子任务失败则在该主题下注明数据缺失。"
)


class Orchestrator:
    def __init__(self, partners_config: Path) -> None:
        self.partners, self.leader_aic = load_partners(partners_config)
        self._hints = "\n".join(f"- {p['name']}: {p['skill_hint']}" for p in self.partners)
        self._endpoints = {p["name"]: p["endpoint"] for p in self.partners}
        self.tasks: dict[str, OrchestrationResult] = {}

    # ── 对外入口 ─────────────────────────────────────────────────────────

    async def submit(self, query: str) -> str:
        task_id = f"orch-{uuid.uuid4().hex[:10]}"
        result = OrchestrationResult(task_id=task_id, query=query, started_at=asyncio.get_event_loop().time())
        self.tasks[task_id] = result
        asyncio.create_task(self._run(result))
        return task_id

    async def get(self, task_id: str) -> OrchestrationResult | None:
        return self.tasks.get(task_id)

    # ── 内部流程 ─────────────────────────────────────────────────────────

    async def _run(self, result: OrchestrationResult) -> None:
        try:
            result.plan = await self._decompose(result.query)
        except LLMError as exc:
            # 分解失败降级：整句发给文献 Partner
            result.plan = [{"partner": "literature", "input": result.query}]
            result.error = f"分解降级：{exc}"
        except Exception as exc:  # noqa: BLE001
            result.status = "failed"
            result.error = f"分解异常：{exc}"
            result.finished_at = asyncio.get_event_loop().time()
            return

        results = await asyncio.gather(*(self._run_subtask(st) for st in result.plan))
        result.subresults = list(results)

        try:
            result.final_report = await self._aggregate(result)
            result.status = "completed"
        except Exception as exc:  # noqa: BLE001
            result.status = "failed"
            result.error = f"聚合失败：{exc}"
        result.finished_at = asyncio.get_event_loop().time()

    async def _decompose(self, query: str) -> list[dict]:
        prompt = DECOMPOSE_SYSTEM.format(partner_hints=self._hints) + f"\n\n用户需求：{query}"
        plan = await chat_json(prompt, system="你是严谨的 JSON 输出器。", temperature=0.2, max_tokens=1024)
        if not isinstance(plan, list) or not plan:
            raise LLMError("分解结果不是非空数组")
        valid = []
        for st in plan[:4]:
            if isinstance(st, dict) and st.get("partner") in self._endpoints:
                raw_input = st.get("input")
                if isinstance(raw_input, dict):
                    # 模型把 input 包成 {"task": "..."} / {"query": "..."} 时提取字段
                    raw_input = raw_input.get("task") or raw_input.get("query") or raw_input.get("input") or ""
                if isinstance(raw_input, str) and raw_input.strip():
                    valid.append({"partner": st["partner"], "input": raw_input.strip()})
        if not valid:
            raise LLMError("分解结果无有效子任务")
        return valid

    async def _run_subtask(self, st: dict) -> SubTaskResult:
        partner, text = st["partner"], st["input"]
        sub = SubTaskResult(partner=partner)
        endpoint = self._endpoints[partner]
        session_id, task_id = f"s-{uuid.uuid4().hex[:8]}", f"t-{uuid.uuid4().hex[:8]}"
        client = AipRpcClient(partner_url=endpoint, leader_id=self.leader_aic, identity_binding_enabled=False)
        import time

        t0 = time.monotonic()
        try:
            task = await asyncio.wait_for(
                client.start_task(session_id=session_id, task_id=task_id, user_input=text),
                timeout=SUBTASK_TIMEOUT,
            )
            sub.rpc_calls += 1
            deadline = time.monotonic() + SUBTASK_TIMEOUT
            # 轮询过程态；awaiting-input 自动补一次"请按已知信息执行，缺失参数用合理默认值"
            while task.status.state in (TaskState.Accepted, TaskState.Working) and time.monotonic() < deadline:
                await asyncio.sleep(POLL_INTERVAL)
                task = await asyncio.wait_for(client.get_task(task_id=task_id, session_id=session_id), timeout=60)
                sub.rpc_calls += 1
            if task.status.state == TaskState.AwaitingInput:
                # 代答必须携带原任务全文，避免 Partner 的缺参判定仍然命中
                task = await asyncio.wait_for(
                    client.continue_task(
                        task_id=task_id,
                        session_id=session_id,
                        user_input=f"Leader 代答，原任务全文：{text}\n（缺失参数请用研究领域的合理默认值直接执行，并在结果中注明假设。）",
                    ),
                    timeout=120,
                )
                sub.rpc_calls += 1
                while task.status.state in (TaskState.Accepted, TaskState.Working) and time.monotonic() < deadline:
                    await asyncio.sleep(POLL_INTERVAL)
                    task = await asyncio.wait_for(client.get_task(task_id=task_id, session_id=session_id), timeout=60)
                    sub.rpc_calls += 1
            sub.state = str(task.status.state)
            if task.status.state == TaskState.AwaitingCompletion:
                sub.output = self._collect_products(task)
                task = await asyncio.wait_for(client.complete_task(task_id=task_id, session_id=session_id), timeout=60)
                sub.rpc_calls += 1
                sub.state = str(task.status.state)
            elif task.status.state != TaskState.Completed:
                sub.error = self._collect_data_items(task) or f"终态 {task.status.state}"
        except asyncio.TimeoutError:
            sub.state = "timeout"
            sub.error = "子任务超时"
        except Exception as exc:  # noqa: BLE001
            sub.state = "failed"
            sub.error = str(exc)
        finally:
            sub.duration_ms = int((time.monotonic() - t0) * 1000)
            await client.close()
        return sub

    @staticmethod
    def _collect_products(task: Any) -> str:
        parts: list[str] = []
        for p in task.products or []:
            for item in p.dataItems or []:
                if isinstance(item, TextDataItem) and item.text:
                    parts.append(item.text)
        return "\n\n".join(parts)

    @staticmethod
    def _collect_data_items(task: Any) -> str:
        parts: list[str] = []
        for item in (task.status.dataItems if task.status else None) or []:
            if isinstance(item, TextDataItem) and item.text:
                parts.append(item.text)
        return "\n".join(parts)

    async def _aggregate(self, result: OrchestrationResult) -> str:
        blocks = []
        for i, sub in enumerate(result.subresults, 1):
            plan = result.plan[i - 1] if i - 1 < len(result.plan) else {}
            body = sub.output or f"（无产出：{sub.error}）"
            blocks.append(
                f"### 子任务{i}（partner={sub.partner}，状态={sub.state}，耗时={sub.duration_ms}ms，RPC={sub.rpc_calls}）\n"
                f"任务：{plan.get('input', '')[:150]}\n\n{body[:4000]}"
            )
        prompt = "\n\n".join(blocks)
        return await chat(
            f"用户原始需求：{result.query}\n\n各 Partner 产出：\n{prompt}",
            system=AGGREGATE_SYSTEM,
            temperature=0.3,
            max_tokens=3000,
        )
