"""B4 UI task / AMP / A2A / 梧桐 task 的持久化互操作证据。

schema v2 是 append-only 事件表：只保存显式 ID 与 ``payload_ref``，不保存请求、
响应或敏感正文。AIP、AMP、A2A 与梧桐的 session/task ID 分列保存；调用方必须明确标注
evidence_kind；本机回环不能标成 real。缺失 ID 一律为 NULL，绝不跨协议猜测关联。
"""
from __future__ import annotations

import ipaddress
import re
import sqlite3
from datetime import datetime, timezone
from urllib.parse import urlparse

__all__ = [
    "EVIDENCE_KINDS", "SCHEMA_VERSION", "STATUSES",
    "ensure_schema", "append_trace", "list_traces", "summarize", "endpoint_evidence_kind",
]

SCHEMA_VERSION = 2
EVIDENCE_KINDS = ("real", "loopback", "example", "replay", "unknown")
STATUSES = ("started", "pending", "succeeded", "failed", "unknown")
TASK_ID_FIELDS = (
    "amp_session_id", "amp_task_id", "aip_session_id", "aip_task_id",
    "a2a_session_id", "a2a_task_id", "rpc_id", "wutong_task_id",
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS interop_trace (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  schema_version INTEGER NOT NULL DEFAULT 2 CHECK (schema_version IN (1, 2)),
  trace_id TEXT NOT NULL UNIQUE CHECK (length(trim(trace_id)) > 0),
  occurred_at TEXT NOT NULL,
  recorded_at TEXT NOT NULL,
  ui_task_id TEXT CHECK (ui_task_id IS NULL OR length(trim(ui_task_id)) > 0),
  amp_session_id TEXT CHECK (amp_session_id IS NULL OR length(trim(amp_session_id)) > 0),
  amp_task_id TEXT CHECK (amp_task_id IS NULL OR length(trim(amp_task_id)) > 0),
  aip_session_id TEXT CHECK (aip_session_id IS NULL OR length(trim(aip_session_id)) > 0),
  aip_task_id TEXT CHECK (aip_task_id IS NULL OR length(trim(aip_task_id)) > 0),
  a2a_session_id TEXT CHECK (a2a_session_id IS NULL OR length(trim(a2a_session_id)) > 0),
  a2a_task_id TEXT CHECK (a2a_task_id IS NULL OR length(trim(a2a_task_id)) > 0),
  rpc_id TEXT CHECK (rpc_id IS NULL OR length(trim(rpc_id)) > 0),
  wutong_task_id TEXT CHECK (wutong_task_id IS NULL OR length(trim(wutong_task_id)) > 0),
  correlation_id TEXT CHECK (correlation_id IS NULL OR length(trim(correlation_id)) > 0),
  stage_key TEXT NOT NULL CHECK (length(trim(stage_key)) > 0),
  system_key TEXT NOT NULL CHECK (length(trim(system_key)) > 0),
  event_type TEXT NOT NULL CHECK (length(trim(event_type)) > 0),
  status TEXT NOT NULL CHECK (status IN ('started','pending','succeeded','failed','unknown')),
  evidence_kind TEXT NOT NULL
    CHECK (evidence_kind IN ('real','loopback','example','replay','unknown')),
  parent_trace_id TEXT CHECK (parent_trace_id IS NULL OR length(trim(parent_trace_id)) > 0),
  payload_ref TEXT NOT NULL DEFAULT '' CHECK (length(payload_ref) <= 2048)
);
CREATE INDEX IF NOT EXISTS idx_interop_trace_time ON interop_trace(occurred_at, id);
CREATE INDEX IF NOT EXISTS idx_interop_trace_ui_stage
  ON interop_trace(ui_task_id, stage_key, occurred_at, id);
CREATE INDEX IF NOT EXISTS idx_interop_trace_parent ON interop_trace(parent_trace_id);
CREATE TRIGGER IF NOT EXISTS interop_trace_no_update
BEFORE UPDATE ON interop_trace
BEGIN SELECT RAISE(ABORT, 'interop_trace is append-only'); END;
CREATE TRIGGER IF NOT EXISTS interop_trace_no_delete
BEFORE DELETE ON interop_trace
BEGIN SELECT RAISE(ABORT, 'interop_trace is append-only'); END;
"""

_ROW_FIELDS = (
    "id", "schema_version", "trace_id", "occurred_at", "recorded_at",
    "ui_task_id", *TASK_ID_FIELDS, "correlation_id", "stage_key", "system_key",
    "event_type", "status", "evidence_kind", "parent_trace_id", "payload_ref",
)
_INSERT_FIELDS = tuple(field for field in _ROW_FIELDS if field != "id")
_IMMUTABLE_FIELDS = tuple(field for field in _INSERT_FIELDS if field != "recorded_at")
_UNKNOWN_IDS = {"", "unknown", "null", "none"}


def ensure_schema(conn: sqlite3.Connection) -> None:
    """幂等创建 schema v2；v1 表在单个事务内重建并保留原有显式 ID。"""
    conn.execute("PRAGMA busy_timeout=5000")
    table = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='interop_trace'"
    ).fetchone()
    if table is not None:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(interop_trace)")}
        definition = table[0] or ""
        if set(TASK_ID_FIELDS) - columns or "CHECK (schema_version = 1)" in definition:
            preserved = [field for field in _ROW_FIELDS if field in columns and field != "schema_version"]
            names = ", ".join(preserved)
            try:
                conn.executescript(
                    "BEGIN IMMEDIATE;\n"
                    "CREATE TEMP TABLE interop_trace_v1_copy AS SELECT * FROM interop_trace;\n"
                    "DROP TABLE interop_trace;\n"
                    + _SCHEMA
                    + f"INSERT INTO interop_trace ({names}) SELECT {names} FROM interop_trace_v1_copy;\n"
                    "DROP TABLE interop_trace_v1_copy;\n"
                    "COMMIT;"
                )
            except Exception:
                conn.rollback()
                raise
            return
    conn.executescript(_SCHEMA)
    conn.commit()


def endpoint_evidence_kind(endpoint: str) -> str:
    if not isinstance(endpoint, str) or not endpoint or any(
        char.isspace() or ord(char) < 32 for char in endpoint
    ) or "\\" in endpoint:
        return "unknown"
    try:
        parsed = urlparse(endpoint)
        host = (parsed.hostname or "").casefold()
        parsed.port
    except ValueError:
        return "unknown"
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or not host:
        return "unknown"
    if ":" in host:
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            return "unknown"
        return "loopback" if address.is_loopback or address.is_private else "real"
    try:
        hostname = host.encode("idna").decode("ascii")
    except UnicodeError:
        return "unknown"
    if hostname.endswith("."):
        hostname = hostname[:-1]
    if not hostname or len(hostname) > 253:
        return "unknown"
    if all(char in "0123456789." for char in hostname):
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            return "unknown"
        return "loopback" if address.is_loopback or address.is_private else "real"
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
           for label in hostname.split(".")):
        return "unknown"
    return "loopback" if "." not in hostname or hostname.endswith(".localhost") else "real"


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} 必须是 str")
    text = value.strip()
    if not text:
        raise ValueError(f"{name} 不能为空")
    if "\x00" in text:
        raise ValueError(f"{name} 不能含 NUL")
    return text


def _optional_id(value: object, name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise TypeError(f"{name} 必须是 str 或 None")
    text = value.strip()
    return None if text.casefold() in _UNKNOWN_IDS else text


def _choice(value: object, name: str, choices: tuple[str, ...]) -> str:
    text = _required_text(value, name).casefold()
    if text not in choices:
        raise ValueError(f"{name} 必须是 {', '.join(choices)} 之一")
    return text


def _payload_ref(value: object) -> str:
    if not isinstance(value, str):
        raise TypeError("payload_ref 必须是 str")
    text = value.strip()
    if len(text) > 2048:
        raise ValueError("payload_ref 不能超过 2048 字符")
    if any(char in text for char in ("\x00", "\r", "\n")):
        raise ValueError("payload_ref 必须是单行引用")
    return text


def _utc_timestamp(value: datetime | str, name: str) -> str:
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, str):
        raw = value.strip()
        if raw.endswith(("Z", "z")):
            raw = raw[:-1] + "+00:00"
        try:
            moment = datetime.fromisoformat(raw)
        except ValueError as exc:
            raise ValueError(f"{name} 必须是带时区的 ISO 时间") from exc
    else:
        raise TypeError(f"{name} 必须是 datetime 或 str")
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError(f"{name} 必须带时区；不猜测本地时区")
    return moment.astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def _window(start_at: datetime | str | None, end_at: datetime | str | None) -> tuple[str | None, str | None]:
    start = _utc_timestamp(start_at, "start_at") if start_at is not None else None
    end = _utc_timestamp(end_at, "end_at") if end_at is not None else None
    if start is not None and end is not None and start >= end:
        raise ValueError("end_at 必须晚于 start_at")
    return start, end


def _record(row: sqlite3.Row) -> dict:
    return {field: row[field] for field in _ROW_FIELDS}


def _by_trace_id(conn: sqlite3.Connection, trace_id: str) -> dict | None:
    row = conn.execute("SELECT * FROM interop_trace WHERE trace_id=?", (trace_id,)).fetchone()
    return _record(row) if row is not None else None


def append_trace(
    conn: sqlite3.Connection,
    *,
    trace_id: str,
    occurred_at: datetime | str,
    stage_key: str,
    system_key: str,
    event_type: str,
    status: str = "unknown",
    evidence_kind: str = "unknown",
    ui_task_id: str | None = None,
    amp_session_id: str | None = None,
    amp_task_id: str | None = None,
    aip_session_id: str | None = None,
    aip_task_id: str | None = None,
    a2a_session_id: str | None = None,
    a2a_task_id: str | None = None,
    rpc_id: str | None = None,
    wutong_task_id: str | None = None,
    correlation_id: str | None = None,
    parent_trace_id: str | None = None,
    payload_ref: str = "",
) -> dict:
    """追加一条事件并提交，返回记录及 duplicate 标志。

    同 trace_id 的相同重放返回已存行；任何不可变字段冲突均抛 ValueError。
    occurred_at 是事件时间，recorded_at 由本机 UTC 时钟生成，重放不改写它。
    """
    ensure_schema(conn)
    values = {
        "schema_version": SCHEMA_VERSION,
        "trace_id": _required_text(trace_id, "trace_id"),
        "occurred_at": _utc_timestamp(occurred_at, "occurred_at"),
        "recorded_at": _utc_timestamp(datetime.now(timezone.utc), "recorded_at"),
        "ui_task_id": _optional_id(ui_task_id, "ui_task_id"),
        "amp_session_id": _optional_id(amp_session_id, "amp_session_id"),
        "amp_task_id": _optional_id(amp_task_id, "amp_task_id"),
        "aip_session_id": _optional_id(aip_session_id, "aip_session_id"),
        "aip_task_id": _optional_id(aip_task_id, "aip_task_id"),
        "a2a_session_id": _optional_id(a2a_session_id, "a2a_session_id"),
        "a2a_task_id": _optional_id(a2a_task_id, "a2a_task_id"),
        "rpc_id": _optional_id(rpc_id, "rpc_id"),
        "wutong_task_id": _optional_id(wutong_task_id, "wutong_task_id"),
        "correlation_id": _optional_id(correlation_id, "correlation_id"),
        "stage_key": _required_text(stage_key, "stage_key"),
        "system_key": _required_text(system_key, "system_key"),
        "event_type": _required_text(event_type, "event_type"),
        "status": _choice(status, "status", STATUSES),
        "evidence_kind": _choice(evidence_kind, "evidence_kind", EVIDENCE_KINDS),
        "parent_trace_id": _optional_id(parent_trace_id, "parent_trace_id"),
        "payload_ref": _payload_ref(payload_ref),
    }
    columns = ", ".join(_INSERT_FIELDS)
    placeholders = ", ".join("?" for _ in _INSERT_FIELDS)
    try:
        with conn:
            conn.execute(
                f"INSERT INTO interop_trace ({columns}) VALUES ({placeholders})",
                tuple(values[field] for field in _INSERT_FIELDS),
            )
    except sqlite3.IntegrityError as exc:
        existing = _by_trace_id(conn, values["trace_id"])
        if existing is None:
            raise
        if any(existing[field] != values[field] for field in _IMMUTABLE_FIELDS):
            raise ValueError(f"trace_id {values['trace_id']!r} 与不可变记录冲突") from exc
        return {**existing, "duplicate": True}
    stored = _by_trace_id(conn, values["trace_id"])
    assert stored is not None
    return {**stored, "duplicate": False}


def _select(
    conn: sqlite3.Connection,
    *,
    ui_task_id: str | None,
    stage_key: str | None,
    start_at: datetime | str | None,
    end_at: datetime | str | None,
    by_arrival: bool = False,
) -> list[dict]:
    ensure_schema(conn)
    start, end = _window(start_at, end_at)
    clauses: list[str] = []
    params: list[str] = []
    if start is not None:
        clauses.append("occurred_at >= ?")
        params.append(start)
    if end is not None:
        clauses.append("occurred_at < ?")
        params.append(end)
    if ui_task_id is not None:
        normalized = _optional_id(ui_task_id, "ui_task_id")
        clauses.append("ui_task_id IS NULL" if normalized is None else "ui_task_id = ?")
        if normalized is not None:
            params.append(normalized)
    if stage_key is not None:
        clauses.append("stage_key = ?")
        params.append(_required_text(stage_key, "stage_key"))
    where = f" WHERE {' AND '.join(clauses)}" if clauses else ""
    order = "id" if by_arrival else "occurred_at, id"
    rows = conn.execute(f"SELECT * FROM interop_trace{where} ORDER BY {order}", params).fetchall()
    return [_record(row) for row in rows]


def list_traces(
    conn: sqlite3.Connection,
    *,
    ui_task_id: str | None = None,
    stage_key: str | None = None,
    start_at: datetime | str | None = None,
    end_at: datetime | str | None = None,
) -> list[dict]:
    """按事件 UTC 时间、再按入库 id 稳定列出记录；时间窗为 [start_at, end_at)。"""
    return _select(conn, ui_task_id=ui_task_id, stage_key=stage_key, start_at=start_at, end_at=end_at)


def _summary(conn: sqlite3.Connection, rows: list[dict]) -> dict:
    parents = {
        row["trace_id"]: row
        for row in conn.execute(
            "SELECT trace_id, ui_task_id, stage_key, event_type FROM interop_trace"
        ).fetchall()
    }

    def valid_parent(parent_trace_id: str) -> bool:
        parent = parents.get(parent_trace_id)
        return bool(
            parent
            and parent["event_type"] == "start"
            and parent["ui_task_id"] == rows[0]["ui_task_id"]
            and parent["stage_key"] == rows[0]["stage_key"]
        )

    unresolved = sorted({
        row["parent_trace_id"] for row in rows
        if row["parent_trace_id"] is not None and not valid_parent(row["parent_trace_id"])
    })
    evidence_counts = {kind: sum(row["evidence_kind"] == kind for row in rows) for kind in EVIDENCE_KINDS}
    status_counts = {status: sum(row["status"] == status for row in rows) for status in STATUSES}
    reasons: list[str] = []
    if rows[0]["ui_task_id"] is None:
        reasons.append("unknown_ui_task")
    if evidence_counts["unknown"]:
        reasons.append("unknown_evidence")
    if status_counts["unknown"]:
        reasons.append("unknown_status")
    if not any(row["event_type"] == "start" for row in rows):
        reasons.append("missing_start")
    if not any(
        row["event_type"] == "finish" and row["status"] in {"succeeded", "failed"}
        for row in rows
    ):
        reasons.append("missing_terminal")
    if any(row["event_type"] == "finish" and row["parent_trace_id"] is None for row in rows):
        reasons.append("missing_parent")
    if unresolved:
        reasons.append("unresolved_parent")
    if not any(row[field] is not None for row in rows for field in TASK_ID_FIELDS):
        reasons.append("missing_protocol_id")
    terminals = [row for row in rows if row["status"] in {"succeeded", "failed"}]
    if terminals:
        outcome = max(terminals, key=lambda row: (row["occurred_at"], row["id"]))["status"]
    elif status_counts["started"] or status_counts["pending"]:
        outcome = "pending"
    else:
        outcome = "unknown"
    return {
        "schema_version": SCHEMA_VERSION,
        "ui_task_id": rows[0]["ui_task_id"],
        "stage_key": rows[0]["stage_key"],
        "records": len(rows),
        "first_at": min(row["occurred_at"] for row in rows),
        "last_at": max(row["occurred_at"] for row in rows),
        "out_of_order_count": sum(
            before["occurred_at"] > after["occurred_at"]
            for before, after in zip(rows, rows[1:])
        ),
        "evidence_counts": evidence_counts,
        "status_counts": status_counts,
        "outcome": outcome,
        "incomplete": bool(reasons),
        "incomplete_reasons": reasons,
        "unresolved_parent_trace_ids": unresolved,
        "task_ids": {
            field: sorted({row[field] for row in rows if row[field] is not None})
            for field in TASK_ID_FIELDS
        },
        "correlation_ids": sorted({row["correlation_id"] for row in rows if row["correlation_id"] is not None}),
        "system_keys": sorted({row["system_key"] for row in rows}),
        "event_types": sorted({row["event_type"] for row in rows}),
    }


def summarize(
    conn: sqlite3.Connection,
    *,
    ui_task_id: str | None = None,
    stage_key: str | None = None,
    start_at: datetime | str | None = None,
    end_at: datetime | str | None = None,
) -> list[dict]:
    """按 (ui_task_id, stage_key) 汇总，未知 UI 单独成组，不补造关联。

    incomplete 是保守的观测口径：UI 关联、evidence/status 均非 unknown、出现
    event_type=start 与带 terminal 状态的 event_type=finish、finish 的 parent
    指向同 UI task/stage 的 start、且存在显式协议 ID。失败 terminal 表示“完整
    观察到失败”，不表示成功。outcome 仍取最新 terminal，不被 unknown 覆盖。
    乱序按入库相邻事件时间倒退计数。
    """
    rows = _select(
        conn, ui_task_id=ui_task_id, stage_key=stage_key,
        start_at=start_at, end_at=end_at, by_arrival=True,
    )
    groups: dict[tuple[str | None, str], list[dict]] = {}
    for row in rows:
        groups.setdefault((row["ui_task_id"], row["stage_key"]), []).append(row)
    keys = sorted(groups, key=lambda key: (key[0] is not None, key[0] or "", key[1]))
    return [_summary(conn, groups[key]) for key in keys]
