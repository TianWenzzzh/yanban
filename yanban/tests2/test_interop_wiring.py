"""B4 trace 与 Leader/协议演示的真实接线回归；全程假客户端、零外网。"""
from __future__ import annotations

import asyncio
import re
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import companion.db as db
from companion import interop_trace
from companion.api import router as companion_router


@pytest.fixture()
def traced_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "interop.db")
    monkeypatch.setattr(db, "_CONN", None)
    yield db.get_conn()
    if db._CONN is not None:
        db._CONN.close()
        db._CONN = None


def _aip_task(session_id, task_id, state):
    return SimpleNamespace(
        sessionId=session_id,
        taskId=task_id,
        status=SimpleNamespace(state=state, dataItems=[]),
        products=[SimpleNamespace(dataItems=[])],
    )


def _completed_task(session_id="s-response", task_id="t-response"):
    from acps_sdk.aip import TaskState

    return _aip_task(session_id, task_id, TaskState.Completed)


def _install_aip_demo(monkeypatch, respond):
    import acps_sdk.aip as aip
    import leader

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def start_task(self, **kwargs):
            return await respond("start_task", kwargs)

        async def complete_task(self, **kwargs):
            return await respond("complete_task", kwargs)

        async def close(self):
            pass

    class FakeOrchestrator:
        leader_aic = "yanban-leader"
        _endpoints = {"mcp_gateway": "http://127.0.0.1:8021/rpc"}

    monkeypatch.setattr(aip, "AipRpcClient", FakeClient)
    monkeypatch.setattr(leader, "orch", FakeOrchestrator())


def _install_a2a_demo(monkeypatch, respond):
    import httpx
    import leader

    class FakeResponse:
        status_code = 200

        def __init__(self, payload):
            self.payload = payload

        def json(self):
            return self.payload

    class FakeHttp:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            return FakeResponse({"url": "http://127.0.0.1:8021/"})

        async def post(self, url, json):
            return FakeResponse(await respond(json))

    class FakeOrchestrator:
        _endpoints = {"mcp_gateway": "http://127.0.0.1:8021/rpc"}

    monkeypatch.setattr(httpx, "AsyncClient", FakeHttp)
    monkeypatch.setattr(leader, "orch", FakeOrchestrator())


@pytest.mark.parametrize("close_error", [None, RuntimeError("close failed")])
def test_orchestrator_persists_ui_and_aip_ids_without_guessing_other_protocols(
    traced_db, tmp_path, monkeypatch, close_error
):
    import aip_slow
    import orchestrator

    config = tmp_path / "partners.toml"
    config.write_text(
        '[[partner]]\nname = "literature"\nendpoint = "http://127.0.0.1:9/rpc"\n'
        'skill_hint = "文献检索"\n[leader]\naic = "yanban-leader"\n',
        encoding="utf-8",
    )

    class FakeClient:
        def __init__(self, endpoint, leader_id):
            self.endpoint = endpoint

        async def start_task(self, **kwargs):
            self.ids = (kwargs["session_id"], kwargs["task_id"])
            return _completed_task(*self.ids)

        async def close(self):
            if close_error is not None:
                raise close_error

    monkeypatch.setattr(aip_slow, "make_slow_client", FakeClient)

    async def decompose(_query):
        return [{"partner": "literature", "input": "检索文献"}]

    async def aggregate(_result):
        return "报告"

    async def gate(_query, _report):
        return _report, SimpleNamespace(to_dict=lambda: {})

    orch = orchestrator.Orchestrator(config)
    monkeypatch.setattr(orch, "_decompose", decompose)
    monkeypatch.setattr(orch, "_aggregate", aggregate)
    monkeypatch.setattr(orchestrator, "run_gate", gate)

    async def scenario():
        task_id = await orch.submit("检索文献")
        result = await orch.get(task_id)
        for _ in range(200):
            if result.status != "running":
                break
            await asyncio.sleep(0.005)
        assert result.status == "completed"
        return task_id, result

    task_id, result = asyncio.run(scenario())
    sub = result.subresults[0]
    assert sub.aip_session_id and sub.aip_task_id
    rows = interop_trace.list_traces(traced_db, ui_task_id=task_id)
    stage_rows = [row for row in rows if row["stage_key"] == sub.stage_key]
    assert [row["event_type"] for row in stage_rows] == ["start", "finish"]
    assert stage_rows[-1]["status"] == "succeeded"
    assert {row["aip_session_id"] for row in stage_rows} == {sub.aip_session_id}
    assert {row["aip_task_id"] for row in stage_rows} == {sub.aip_task_id}
    assert {row["evidence_kind"] for row in stage_rows} == {"loopback"}
    assert all(row["amp_task_id"] is None and row["a2a_task_id"] is None
               and row["wutong_task_id"] is None for row in stage_rows)
    summary = interop_trace.summarize(traced_db, ui_task_id=task_id)
    assert all(item["incomplete"] is False for item in summary)


