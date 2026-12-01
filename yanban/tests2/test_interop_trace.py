"""B4 interop trace：持久化、幂等、UTC 窗口与不伪造关联的离线测试。"""
from __future__ import annotations

import sqlite3
from datetime import datetime

import pytest


def _core():
    from companion import interop_trace
    return interop_trace


@pytest.fixture()
def db_path(tmp_path):
    return tmp_path / "interop.db"


@pytest.fixture()
def conn(db_path):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    yield connection
    connection.close()


def _connect(db_path):
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def _add(core, conn, trace_id, occurred_at, **overrides):
    fields = {
        "stage_key": "dispatch",
        "system_key": "companion",
        "event_type": "start",
        "status": "started",
        "evidence_kind": "loopback",
    }
    fields.update(overrides)
    return core.append_trace(conn, trace_id=trace_id, occurred_at=occurred_at, **fields)


def test_v1_table_is_atomically_migrated_without_losing_explicit_task_ids(conn):
    core = _core()
    conn.executescript("""
        CREATE TABLE interop_trace (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          schema_version INTEGER NOT NULL DEFAULT 1 CHECK (schema_version = 1),
          trace_id TEXT NOT NULL UNIQUE,
          occurred_at TEXT NOT NULL,
          recorded_at TEXT NOT NULL,
          ui_task_id TEXT,
          amp_task_id TEXT,
          a2a_task_id TEXT,
          wutong_task_id TEXT,
          correlation_id TEXT,
          stage_key TEXT NOT NULL,
          system_key TEXT NOT NULL,
          event_type TEXT NOT NULL,
          status TEXT NOT NULL,
          evidence_kind TEXT NOT NULL,
          parent_trace_id TEXT,
          payload_ref TEXT NOT NULL DEFAULT ''
        );
        INSERT INTO interop_trace (
          trace_id, occurred_at, recorded_at, ui_task_id, amp_task_id,
          stage_key, system_key, event_type, status, evidence_kind
        ) VALUES (
          'tr-v1', '2026-11-01T00:00:00Z', '2026-11-01T00:00:00Z', 'ui-v1', 'amp-v1',
          'dispatch', 'partner', 'start', 'started', 'example'
        );
    """)

    core.ensure_schema(conn)
    migrated = core.list_traces(conn)[0]
    assert migrated["schema_version"] == 2
    assert migrated["amp_task_id"] == "amp-v1"
    assert migrated["aip_session_id"] is None
    assert migrated["aip_task_id"] is None
    assert migrated["evidence_kind"] == "example"
    _add(core, conn, "tr-v2", "2026-11-01T00:00:01Z", ui_task_id="ui-v2",
         aip_task_id="aip-v2")
    assert [row["schema_version"] for row in core.list_traces(conn)] == [2, 2]
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("UPDATE interop_trace SET status='failed' WHERE trace_id='tr-v1'")


@pytest.mark.parametrize(("endpoint", "expected"), [
    ("http://127.0.0.1:8041/rpc", "loopback"),
    ("http://localhost:8021/rpc", "loopback"),
    ("http://[::1]:8021/rpc", "loopback"),
    ("http://10.0.0.8:8021/rpc", "loopback"),
    ("http://mcp-gateway:8021/rpc", "loopback"),
    ("https://47.114.38.125.sslip.io/rpc", "real"),
    ("https://partners.example.org/rpc", "real"),
])
def test_endpoint_evidence_kind_never_promotes_private_or_compose_to_real(endpoint, expected):
    assert _core().endpoint_evidence_kind(endpoint) == expected


@pytest.mark.parametrize("endpoint", [
    "", "not a url", "://broken", "/rpc", "http://foo bar/rpc", "http://./rpc",
    "http://-bad.example/rpc", "http://bad-.example/rpc", "http://999.999.999.999/rpc",
])
def test_endpoint_evidence_kind_marks_missing_or_invalid_address_unknown(endpoint):
    assert _core().endpoint_evidence_kind(endpoint) == "unknown"


