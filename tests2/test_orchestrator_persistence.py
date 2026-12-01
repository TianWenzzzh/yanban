"""P0：编排账本 / 重启恢复的离线集成测试（fake Partner，不碰真实库/网络）。"""
from __future__ import annotations

import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest
from acps_sdk.aip import TaskState, TextDataItem
from fastapi.testclient import TestClient

import leader
import orchestrator as orchestrator_module
from orchestrator import Orchestrator, OrchestrationResult, SubTaskResult
from orchestrator_store import OrchestratorStore
from quality_gate import GateReport

ROOT = Path(__file__).resolve().parents[1]
PLAN = [
    {"key": "literature", "partner": "literature", "input": "检索 A", "depends": []},
    {"key": "writing", "partner": "writing", "input": "写作 B", "depends": ["literature"]},
]


def make_task(state: TaskState, output: str | None = None):
    products = []
    if output is not None:
        products = [SimpleNamespace(dataItems=[TextDataItem(text=output)])]
    return SimpleNamespace(status=SimpleNamespace(state=state, dataItems=[]), products=products)


class FakeClient:
    """只实现 `_run_subtask` 需要的 AIP 面；所有调用都记账。"""

    def __init__(self, *, get_task_result=None, get_task_error=None, start_output="OUT-START"):
        self.start_calls: list[tuple[str, str, str]] = []
        self.get_calls: list[tuple[str, str]] = []
        self.complete_calls: list[str] = []
        self.closed = False
        self._get_task_result = get_task_result
        self._get_task_error = get_task_error
        self._start_output = start_output
        self.last_task_id = ""

    async def start_task(self, *, session_id: str, task_id: str, user_input: str):
        self.start_calls.append((session_id, task_id, user_input))
        self.last_task_id = task_id
        return make_task(TaskState.AwaitingCompletion, self._start_output)

    async def get_task(self, *, task_id: str, session_id: str):
        self.get_calls.append((task_id, session_id))
        if self._get_task_error is not None:
            raise self._get_task_error
        return self._get_task_result

    async def continue_task(self, *, task_id: str, session_id: str, user_input: str):
        return make_task(TaskState.AwaitingCompletion, "OUT-CONTINUED")

    async def complete_task(self, *, task_id: str, session_id: str):
        self.complete_calls.append(task_id)
        return make_task(TaskState.Completed)

    async def close(self):
        self.closed = True


@pytest.fixture()
def store(tmp_path: Path):
    s = OrchestratorStore(tmp_path / "orch.db")
    yield s
    s.close()


@pytest.fixture()
def make_orch(store: OrchestratorStore, monkeypatch):
    monkeypatch.setattr(Orchestrator, "_gateway_tool_ids", staticmethod(lambda _url: []))

    def _make(client_factory=None):
        return Orchestrator(ROOT / "partners.toml", store=store, client_factory=client_factory)

    return _make


async def test_submit_persists_and_dedupes_client_request_id(make_orch, store: OrchestratorStore):
    orch = make_orch()
    calls: list[str] = []

    async def fake_run(result):
        calls.append(result.task_id)

    orch._run = fake_run
    tid1 = await orch.submit("第一问", client_request_id="req-1")
    tid2 = await orch.submit("第二问", client_request_id="req-1")
    await asyncio.sleep(0)
    assert tid1 == tid2
    assert len(calls) == 1
    assert len(store.list_tasks()) == 1
    row = store.get_task(tid1)
    assert row["query"] == "第一问"
    assert row["status"] == "queued"