@pytest.mark.parametrize(("method", "field"), [
    ("start_task", "taskId"),
    ("start_task", "sessionId"),
    ("get_task", "taskId"),
    ("get_task", "sessionId"),
    ("rescue_get_task", "taskId"),
    ("rescue_get_task", "sessionId"),
    ("continue_task", "taskId"),
    ("continue_task", "sessionId"),
    ("complete_task", "taskId"),
    ("complete_task", "sessionId"),
])
def test_orchestrator_rejects_each_mismatched_aip_response_and_keeps_both_ids(
    traced_db, tmp_path, monkeypatch, method, field
):
    import aip_slow
    import orchestrator
    from acps_sdk.aip import TaskState

    config = tmp_path / "partners.toml"
    config.write_text(
        '[[partner]]\nname = "literature"\nendpoint = "http://127.0.0.1:9/rpc"\n'
        'skill_hint = "文献检索"\n[leader]\naic = "yanban-leader"\n',
        encoding="utf-8",
    )
    states = {
        "start_task": TaskState.Completed,
        "get_task": TaskState.Completed,
        "rescue_get_task": TaskState.Completed,
        "continue_task": TaskState.Completed,
        "complete_task": TaskState.Completed,
    }
    calls = []
    get_calls = 0

    class FakeClient:
        def __init__(self, endpoint, leader_id):
            pass

        async def _respond(self, called_method, kwargs):
            nonlocal get_calls
            calls.append((called_method, kwargs))
            if called_method == "get_task":
                get_calls += 1
            state = states[called_method]
            if called_method == "start_task" and method != "start_task":
                state = {
                    "get_task": TaskState.Working,
                    "rescue_get_task": TaskState.AwaitingInput,
                    "continue_task": TaskState.AwaitingInput,
                    "complete_task": TaskState.AwaitingCompletion,
                }[method]
            if called_method == "continue_task" and method == "rescue_get_task":
                state = TaskState.Working
            response_session_id = kwargs["session_id"]
            response_task_id = kwargs["task_id"]
            targeted_response = called_method == method or (
                called_method == "get_task" and method == "rescue_get_task" and get_calls == 1
            )
            if targeted_response:
                if field == "sessionId":
                    response_session_id = "response-session"
                else:
                    response_task_id = "response-task"
            return SimpleNamespace(
                sessionId=response_session_id,
                taskId=response_task_id,
                status=SimpleNamespace(state=state, dataItems=[]),
                products=[],
            )

        async def start_task(self, **kwargs):
            return await self._respond("start_task", kwargs)

        async def get_task(self, **kwargs):
            return await self._respond("get_task", kwargs)

        async def continue_task(self, **kwargs):
            return await self._respond("continue_task", kwargs)

        async def complete_task(self, **kwargs):
            return await self._respond("complete_task", kwargs)

        async def close(self):
            pass

    monkeypatch.setattr(aip_slow, "make_slow_client", FakeClient)
    monkeypatch.setattr(orchestrator, "POLL_INTERVAL", 0)
    orch = orchestrator.Orchestrator(config)
    sub = asyncio.run(orch._run_subtask({
        "partner": "literature", "input": "检索文献",
        "_ui_task_id": "ui-aip-mismatch", "_stage_key": "dispatch",
    }))

    response_session_id = "response-session" if field == "sessionId" else sub.aip_session_id
    response_task_id = "response-task" if field == "taskId" else sub.aip_task_id
    assert calls[-1][0] == ("get_task" if method == "rescue_get_task" else method)
    assert sub.state == "unknown"
    assert sub.output == ""
    assert sub.aip_session_id in sub.error and sub.aip_task_id in sub.error
    assert response_session_id in sub.error and response_task_id in sub.error
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-aip-mismatch")
    assert [row["event_type"] for row in rows] == ["start", "finish"]
    assert rows[0]["aip_session_id"] == sub.aip_session_id
    assert rows[0]["aip_task_id"] == sub.aip_task_id
    assert rows[1]["aip_session_id"] == response_session_id
    assert rows[1]["aip_task_id"] == response_task_id
    assert rows[1]["parent_trace_id"] == rows[0]["trace_id"]
    assert rows[1]["status"] == "unknown"
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-aip-mismatch")[0]
    assert summary["task_ids"]["aip_session_id"] == sorted({
        sub.aip_session_id, response_session_id,
    })
    assert summary["task_ids"]["aip_task_id"] == sorted({sub.aip_task_id, response_task_id})
    assert summary["outcome"] == "pending"
    assert summary["incomplete"] is True