def test_append_persists_the_explicit_id_chain_and_only_a_payload_reference(db_path):
    core = _core()
    conn = _connect(db_path)
    first = core.append_trace(
        conn,
        trace_id="tr-ui-1",
        occurred_at="2026-11-01T08:00:00+08:00",
        ui_task_id="ui-1",
        amp_session_id="amp-session-1",
        amp_task_id="amp-1",
        aip_session_id="aip-session-1",
        aip_task_id="aip-1",
        a2a_session_id="a2a-session-1",
        a2a_task_id="a2a-1",
        rpc_id="rpc-1",
        wutong_task_id="wt-1",
        correlation_id="corr-1",
        stage_key="dispatch",
        system_key="companion",
        event_type="request",
        status="unknown",
        evidence_kind="real",
        payload_ref="evidence://amp/amp-1",
    )
    conn.close()

    assert first["duplicate"] is False
    assert first["occurred_at"] == "2026-11-01T00:00:00.000000Z"
    assert first["recorded_at"].endswith("Z")

    conn = _connect(db_path)
    rows = core.list_traces(conn)
    conn.close()
    assert len(rows) == 1
    row = rows[0]
    assert row["schema_version"] == 2
    assert (row["ui_task_id"], row["amp_session_id"], row["amp_task_id"],
            row["aip_session_id"], row["aip_task_id"], row["a2a_session_id"],
            row["a2a_task_id"], row["rpc_id"], row["wutong_task_id"]) == (
        "ui-1", "amp-session-1", "amp-1", "aip-session-1", "aip-1",
        "a2a-session-1", "a2a-1", "rpc-1", "wt-1")
    assert row["payload_ref"] == "evidence://amp/amp-1"
    columns = {r[1] for r in sqlite3.connect(db_path).execute("PRAGMA table_info(interop_trace)")}
    assert {"payload", "payload_json", "body", "request_json", "response_json"}.isdisjoint(columns)


def test_duplicate_trace_is_idempotent_but_conflicting_replay_is_rejected(conn):
    core = _core()
    first = _add(core, conn, "tr-dup", "2026-11-01T00:00:00Z", ui_task_id="ui-dup")
    again = _add(core, conn, "tr-dup", "2026-11-01T08:00:00+08:00", ui_task_id="ui-dup")
    assert again["duplicate"] is True
    assert again["id"] == first["id"]
    assert len(core.list_traces(conn)) == 1

    with pytest.raises(ValueError, match="tr-dup"):
        _add(core, conn, "tr-dup", "2026-11-01T00:00:00Z", ui_task_id="ui-dup", status="failed")
    assert len(core.list_traces(conn)) == 1


def test_database_triggers_reject_update_and_delete(conn):
    core = _core()
    _add(core, conn, "tr-immutable", "2026-11-01T00:00:00Z")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("UPDATE interop_trace SET status='failed' WHERE trace_id='tr-immutable'")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("DELETE FROM interop_trace WHERE trace_id='tr-immutable'")
    assert core.list_traces(conn)[0]["status"] == "started"


def test_missing_associations_stay_unknown_and_do_not_become_real_evidence(conn):
    core = _core()
    _add(core, conn, "tr-unknown", "2026-11-01T00:00:00Z",
         ui_task_id="", amp_task_id="unknown", a2a_task_id=None, evidence_kind="unknown")
    summary = core.summarize(conn)[0]
    assert summary["ui_task_id"] is None
    assert summary["task_ids"] == {
        "amp_session_id": [], "amp_task_id": [], "aip_session_id": [], "aip_task_id": [],
        "a2a_session_id": [], "a2a_task_id": [], "rpc_id": [], "wutong_task_id": [],
    }
    assert summary["evidence_counts"] == {
        "real": 0, "loopback": 0, "example": 0, "replay": 0, "unknown": 1}
    assert summary["incomplete"] is True
    assert "unknown_ui_task" in summary["incomplete_reasons"]


def test_all_evidence_labels_are_counted_separately_and_unknown_label_is_rejected(conn):
    core = _core()
    labels = ("real", "loopback", "example", "replay", "unknown")
    for index, label in enumerate(labels):
        _add(core, conn, f"tr-ev-{index}", f"2026-11-01T00:00:0{index}Z",
             ui_task_id="ui-ev", evidence_kind=label)
    summary = core.summarize(conn)[0]
    assert summary["evidence_counts"] == {label: 1 for label in labels}
    with pytest.raises(ValueError, match="evidence_kind"):
        _add(core, conn, "tr-ev-bad", "2026-11-01T00:00:09Z", evidence_kind="actual")
    assert len(core.list_traces(conn)) == 5


