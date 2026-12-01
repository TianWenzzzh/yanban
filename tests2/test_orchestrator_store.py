"""P0：编排账本存储层的离线单元测试（不碰 data/yanban.db）。"""
from __future__ import annotations

import sqlite3
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import watchdog
from orchestrator_store import OrchestratorStore


@pytest.fixture()
def store(tmp_path: Path):
    s = OrchestratorStore(tmp_path / "orch.db")
    yield s
    s.close()


def test_schema_is_idempotent_and_keeps_existing_tables(tmp_path: Path):
    path = tmp_path / "orch.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE users (id TEXT PRIMARY KEY, name TEXT)")
    conn.execute("INSERT INTO users VALUES ('u1', 'alice')")
    conn.commit()
    conn.close()

    first = OrchestratorStore(path)
    first.close()
    second = OrchestratorStore(path)

    row = second.conn.execute("SELECT name FROM users WHERE id='u1'").fetchone()
    assert row is not None and row["name"] == "alice"
    second.create_or_get_task("t1", "query")
    assert second.get_task("t1")["query"] == "query"
    second.close()


def test_create_get_and_client_request_id_is_idempotent(store: OrchestratorStore):
    tid, created = store.create_or_get_task("t1", "first", client_request_id="req-1")
    assert (tid, created) == ("t1", True)
    tid2, created2 = store.create_or_get_task("t2", "second", client_request_id="req-1")
    assert (tid2, created2) == ("t1", False)
    assert store.get_task("t1")["query"] == "first"
    assert store.get_task("t2") is None
    assert len(store.list_tasks()) == 1


def test_upsert_stage_preserves_fields_and_updates_state(store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.upsert_stage(
        "t1", "literature", partner="literature", input="检索",
        state="running", started_at="2026-01-01T00:00:00+00:00", attempts=1,
        rpc_task_id="rpc-1", rpc_session_id="sess-1",
    )
    store.upsert_stage(
        "t1", "literature", state="completed", output="OUT",
        finished_at="2026-01-01T00:00:01+00:00", duration_ms=1000, rpc_calls=2,
    )
    stage = store.stages_by_key("t1")["literature"]
    assert stage["partner"] == "literature"
    assert stage["input"] == "检索"
    assert stage["started_at"] == "2026-01-01T00:00:00+00:00"
    assert stage["rpc_task_id"] == "rpc-1"
    assert stage["rpc_session_id"] == "sess-1"
    assert stage["state"] == "completed"
    assert stage["output"] == "OUT"
    assert stage["attempts"] == 1
    assert stage["duration_ms"] == 1000
    assert stage["rpc_calls"] == 2


def test_plan_and_gate_roundtrip(store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    plan = [{"partner": "literature", "input": "检索"}]
    gate = {"enabled": True, "rounds": [], "final_verdict": "accept"}
    store.update_task("t1", plan_json=plan, gate_json=gate, final_report="REPORT", status="completed")
    row = store.get_task("t1")
    assert row["plan"] == plan
    assert row["gate"] == gate
    assert row["final_report"] == "REPORT"
    assert row["status"] == "completed"


def test_events_are_ordered(store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.append_event("t1", "created", {"a": 1})
    store.append_event("t1", "stage_started", {"b": 2}, stage_key="literature")
    events = store.list_events("t1")
    assert [e["kind"] for e in events] == ["created", "stage_started"]
    assert events[1]["stage_key"] == "literature"
    assert events[1]["detail"] == {"b": 2}


def test_find_inflight_only_returns_queued_or_running(store: OrchestratorStore):
    store.create_or_get_task("q1", "queued")
    store.create_or_get_task("r1", "running")
    store.update_task("r1", status="running")
    store.create_or_get_task("c1", "completed")
    store.update_task("c1", status="completed")
    ids = {t["id"] for t in store.find_inflight()}
    assert ids == {"q1", "r1"}


def test_watchdog_detects_stalled_task_and_stage_and_is_idempotent(store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.update_task("t1", status="running")
    store.upsert_stage("t1", "literature", partner="literature", input="x", state="running",
                       started_at="2025-12-31T22:00:00+00:00")
    old = "2025-12-31T22:00:00+00:00"
    store.conn.execute("UPDATE orch_tasks SET updated_at=? WHERE id=?", (old, "t1"))
    store.conn.commit()

    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    incidents = watchdog.scan(store, now=now)
    kinds = {item["kind"] for item in incidents}
    assert kinds == {"task_stalled", "stage_stalled"}
    watchdog.run_once(store, now=now)
    assert len(store.list_incidents()) == 2
    watchdog.run_once(store, now=now)
    assert len(store.list_incidents()) == 2


def test_watchdog_ignores_fresh_work(store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.update_task("t1", status="running")
    store.upsert_stage("t1", "literature", partner="literature", input="x", state="running")
    now = datetime.now(timezone.utc) + timedelta(seconds=1)
    assert watchdog.scan(store, now=now) == []


def test_watchdog_partner_health_threshold(store: OrchestratorStore):
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    incidents = watchdog.scan(store, now=now, partner_health={"literature": 3, "writing": 2})
    assert [(i["stage_key"], i["kind"]) for i in incidents] == [("literature", "partner_health")]
    watchdog.run_once(store, now=now, partner_health={"literature": 3})
    assert store.list_incidents()[0]["kind"] == "partner_health"


def test_watchdog_repeated_stage_failure(store: OrchestratorStore):
    store.create_or_get_task("t1", "q")
    store.upsert_stage("t1", "review", partner="review", input="x", state="failed",
                       attempts=3, error="same error")
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    incidents = watchdog.scan(store, now=now)
    assert [(i["stage_key"], i["kind"]) for i in incidents] == [("review", "stage_repeated_failure")]


def test_concurrent_writes_do_not_raise_database_locked(store: OrchestratorStore):
    errors: list[BaseException] = []

    def work(i: int) -> None:
        try:
            store.create_or_get_task(f"t{i}", f"q{i}")
            store.upsert_stage(f"t{i}", "s", partner="p", input="x", state="running")
            store.append_event(f"t{i}", "started")
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert not errors, errors
    assert len(store.list_tasks()) == 8