@pytest.mark.parametrize("failure", ["start_timeout", "get_timeout", "poll_deadline"])
def test_orchestrator_timeout_or_deadline_is_pending_not_failed_evidence(
    traced_db, tmp_path, monkeypatch, failure
):
    import aip_slow
    import orchestrator
    from acps_sdk.aip import TaskState

    config = tmp_path / "partners.toml"
    config.write_text(
        '[[partner]]\nname = "literature"\nendpoint = "http://127.0.0.1:9/rpc"\n'
        'skill_hint = "文献检索"\n[leader]\naic = "yanban-leader"\n',
        encoding="utf-8",
    )

    class FakeClient:
        def __init__(self, endpoint, leader_id):
            pass

        async def _working(self, kwargs):
            return SimpleNamespace(
                sessionId=kwargs["session_id"], taskId=kwargs["task_id"],
                status=SimpleNamespace(state=TaskState.Working, dataItems=[]), products=[],
            )

        async def start_task(self, **kwargs):
            if failure == "start_timeout":
                raise asyncio.TimeoutError
            return await self._working(kwargs)

        async def get_task(self, **kwargs):
            if failure == "get_timeout":
                raise asyncio.TimeoutError
            return await self._working(kwargs)

        async def close(self):
            pass

    monkeypatch.setattr(aip_slow, "make_slow_client", FakeClient)
    monkeypatch.setattr(orchestrator, "SUBTASK_TIMEOUT", 0.01)
    monkeypatch.setattr(orchestrator, "POLL_INTERVAL", 0.02 if failure == "poll_deadline" else 0)
    orch = orchestrator.Orchestrator(config)
    sub = asyncio.run(orch._run_subtask({
        "partner": "literature", "input": "检索文献",
        "_ui_task_id": "ui-aip-timeout", "_stage_key": "dispatch",
    }))

    assert sub.state == "pending"
    assert "远端终态" in sub.error
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-aip-timeout")
    assert [row["event_type"] for row in rows] == ["start", "finish"]
    assert rows[-1]["status"] == "pending"
    assert rows[-1]["parent_trace_id"] == rows[0]["trace_id"]
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-aip-timeout")[0]
    assert summary["outcome"] == "pending"
    assert summary["status_counts"]["failed"] == 0
    assert summary["status_counts"]["succeeded"] == 0
    assert summary["incomplete"] is True
    assert "missing_terminal" in summary["incomplete_reasons"]