def test_utc_window_is_start_inclusive_end_exclusive_and_normalizes_offsets(conn):
    core = _core()
    for trace_id, timestamp in (
        ("tr-at-start", "2026-11-01T00:00:00Z"),
        ("tr-inside", "2026-11-01T01:00:00Z"),
        ("tr-at-end", "2026-11-01T02:00:00Z"),
    ):
        _add(core, conn, trace_id, timestamp)
    rows = core.list_traces(
        conn,
        start_at="2026-11-01T01:00:00+01:00",
        end_at="2026-11-01T03:00:00+01:00",
    )
    assert [row["trace_id"] for row in rows] == ["tr-at-start", "tr-inside"]
    assert core.summarize(conn, start_at="2026-11-01T02:00:00Z")[0]["records"] == 1


@pytest.mark.parametrize("bad_time", [
    datetime(2026, 11, 1, 0, 0, 0),
    "2026-11-01T00:00:00",
    "not-a-time",
])
def test_naive_or_invalid_time_is_rejected_without_a_row(conn, bad_time):
    core = _core()
    with pytest.raises(ValueError):
        _add(core, conn, "tr-bad-time", bad_time)
    assert core.list_traces(conn) == []


def test_summary_groups_by_ui_task_and_stage_in_stable_order(conn):
    core = _core()
    _add(core, conn, "tr-b", "2026-11-01T00:00:00Z", ui_task_id="ui-b")
    _add(core, conn, "tr-a2", "2026-11-01T00:00:01Z", ui_task_id="ui-a", stage_key="render")
    _add(core, conn, "tr-a1", "2026-11-01T00:00:02Z", ui_task_id="ui-a")
    summaries = core.summarize(conn)
    assert [(row["ui_task_id"], row["stage_key"], row["records"]) for row in summaries] == [
        ("ui-a", "dispatch", 1), ("ui-a", "render", 1), ("ui-b", "dispatch", 1)]
    assert core.summarize(conn) == summaries


def test_out_of_order_arrival_is_counted_while_listing_is_time_ordered(conn):
    core = _core()
    _add(core, conn, "tr-late", "2026-11-01T03:00:00Z", ui_task_id="ui-order")
    _add(core, conn, "tr-first", "2026-11-01T01:00:00Z", ui_task_id="ui-order")
    _add(core, conn, "tr-middle", "2026-11-01T02:00:00Z", ui_task_id="ui-order",
         event_type="finish", status="succeeded", parent_trace_id="tr-first")
    assert [row["trace_id"] for row in core.list_traces(conn)] == [
        "tr-first", "tr-middle", "tr-late"]
    summary = core.summarize(conn)[0]
    assert summary["out_of_order_count"] == 1
    assert summary["first_at"] == "2026-11-01T01:00:00.000000Z"
    assert summary["last_at"] == "2026-11-01T03:00:00.000000Z"


def test_missing_start_terminal_or_parent_makes_trace_incomplete(conn):
    core = _core()
    ids = {"aip_session_id": "s-parent", "aip_task_id": "t-parent"}
    _add(core, conn, "tr-parent-start", "2026-11-01T00:00:00Z", ui_task_id="ui-parent", **ids)
    _add(core, conn, "tr-parent-finish", "2026-11-01T00:00:01Z", ui_task_id="ui-parent",
         event_type="finish", status="succeeded", parent_trace_id="tr-missing", **ids)
    _add(core, conn, "tr-finish-only", "2026-11-01T00:00:02Z", ui_task_id="ui-finish-only",
         event_type="finish", status="succeeded", **ids)
    _add(core, conn, "tr-no-ui-start", "2026-11-01T00:00:03Z", **ids)
    _add(core, conn, "tr-no-ui-finish", "2026-11-01T00:00:04Z", event_type="finish",
         status="succeeded", parent_trace_id="tr-no-ui-start", **ids)

    summaries = {(row["ui_task_id"], row["stage_key"]): row for row in core.summarize(conn)}
    assert summaries[("ui-parent", "dispatch")]["incomplete_reasons"] == ["unresolved_parent"]
    assert summaries[("ui-parent", "dispatch")]["unresolved_parent_trace_ids"] == ["tr-missing"]
    assert summaries[("ui-finish-only", "dispatch")]["incomplete_reasons"] == ["missing_start", "missing_parent"]
    assert summaries[(None, "dispatch")]["incomplete_reasons"] == ["unknown_ui_task"]