async def test_resume_skips_completed_stage_and_runs_pending(make_orch, store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.update_task("t1", plan_json=PLAN, status="running")
    store.upsert_stage("t1", "literature", partner="literature", input="检索 A",
                       state="completed", output="OUT-A", duration_ms=5)
    store.upsert_stage("t1", "writing", partner="writing", input="写作 B", state="pending")

    orch = make_orch()
    calls: list[str] = []

    async def fake_subtask(st: dict) -> SubTaskResult:
        key = st["_stage_key"]
        calls.append(key)
        return SubTaskResult(partner=st["partner"], state="completed",
                             output="OUT-B", stage_key=key, duration_ms=7)

    orch._run_subtask = fake_subtask
    subs = await orch._execute_plan(PLAN, task_id="t1", prior=store.stages_by_key("t1"))
    assert calls == ["writing"]
    assert [s.state for s in subs] == ["completed", "completed"]
    assert subs[0].output == "OUT-A"
    stage = store.stages_by_key("t1")["writing"]
    assert stage["state"] == "completed"
    assert stage["output"] == "OUT-B"


async def test_resume_inflight_completes_task(make_orch, store: OrchestratorStore, monkeypatch):
    store.create_or_get_task("t1", "q")
    store.update_task("t1", plan_json=PLAN, status="running")
    store.upsert_stage("t1", "literature", partner="literature", input="检索 A",
                       state="completed", output="OUT-A")
    store.upsert_stage("t1", "writing", partner="writing", input="写作 B", state="pending")

    orch = make_orch()
    calls: list[str] = []

    async def fake_subtask(st: dict) -> SubTaskResult:
        calls.append(st["_stage_key"])
        return SubTaskResult(partner=st["partner"], state="completed", output="OUT-B",
                             stage_key=st["_stage_key"])

    async def fake_aggregate(result):
        return "REPORT"

    async def fake_gate(query, report):
        return report, GateReport(enabled=False, final_verdict="test")

    orch._run_subtask = fake_subtask
    orch._aggregate = fake_aggregate
    monkeypatch.setattr(orchestrator_module, "run_gate", fake_gate)

    await orch.resume_inflight()
    await orch.wait_resume()

    assert calls == ["writing"]
    row = store.get_task("t1")
    assert row["status"] == "completed"
    assert row["final_report"] == "REPORT"
    assert store.stages_by_key("t1")["writing"]["state"] == "completed"


async def test_completed_task_is_not_resumed(make_orch, store: OrchestratorStore):
    store.create_or_get_task("done", "q")
    store.update_task("done", status="completed", plan_json=PLAN)
    orch = make_orch()
    calls: list[str] = []

    async def fake_subtask(st: dict) -> SubTaskResult:
        calls.append(st["_stage_key"])
        return SubTaskResult(partner=st["partner"], state="completed")

    orch._run_subtask = fake_subtask
    await orch.resume_inflight()
    await orch.wait_resume()
    assert calls == []
    assert store.get_task("done")["status"] == "completed"


async def test_all_failed_stage_marks_task_failed_and_skips_downstream(make_orch, store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.update_task("t1", plan_json=PLAN, status="running")
    store.upsert_stage("t1", "literature", partner="literature", input="检索 A", state="pending")
    store.upsert_stage("t1", "writing", partner="writing", input="写作 B", state="pending")

    orch = make_orch()

    async def fake_subtask(st: dict) -> SubTaskResult:
        return SubTaskResult(partner=st["partner"], state="failed", error="模拟失败",
                             stage_key=st["_stage_key"])

    orch._run_subtask = fake_subtask
    result = OrchestrationResult(task_id="t1", query="q", plan=PLAN)
    result.subresults = await orch._execute_plan(PLAN, task_id="t1", prior=store.stages_by_key("t1"))
    await orch._finish(result)

    stages = store.stages_by_key("t1")
    assert stages["literature"]["state"] == "failed"
    assert stages["writing"]["state"] == "skipped"
    row = store.get_task("t1")
    assert row["status"] == "failed"
    assert "失败" in row["error"] or "failed" in row["error"].lower()


async def test_partner_still_holds_task_does_not_start_again(make_orch, store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.upsert_stage("t1", "literature", partner="literature", input="检索 A",
                       state="running", attempts=1, rpc_task_id="rpc-old", rpc_session_id="sess-old")
    fake = FakeClient(get_task_result=make_task(TaskState.AwaitingCompletion, "OUT-RESUMED"))
    orch = make_orch(client_factory=lambda _endpoint, _aic: fake)

    sub = await orch._run_subtask({
        "partner": "literature", "input": "检索 A", "_task_id": "t1",
        "_stage_key": "literature", "_resume_stage": store.stages_by_key("t1")["literature"],
    })
    assert fake.start_calls == []
    assert len(fake.get_calls) == 1 and fake.get_calls[0][0] == "rpc-old"
    assert "completed" in sub.state.lower()
    stage = store.stages_by_key("t1")["literature"]
    assert stage["state"] == "completed"
    assert stage["output"] == "OUT-RESUMED"
    assert stage["rpc_task_id"] == "rpc-old"


def test_leader_reads_task_and_events_from_db_after_restart(make_orch, store: OrchestratorStore,
                                                           monkeypatch):
    store.create_or_get_task("t1", "q")
    store.update_task("t1", status="completed", plan_json=PLAN, final_report="REPORT",
                      gate_json={"enabled": False, "rounds": [], "final_verdict": "test"})
    store.upsert_stage("t1", "literature", partner="literature", input="检索 A",
                       state="completed", output="OUT-A", rpc_calls=2)
    store.append_event("t1", "task_completed")

    orch = make_orch()
    monkeypatch.setattr(leader, "Orchestrator", lambda _config: orch)
    with TestClient(leader.app) as client:
        task_resp = client.get("/task/t1")
        assert task_resp.status_code == 200
        body = task_resp.json()
        assert body["status"] == "completed"
        assert body["final_report"] == "REPORT"
        assert body["subresults"][0]["state"] == "completed"
        assert body["subresults"][0]["rpc_calls"] == 2

        list_resp = client.get("/tasks?status=completed")
        assert list_resp.status_code == 200
        assert [t["id"] for t in list_resp.json()["items"]] == ["t1"]

        events_resp = client.get("/task/t1/events")
        assert events_resp.status_code == 200
        assert [e["kind"] for e in events_resp.json()["items"]] == ["task_completed"]


async def test_lost_partner_task_restarts_with_recovery_note(make_orch, store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.upsert_stage("t1", "literature", partner="literature", input="检索 A",
                       state="running", attempts=1, rpc_task_id="rpc-lost", rpc_session_id="sess-lost")
    fake = FakeClient(get_task_error=RuntimeError("task not found"), start_output="OUT-NEW")
    orch = make_orch(client_factory=lambda _endpoint, _aic: fake)

    sub = await orch._run_subtask({
        "partner": "literature", "input": "检索 A", "_task_id": "t1",
        "_stage_key": "literature", "_resume_stage": store.stages_by_key("t1")["literature"],
    })
    assert len(fake.start_calls) == 1
    assert "恢复" in fake.start_calls[0][2] or "中断" in fake.start_calls[0][2]
    assert "completed" in sub.state.lower()
    stage = store.stages_by_key("t1")["literature"]
    assert stage["state"] == "completed"
    assert stage["attempts"] == 2
    assert stage["rpc_task_id"] == fake.last_task_id
    assert stage["output"] == "OUT-NEW"