def test_leader_task_response_exposes_the_same_aip_ids_as_the_trace(traced_db, monkeypatch):
    import leader
    import orchestrator

    task = orchestrator.OrchestrationResult(task_id="orch-api", query="检索", status="completed")
    task.subresults = [orchestrator.SubTaskResult(
        partner="literature", state="Completed", stage_key="dispatch",
        aip_session_id="s-leader", aip_task_id="t-leader",
    )]

    class FakeOrchestrator:
        leader_aic = "yanban-leader"
        partners = []
        _endpoints = {}

        async def get(self, task_id):
            return task if task_id == task.task_id else None

    monkeypatch.setattr(leader, "orch", FakeOrchestrator())
    response = TestClient(leader.app).get("/task/orch-api")
    assert response.status_code == 200
    row = response.json()["subresults"][0]
    assert (row["aip_session_id"], row["aip_task_id"]) == ("s-leader", "t-leader")


@pytest.mark.parametrize("close_error", [None, RuntimeError("close failed")])
def test_aip_demo_persists_its_explicit_session_and_task_ids(traced_db, monkeypatch, close_error):
    import acps_sdk.aip as aip
    import leader

    captured = {}

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def start_task(self, **kwargs):
            captured.update(kwargs)
            return _completed_task(kwargs["session_id"], kwargs["task_id"])

        async def close(self):
            if close_error is not None:
                raise close_error

    class FakeOrchestrator:
        leader_aic = "yanban-leader"
        _endpoints = {"mcp_gateway": "http://127.0.0.1:8021/rpc"}

    monkeypatch.setattr(aip, "AipRpcClient", FakeClient)
    monkeypatch.setattr(leader, "orch", FakeOrchestrator())
    response = TestClient(leader.app).get("/protocol/aip", params={"ui_task_id": "ui-proto-aip"})
    assert response.status_code == 200
    data = response.json()
    assert data["session_id"] == captured["session_id"]
    assert data["task_id"] == captured["task_id"]
    assert data["error"] == ""
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-proto-aip")
    assert [row["event_type"] for row in rows] == ["start", "finish"]
    assert {row["aip_session_id"] for row in rows} == {data["session_id"]}
    assert {row["aip_task_id"] for row in rows} == {data["task_id"]}
    assert all(row["amp_task_id"] is None and row["a2a_task_id"] is None for row in rows)
    assert rows[-1]["status"] == "succeeded"


@pytest.mark.parametrize("method", ["start_task", "complete_task"])
@pytest.mark.parametrize("field", ["sessionId", "taskId"])
def test_aip_demo_rejects_mismatched_ids_and_keeps_request_and_response(
    traced_db, monkeypatch, method, field
):
    from acps_sdk.aip import TaskState
    import leader

    calls = []

    async def respond(called_method, kwargs):
        calls.append((called_method, kwargs))
        state = (
            TaskState.AwaitingCompletion
            if called_method == "start_task" and method == "complete_task"
            else TaskState.Completed
        )
        response_session_id = kwargs["session_id"]
        response_task_id = kwargs["task_id"]
        if called_method == method:
            if field == "sessionId":
                response_session_id = "response-session"
            else:
                response_task_id = "response-task"
        return _aip_task(response_session_id, response_task_id, state)

    _install_aip_demo(monkeypatch, respond)
    response = TestClient(leader.app).get("/protocol/aip", params={"ui_task_id": "ui-aip-demo-mismatch"})
    assert response.status_code == 200
    data = response.json()
    request = calls[-1][1]
    response_session_id = "response-session" if field == "sessionId" else request["session_id"]
    response_task_id = "response-task" if field == "taskId" else request["task_id"]
    assert data["error"]
    assert data["result_text"] == ""
    assert data["session_id"] == request["session_id"]
    assert data["task_id"] == request["task_id"]
    assert request["session_id"] in data["error"] and request["task_id"] in data["error"]
    assert response_session_id in data["error"] and response_task_id in data["error"]
    assert [call[0] for call in calls] == (
        ["start_task"] if method == "start_task" else ["start_task", "complete_task"]
    )

    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-aip-demo-mismatch")
    assert [row["event_type"] for row in rows] == ["start", "finish"]
    assert (rows[0]["aip_session_id"], rows[0]["aip_task_id"]) == (
        request["session_id"], request["task_id"],
    )
    assert (rows[1]["aip_session_id"], rows[1]["aip_task_id"]) == (
        response_session_id, response_task_id,
    )
    assert rows[1]["parent_trace_id"] == rows[0]["trace_id"]
    assert rows[1]["status"] == "unknown"
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-aip-demo-mismatch")[0]
    assert summary["task_ids"]["aip_session_id"] == sorted({
        request["session_id"], response_session_id,
    })
    assert summary["task_ids"]["aip_task_id"] == sorted({request["task_id"], response_task_id})
    assert summary["outcome"] == "pending"
    assert summary["incomplete"] is True