def test_linked_start_and_finish_are_complete_even_when_finish_arrives_first(conn):
    core = _core()
    ids = {"aip_session_id": "s-done", "aip_task_id": "t-done"}
    _add(core, conn, "tr-done", "2026-11-01T00:00:02Z", ui_task_id="ui-done",
         event_type="finish", status="succeeded", parent_trace_id="tr-begin", **ids)
    _add(core, conn, "tr-begin", "2026-11-01T00:00:01Z", ui_task_id="ui-done", **ids)
    summary = core.summarize(conn)[0]
    assert summary["incomplete"] is False
    assert summary["incomplete_reasons"] == []
    assert summary["outcome"] == "succeeded"
    assert summary["out_of_order_count"] == 1


def test_parent_in_another_ui_task_is_not_silently_joined(conn):
    core = _core()
    _add(core, conn, "tr-other-ui", "2026-11-01T00:00:01Z", ui_task_id="ui-other")
    _add(core, conn, "tr-child", "2026-11-01T00:00:02Z", ui_task_id="ui-child",
         event_type="finish", status="succeeded", parent_trace_id="tr-other-ui")
    summary = core.summarize(conn, ui_task_id="ui-child")[0]
    assert summary["unresolved_parent_trace_ids"] == ["tr-other-ui"]
    assert summary["incomplete"] is True


def test_failed_terminal_is_a_complete_observation_not_a_success(conn):
    core = _core()
    ids = {"aip_session_id": "s-fail", "aip_task_id": "t-fail"}
    _add(core, conn, "tr-fail-start", "2026-11-01T00:00:01Z", ui_task_id="ui-fail", **ids)
    _add(core, conn, "tr-fail-end", "2026-11-01T00:00:02Z", ui_task_id="ui-fail",
         event_type="finish", status="failed", parent_trace_id="tr-fail-start", **ids)
    summary = core.summarize(conn)[0]
    assert summary["incomplete"] is False
    assert summary["outcome"] == "failed"
    assert summary["status_counts"] == {"started": 1, "pending": 0, "succeeded": 0, "failed": 1, "unknown": 0}


def test_stage_outcome_uses_the_latest_terminal_attempt(conn):
    core = _core()
    ids = {"aip_session_id": "s-retry", "aip_task_id": "t-retry"}
    _add(core, conn, "tr-attempt-1-start", "2026-11-01T00:00:00Z", ui_task_id="ui-retry", **ids)
    _add(core, conn, "tr-attempt-1-finish", "2026-11-01T00:00:01Z", ui_task_id="ui-retry",
         event_type="finish", status="failed", parent_trace_id="tr-attempt-1-start", **ids)
    _add(core, conn, "tr-attempt-2-start", "2026-11-01T00:00:02Z", ui_task_id="ui-retry", **ids)
    _add(core, conn, "tr-attempt-2-finish", "2026-11-01T00:00:03Z", ui_task_id="ui-retry",
         event_type="finish", status="succeeded", parent_trace_id="tr-attempt-2-start", **ids)
    summary = core.summarize(conn)[0]
    assert summary["outcome"] == "succeeded"
    assert summary["incomplete"] is False
    assert summary["status_counts"] == {"started": 2, "pending": 0, "succeeded": 1, "failed": 1, "unknown": 0}


def test_single_unknown_start_success_is_not_a_complete_protocol_chain(conn):
    core = _core()
    _add(core, conn, "tr-unknown-success", "2026-11-01T00:00:00Z", ui_task_id="ui-unknown",
         status="succeeded", evidence_kind="unknown")
    summary = core.summarize(conn)[0]
    assert summary["outcome"] == "succeeded"
    assert summary["incomplete"] is True
    assert summary["incomplete_reasons"] == [
        "unknown_evidence", "missing_terminal", "missing_protocol_id",
    ]