@pytest.mark.parametrize("method", ["start_task", "complete_task"])
def test_aip_demo_timeout_is_pending_with_unconfirmed_remote_terminal(
    traced_db, monkeypatch, method
):
    from acps_sdk.aip import TaskState
    import leader

    async def respond(called_method, kwargs):
        if called_method == method:
            raise asyncio.TimeoutError("request timed out")
        return _aip_task(kwargs["session_id"], kwargs["task_id"], TaskState.AwaitingCompletion)

    _install_aip_demo(monkeypatch, respond)
    response = TestClient(leader.app).get("/protocol/aip", params={"ui_task_id": "ui-aip-demo-timeout"})
    assert response.status_code == 200
    data = response.json()
    assert "远端终态未确认" in data["error"]
    assert data["result_text"] == ""
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-aip-demo-timeout")
    assert [row["event_type"] for row in rows] == ["start", "finish"]
    assert rows[-1]["status"] == "pending"
    assert rows[-1]["parent_trace_id"] == rows[0]["trace_id"]
    assert (rows[-1]["aip_session_id"], rows[-1]["aip_task_id"]) == (
        rows[0]["aip_session_id"], rows[0]["aip_task_id"],
    )
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-aip-demo-timeout")[0]
    assert summary["outcome"] == "pending"
    assert summary["status_counts"]["failed"] == 0
    assert summary["incomplete"] is True
    assert "missing_terminal" in summary["incomplete_reasons"]


@pytest.mark.parametrize("method", ["start_task", "complete_task"])
def test_aip_demo_nonterminal_state_is_pending_not_failed(traced_db, monkeypatch, method):
    from acps_sdk.aip import TaskState
    import leader

    async def respond(called_method, kwargs):
        state = (
            TaskState.AwaitingCompletion
            if called_method == "start_task" and method == "complete_task"
            else TaskState.Working
        )
        return _aip_task(kwargs["session_id"], kwargs["task_id"], state)

    _install_aip_demo(monkeypatch, respond)
    response = TestClient(leader.app).get("/protocol/aip", params={"ui_task_id": "ui-aip-demo-pending"})
    assert response.status_code == 200
    data = response.json()
    assert "远端终态未确认" in data["error"]
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-aip-demo-pending")
    assert rows[-1]["status"] == "pending"
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-aip-demo-pending")[0]
    assert summary["outcome"] == "pending"
    assert summary["status_counts"]["failed"] == 0
    assert summary["incomplete"] is True


@pytest.mark.parametrize("state", ["failed", "rejected", "canceled"])
def test_aip_demo_definitive_unsuccessful_terminal_is_failed(traced_db, monkeypatch, state):
    from acps_sdk.aip import TaskState
    import leader

    task_state = TaskState[state.capitalize()]

    async def respond(called_method, kwargs):
        return _aip_task(kwargs["session_id"], kwargs["task_id"], task_state)

    _install_aip_demo(monkeypatch, respond)
    response = TestClient(leader.app).get("/protocol/aip", params={"ui_task_id": "ui-aip-demo-failed"})
    assert response.status_code == 200
    data = response.json()
    assert data["error"] == f"终态 {state}"
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-aip-demo-failed")
    assert rows[-1]["status"] == "failed"
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-aip-demo-failed")[0]
    assert summary["outcome"] == "failed"
    assert summary["incomplete"] is False


@pytest.mark.parametrize("matching_rpc_id", [True, False])
def test_a2a_demo_traces_each_attempt_and_returns_the_successful_explicit_ids(traced_db, monkeypatch, matching_rpc_id):
    import httpx
    import leader

    sent = []

    class FakeResponse:
        def __init__(self, payload, status_code=200):
            self.payload = payload
            self.status_code = status_code

        def json(self):
            return self.payload

    class FakeHttp:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            return FakeResponse({"url": "http://127.0.0.1:8021/"})

        async def post(self, url, json):
            sent.append((url, json))
            if len(sent) == 1:
                raise httpx.ConnectError("card address is not reachable")
            return FakeResponse({
                "jsonrpc": "2.0", "id": json["id"] if matching_rpc_id else "different-rpc-id",
                "result": {
                    "id": json["params"]["id"],
                    "sessionId": json["params"]["sessionId"],
                    "status": {"state": "completed"},
                    "artifacts": [{"parts": [{"type": "text", "text": "A2A 结果"}]}],
                },
            })

    class FakeOrchestrator:
        _endpoints = {"mcp_gateway": "http://127.0.0.1:8021/rpc"}

    monkeypatch.setattr(httpx, "AsyncClient", FakeHttp)
    monkeypatch.setattr(leader, "orch", FakeOrchestrator())
    response = TestClient(leader.app).get("/protocol/a2a", params={"ui_task_id": "ui-proto-a2a"})
    assert response.status_code == 200
    data = response.json()
    assert len(sent) == 2
    successful = sent[1][1]
    if matching_rpc_id:
        assert data["error"] == ""
        assert data["rpc_id"] == successful["id"]
        assert data["session_id"] == successful["params"]["sessionId"]
        assert data["task_id"] == successful["params"]["id"]
    else:
        assert re.search(r"JSON-RPC", data["error"])
        assert data["rpc_id"] is None
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-proto-a2a")
    assert [row["event_type"] for row in rows] == ["start", "finish", "start", "finish"]
    assert [row["status"] for row in rows] == [
        "started", "failed", "started", "succeeded" if matching_rpc_id else "failed",
    ]
    assert {row["a2a_task_id"] for row in rows} == {item[1]["params"]["id"] for item in sent}
    assert {row["rpc_id"] for row in rows} == {item[1]["id"] for item in sent}
    assert all(row["aip_task_id"] is None and row["amp_task_id"] is None for row in rows)
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-proto-a2a")[0]
    assert summary["incomplete"] is False
    assert summary["outcome"] == ("succeeded" if matching_rpc_id else "failed")