def test_unknown_finish_is_incomplete_without_changing_latest_terminal_outcome(conn):
    core = _core()
    ids = {"aip_session_id": "s-unknown", "aip_task_id": "t-unknown"}
    _add(core, conn, "tr-unknown-start", "2026-11-01T00:00:00Z", ui_task_id="ui-unknown", **ids)
    _add(core, conn, "tr-unknown-finish", "2026-11-01T00:00:01Z", ui_task_id="ui-unknown",
         event_type="finish", status="unknown", parent_trace_id="tr-unknown-start", **ids)
    summary = core.summarize(conn)[0]
    assert summary["outcome"] == "pending"
    assert summary["incomplete"] is True
    assert summary["incomplete_reasons"] == ["unknown_status", "missing_terminal"]


def test_complete_chain_requires_an_explicit_protocol_id(conn):
    core = _core()
    _add(core, conn, "tr-no-id-start", "2026-11-01T00:00:00Z", ui_task_id="ui-no-id")
    _add(core, conn, "tr-no-id-finish", "2026-11-01T00:00:01Z", ui_task_id="ui-no-id",
         event_type="finish", status="succeeded", parent_trace_id="tr-no-id-start")
    summary = core.summarize(conn)[0]
    assert summary["outcome"] == "succeeded"
    assert summary["incomplete"] is True
    assert summary["incomplete_reasons"] == ["missing_protocol_id"]


def test_parent_start_from_another_stage_is_not_a_valid_parent(conn):
    core = _core()
    ids = {"aip_session_id": "s-stage", "aip_task_id": "t-stage"}
    _add(core, conn, "tr-other-stage", "2026-11-01T00:00:00Z", ui_task_id="ui-stage",
         stage_key="render", **ids)
    _add(core, conn, "tr-stage-finish", "2026-11-01T00:00:01Z", ui_task_id="ui-stage",
         event_type="finish", status="succeeded", parent_trace_id="tr-other-stage", **ids)
    summary = core.summarize(conn, ui_task_id="ui-stage", stage_key="dispatch")[0]
    assert summary["unresolved_parent_trace_ids"] == ["tr-other-stage"]
    assert summary["incomplete"] is True


def test_earlier_unknown_does_not_replace_the_latest_successful_terminal(conn):
    core = _core()
    ids = {"aip_session_id": "s-mixed", "aip_task_id": "t-mixed"}
    _add(core, conn, "tr-mixed-start-1", "2026-11-01T00:00:00Z", ui_task_id="ui-mixed", **ids)
    _add(core, conn, "tr-mixed-finish-1", "2026-11-01T00:00:01Z", ui_task_id="ui-mixed",
         event_type="finish", status="unknown", parent_trace_id="tr-mixed-start-1", **ids)
    _add(core, conn, "tr-mixed-start-2", "2026-11-01T00:00:02Z", ui_task_id="ui-mixed", **ids)
    _add(core, conn, "tr-mixed-finish-2", "2026-11-01T00:00:03Z", ui_task_id="ui-mixed",
         event_type="finish", status="succeeded", parent_trace_id="tr-mixed-start-2", **ids)
    summary = core.summarize(conn)[0]
    assert summary["outcome"] == "succeeded"
    assert summary["incomplete"] is True
    assert summary["incomplete_reasons"] == ["unknown_status"]


def test_invalid_window_and_arbitrary_payload_are_rejected(conn, db_path):
    core = _core()
    with pytest.raises(ValueError, match="end_at"):
        core.list_traces(conn, start_at="2026-11-02T00:00:00Z", end_at="2026-11-01T00:00:00Z")
    canary = "CANARY-B4-私密请求正文"
    with pytest.raises(TypeError, match="payload"):
        core.append_trace(
            conn, trace_id="tr-payload", occurred_at="2026-11-01T00:00:00Z",
            stage_key="dispatch", system_key="companion", event_type="request",
            payload={"secret": canary},
        )
    assert core.list_traces(conn) == []
    assert canary.encode("utf-8") not in db_path.read_bytes()


def test_concurrent_identical_appends_store_exactly_one_row(db_path):
    from concurrent.futures import ThreadPoolExecutor

    core = _core()
    setup = _connect(db_path)
    core.ensure_schema(setup)
    setup.close()

    def append_once(_):
        connection = _connect(db_path)
        try:
            return _add(core, connection, "tr-concurrent", "2026-11-01T00:00:00Z")
        finally:
            connection.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(append_once, range(2)))
    assert sorted(result["duplicate"] for result in results) == [False, True]
    conn = _connect(db_path)
    assert len(core.list_traces(conn)) == 1
    conn.close()