@pytest.mark.parametrize("field", ["id", "sessionId"])
def test_a2a_demo_rejects_mismatched_result_ids_and_keeps_both_sides(traced_db, monkeypatch, field):
    import httpx
    import leader

    sent = []

    class FakeResponse:
        status_code = 200

        def __init__(self, payload):
            self.payload = payload

        def json(self):
            return self.payload

    class FakeHttp:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            return FakeResponse({"url": "http://127.0.0.1:8021/"})

        async def post(self, url, json):
            sent.append(json)
            result = {
                "id": json["params"]["id"],
                "sessionId": json["params"]["sessionId"],
                "status": {"state": "completed"},
                "artifacts": [{"parts": [{"type": "text", "text": "A2A 结果"}]}],
            }
            result[field] = "response-task" if field == "id" else "response-session"
            return FakeResponse({"jsonrpc": "2.0", "id": json["id"], "result": result})

    class FakeOrchestrator:
        _endpoints = {"mcp_gateway": "http://127.0.0.1:8021/rpc"}

    monkeypatch.setattr(httpx, "AsyncClient", FakeHttp)
    monkeypatch.setattr(leader, "orch", FakeOrchestrator())
    response = TestClient(leader.app).get("/protocol/a2a", params={"ui_task_id": "ui-a2a-mismatch"})
    assert response.status_code == 200
    data = response.json()
    request = sent[0]
    response_task_id = "response-task" if field == "id" else request["params"]["id"]
    response_session_id = "response-session" if field == "sessionId" else request["params"]["sessionId"]
    assert "A2A" in data["error"]
    assert request["params"]["id"] in data["error"]
    assert request["params"]["sessionId"] in data["error"]
    assert response_task_id in data["error"] and response_session_id in data["error"]
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-a2a-mismatch")
    assert [row["event_type"] for row in rows] == ["start", "finish"]
    assert rows[0]["a2a_task_id"] == request["params"]["id"]
    assert rows[0]["a2a_session_id"] == request["params"]["sessionId"]
    assert rows[1]["a2a_task_id"] == response_task_id
    assert rows[1]["a2a_session_id"] == response_session_id
    assert rows[1]["rpc_id"] == request["id"]
    assert rows[1]["parent_trace_id"] == rows[0]["trace_id"]
    assert rows[1]["status"] == "unknown"
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-a2a-mismatch")[0]
    assert summary["task_ids"]["a2a_task_id"] == sorted({
        request["params"]["id"], response_task_id,
    })
    assert summary["task_ids"]["a2a_session_id"] == sorted({
        request["params"]["sessionId"], response_session_id,
    })
    assert summary["outcome"] == "pending"
    assert summary["incomplete"] is True


@pytest.mark.parametrize(("case", "state", "trace_status", "error_text"), [
    ("connect", None, "failed", "unreachable"),
    ("timeout", None, "pending", "远端终态未确认"),
    ("working", "working", "pending", "远端终态未确认"),
    ("input-required", "input-required", "pending", "远端终态未确认"),
    ("failed", "failed", "failed", "终态 failed"),
    ("rejected", "rejected", "failed", "终态 rejected"),
    ("canceled", "canceled", "failed", "终态 canceled"),
    ("rpc-error", None, "failed", "JSON-RPC"),
])
def test_a2a_demo_distinguishes_call_errors_identity_pending_and_remote_failure(
    traced_db, monkeypatch, case, state, trace_status, error_text
):
    import httpx
    import leader

    sent = []

    async def respond(payload):
        sent.append(payload)
        if case == "connect":
            raise httpx.ConnectError("unreachable")
        if case == "timeout":
            raise httpx.ReadTimeout(
                "timed out", request=httpx.Request("POST", "http://127.0.0.1:8021/"),
            )
        if case == "rpc-error":
            return {
                "jsonrpc": "2.0", "id": payload["id"],
                "error": {"code": -32601, "message": "method not found"},
            }
        return {
            "jsonrpc": "2.0", "id": payload["id"],
            "result": {
                "id": payload["params"]["id"],
                "sessionId": payload["params"]["sessionId"],
                "status": {"state": state},
                "artifacts": [],
            },
        }

    _install_a2a_demo(monkeypatch, respond)
    response = TestClient(leader.app).get("/protocol/a2a", params={"ui_task_id": "ui-a2a-demo-outcome"})
    assert response.status_code == 200
    data = response.json()
    assert error_text in data["error"]
    assert data["result_text"] == ""
    assert len(sent) == (2 if case == "connect" else 1)

    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-a2a-demo-outcome")
    assert [row["event_type"] for row in rows] == ["start", "finish"] * len(sent)
    assert all(row["status"] == trace_status for row in rows[1::2])
    assert all(
        finish["parent_trace_id"] == start["trace_id"]
        for start, finish in zip(rows[::2], rows[1::2])
    )
    request = sent[-1]
    assert rows[-1]["a2a_session_id"] == request["params"]["sessionId"]
    assert rows[-1]["a2a_task_id"] == request["params"]["id"]
    assert rows[-1]["rpc_id"] == request["id"]
    summary = interop_trace.summarize(traced_db, ui_task_id="ui-a2a-demo-outcome")[0]
    assert summary["outcome"] == trace_status
    if trace_status == "pending":
        assert summary["status_counts"]["failed"] == 0
        assert summary["incomplete"] is True
        assert "missing_terminal" in summary["incomplete_reasons"]
    else:
        assert summary["incomplete"] is False


def test_a2a_cancellation_closes_the_active_attempt_as_failed(traced_db, monkeypatch):
    import httpx
    import leader

    started = asyncio.Event()

    class FakeResponse:
        status_code = 200

        def json(self):
            return {"url": "http://127.0.0.1:8021/"}

    class FakeHttp:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url):
            return FakeResponse()

        async def post(self, url, json):
            started.set()
            await asyncio.Event().wait()

    class FakeOrchestrator:
        _endpoints = {"mcp_gateway": "http://127.0.0.1:8021/rpc"}

    monkeypatch.setattr(httpx, "AsyncClient", FakeHttp)
    monkeypatch.setattr(leader, "orch", FakeOrchestrator())

    async def scenario():
        pending = asyncio.create_task(leader.protocol_a2a(ui_task_id="ui-proto-cancel"))
        await asyncio.wait_for(started.wait(), timeout=1)
        pending.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pending

    asyncio.run(scenario())
    rows = interop_trace.list_traces(traced_db, ui_task_id="ui-proto-cancel")
    assert [row["event_type"] for row in rows] == ["start", "finish"]
    assert rows[-1]["status"] == "failed"
    assert rows[-1]["parent_trace_id"] == rows[0]["trace_id"]
    assert rows[-1]["a2a_task_id"] == rows[0]["a2a_task_id"]
    assert rows[-1]["rpc_id"] == rows[0]["rpc_id"]


def test_trace_query_api_marks_uncaptured_instead_of_inventing_a_chain(traced_db):
    app = FastAPI()
    app.include_router(companion_router.router)
    with TestClient(app) as client:
        response = client.get("/companion/interop/traces", params={"ui_task_id": "not-captured"})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["capture_status"] == "NOT_CAPTURED"
    assert data["records"] == []
    assert data["summary"] == []


def test_trace_query_api_returns_explicit_ids_and_rejects_bad_utc_window(traced_db):
    interop_trace.append_trace(
        traced_db,
        trace_id="tr-api",
        occurred_at="2026-11-01T00:00:00Z",
        ui_task_id="ui-api",
        aip_session_id="s-api",
        aip_task_id="t-api",
        stage_key="dispatch",
        system_key="leader",
        event_type="start",
        status="started",
        evidence_kind="loopback",
    )
    app = FastAPI()
    app.include_router(companion_router.router)
    with TestClient(app) as client:
        response = client.get("/companion/interop/traces", params={"ui_task_id": "ui-api"})
        bad = client.get("/companion/interop/traces", params={
            "start_at": "2026-11-02T00:00:00Z", "end_at": "2026-11-01T00:00:00Z",
        })
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["capture_status"] == "CAPTURED"
    assert data["records"][0]["aip_task_id"] == "t-api"
    assert data["summary"][0]["task_ids"]["aip_task_id"] == ["t-api"]
    assert data["summary"][0]["task_ids"]["wutong_task_id"] == []
    assert bad.status_code == 400
