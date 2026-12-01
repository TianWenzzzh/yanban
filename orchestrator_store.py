"""Leader 编排的持久化账本（P0）。

与 Companion 共用 `data/yanban.db`，但使用独立连接与短事务；本模块只加表，
不改既有表。测试可传临时路径，绝不碰生产库。
"""
from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


SCHEMA = """
CREATE TABLE IF NOT EXISTS orch_tasks (
  id TEXT PRIMARY KEY,
  client_request_id TEXT UNIQUE,
  query TEXT NOT NULL,
  status TEXT NOT NULL,
  plan_json TEXT NOT NULL DEFAULT '[]',
  final_report TEXT NOT NULL DEFAULT '',
  gate_json TEXT NOT NULL DEFAULT '{}',
  error TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  finished_at TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS orch_stages (
  task_id TEXT NOT NULL,
  stage_key TEXT NOT NULL,
  partner TEXT NOT NULL DEFAULT '',
  input TEXT NOT NULL DEFAULT '',
  state TEXT NOT NULL DEFAULT 'pending',
  output TEXT NOT NULL DEFAULT '',
  error TEXT NOT NULL DEFAULT '',
  rpc_task_id TEXT NOT NULL DEFAULT '',
  rpc_session_id TEXT NOT NULL DEFAULT '',
  attempts INTEGER NOT NULL DEFAULT 0,
  started_at TEXT NOT NULL DEFAULT '',
  finished_at TEXT NOT NULL DEFAULT '',
  duration_ms INTEGER NOT NULL DEFAULT 0,
  rpc_calls INTEGER NOT NULL DEFAULT 0,
  source TEXT NOT NULL DEFAULT 'static',
  PRIMARY KEY (task_id, stage_key)
);

CREATE TABLE IF NOT EXISTS orch_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL,
  stage_key TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL,
  detail_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orch_tasks_status ON orch_tasks(status, updated_at);
CREATE INDEX IF NOT EXISTS idx_orch_stages_state ON orch_stages(task_id, state);
CREATE INDEX IF NOT EXISTS idx_orch_events_task ON orch_events(task_id, id);

CREATE TABLE IF NOT EXISTS watchdog_incidents (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL DEFAULT '',
  stage_key TEXT NOT NULL DEFAULT '',
  kind TEXT NOT NULL,
  detail_json TEXT NOT NULL DEFAULT '{}',
  first_seen TEXT NOT NULL,
  last_seen TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open',
  UNIQUE(task_id, stage_key, kind)
);

CREATE INDEX IF NOT EXISTS idx_watchdog_status ON watchdog_incidents(status, last_seen);
"""

TERMINAL_TASK_STATUS = {"completed", "failed", "cancelled"}
TERMINAL_STAGE_STATES = {"completed", "failed", "timeout", "skipped", "cancelled"}
STAGE_FIELDS = {
    "partner", "input", "state", "output", "error", "rpc_task_id", "rpc_session_id",
    "attempts", "started_at", "finished_at", "duration_ms", "rpc_calls", "source",
}
TASK_FIELDS = {"status", "plan_json", "final_report", "gate_json", "error", "finished_at"}


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class OrchestratorStore:
    """同库、短事务的编排账本；所有方法线程安全，绝不在调用方事务外留锁。"""

    def __init__(self, db_path: str | Path | None = None) -> None:
        if db_path is None:
            from companion import db as companion_db

            db_path = companion_db.DB_PATH
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA busy_timeout=5000")
        self._lock = threading.RLock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            self.conn.executescript(SCHEMA)
            self.conn.commit()

    @contextmanager
    def _tx(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            try:
                yield self.conn
                self.conn.commit()
            except BaseException:
                self.conn.rollback()
                raise

    # ── tasks ───────────────────────────────────────────────────────────

    def create_or_get_task(self, task_id: str, query: str,
                           client_request_id: str | None = None) -> tuple[str, bool]:
        now = utcnow()
        with self._tx() as conn:
            if client_request_id:
                row = conn.execute(
                    "SELECT id FROM orch_tasks WHERE client_request_id=?", (client_request_id,)
                ).fetchone()
                if row:
                    return str(row["id"]), False
            try:
                conn.execute(
                    "INSERT INTO orch_tasks(id, client_request_id, query, status, created_at, updated_at) "
                    "VALUES (?,?,?,?,?,?)",
                    (task_id, client_request_id, query, "queued", now, now),
                )
                return task_id, True
            except sqlite3.IntegrityError:
                row = conn.execute("SELECT id FROM orch_tasks WHERE id=?", (task_id,)).fetchone()
                if row:
                    return str(row["id"]), False
                raise

    def get_task(self, task_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self.conn.execute("SELECT * FROM orch_tasks WHERE id=?", (task_id,)).fetchone()
        return self._task_row(row) if row else None

    def list_tasks(self, status: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 200))
        with self._lock:
            if status:
                rows = self.conn.execute(
                    "SELECT * FROM orch_tasks WHERE status=? ORDER BY created_at DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT * FROM orch_tasks ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
        return [self._task_row(row) for row in rows]

    def find_inflight(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM orch_tasks WHERE status IN ('queued','running') "
                "ORDER BY created_at ASC"
            ).fetchall()
        return [self._task_row(row) for row in rows]

    def update_task(self, task_id: str, **fields: Any) -> None:
        unknown = set(fields) - TASK_FIELDS - {"plan", "gate"}
        if unknown:
            raise ValueError(f"unknown task fields: {sorted(unknown)}")
        if "plan" in fields:
            fields["plan_json"] = fields.pop("plan")
        if "gate" in fields:
            fields["gate_json"] = fields.pop("gate")
        if "plan_json" in fields and not isinstance(fields["plan_json"], str):
            fields["plan_json"] = json.dumps(fields["plan_json"], ensure_ascii=False)
        if "gate_json" in fields and not isinstance(fields["gate_json"], str):
            fields["gate_json"] = json.dumps(fields["gate_json"], ensure_ascii=False)
        now = utcnow()
        fields["updated_at"] = now
        status = fields.get("status")
        if status in TERMINAL_TASK_STATUS and not fields.get("finished_at"):
            fields["finished_at"] = now
        columns = list(fields)
        sql = "UPDATE orch_tasks SET " + ", ".join(f"{col}=?" for col in columns) + " WHERE id=?"
        with self._tx() as conn:
            conn.execute(sql, [fields[col] for col in columns] + [task_id])

    # ── stages ──────────────────────────────────────────────────────────

    def upsert_stage(self, task_id: str, stage_key: str, **fields: Any) -> dict[str, Any]:
        unknown = set(fields) - STAGE_FIELDS
        if unknown:
            raise ValueError(f"unknown stage fields: {sorted(unknown)}")
        now = utcnow()
        with self._tx() as conn:
            row = conn.execute(
                "SELECT * FROM orch_stages WHERE task_id=? AND stage_key=?", (task_id, stage_key)
            ).fetchone()
            if row is None:
                data = {name: fields.get(name) for name in STAGE_FIELDS}
                data.update({
                    "task_id": task_id,
                    "stage_key": stage_key,
                    "partner": data.get("partner") or "",
                    "input": data.get("input") or "",
                    "state": data.get("state") or "pending",
                    "output": data.get("output") or "",
                    "error": data.get("error") or "",
                    "rpc_task_id": data.get("rpc_task_id") or "",
                    "rpc_session_id": data.get("rpc_session_id") or "",
                    "attempts": int(data.get("attempts") or 0),
                    "started_at": data.get("started_at") or (now if data["state"] == "running" else ""),
                    "finished_at": data.get("finished_at") or (now if data["state"] in TERMINAL_STAGE_STATES else ""),
                    "duration_ms": int(data.get("duration_ms") or 0),
                    "rpc_calls": int(data.get("rpc_calls") or 0),
                    "source": data.get("source") or "static",
                })
                columns = list(data)
                conn.execute(
                    "INSERT INTO orch_stages(" + ", ".join(columns) + ") VALUES ("
                    + ", ".join("?" for _ in columns) + ")",
                    [data[col] for col in columns],
                )
                return data

            data = dict(row)
            for key, value in fields.items():
                if value is not None:
                    data[key] = value
            if data["state"] == "running" and not data.get("started_at"):
                data["started_at"] = now
            if data["state"] in TERMINAL_STAGE_STATES and not data.get("finished_at"):
                data["finished_at"] = now
            data["task_id"] = task_id
            data["stage_key"] = stage_key
            columns = ["task_id", "stage_key", *sorted(STAGE_FIELDS)]
            conn.execute(
                "UPDATE orch_stages SET " + ", ".join(f"{col}=?" for col in columns if col not in ("task_id", "stage_key"))
                + " WHERE task_id=? AND stage_key=?",
                [data[col] for col in columns if col not in ("task_id", "stage_key")] + [task_id, stage_key],
            )
            return data

    def get_stages(self, task_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM orch_stages WHERE task_id=? ORDER BY rowid", (task_id,)
            ).fetchall()
        return [dict(row) for row in rows]

    def stages_by_key(self, task_id: str) -> dict[str, dict[str, Any]]:
        return {str(row["stage_key"]): row for row in self.get_stages(task_id)}

    # ── events ──────────────────────────────────────────────────────────

    def append_event(self, task_id: str, kind: str,
                     detail: dict[str, Any] | None = None, stage_key: str = "") -> int:
        with self._tx() as conn:
            cur = conn.execute(
                "INSERT INTO orch_events(task_id, stage_key, kind, detail_json, created_at) "
                "VALUES (?,?,?,?,?)",
                (task_id, stage_key, kind, json.dumps(detail or {}, ensure_ascii=False), utcnow()),
            )
            return int(cur.lastrowid or 0)

    def list_events(self, task_id: str, limit: int = 200) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 1000))
        with self._lock:
            rows = self.conn.execute(
                "SELECT * FROM orch_events WHERE task_id=? ORDER BY id ASC LIMIT ?",
                (task_id, limit),
            ).fetchall()
        return [{
            "id": row["id"],
            "task_id": row["task_id"],
            "stage_key": row["stage_key"],
            "kind": row["kind"],
            "detail": json.loads(row["detail_json"] or "{}"),
            "created_at": row["created_at"],
        } for row in rows]

    # ── watchdog incidents（P1-C，只读扫描后落这张表）──────────────────

    def record_incident(self, task_id: str, stage_key: str, kind: str,
                        detail: dict[str, Any] | None = None,
                        now: str | None = None) -> int:
        now = now or utcnow()
        with self._tx() as conn:
            conn.execute(
                "INSERT INTO watchdog_incidents(task_id, stage_key, kind, detail_json, "
                "first_seen, last_seen, status) VALUES (?,?,?,?,?,?,'open') "
                "ON CONFLICT(task_id, stage_key, kind) DO UPDATE SET "
                "detail_json=excluded.detail_json, last_seen=excluded.last_seen, status='open'",
                (task_id, stage_key, kind, json.dumps(detail or {}, ensure_ascii=False), now, now),
            )
            row = conn.execute(
                "SELECT id FROM watchdog_incidents WHERE task_id=? AND stage_key=? AND kind=?",
                (task_id, stage_key, kind),
            ).fetchone()
            return int(row["id"]) if row else 0

    def list_incidents(self, status: str | None = None, limit: int = 200) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 1000))
        with self._lock:
            if status:
                rows = self.conn.execute(
                    "SELECT * FROM watchdog_incidents WHERE status=? ORDER BY last_seen DESC, id DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = self.conn.execute(
                    "SELECT * FROM watchdog_incidents ORDER BY last_seen DESC, id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [{
            "id": row["id"],
            "task_id": row["task_id"],
            "stage_key": row["stage_key"],
            "kind": row["kind"],
            "detail": json.loads(row["detail_json"] or "{}"),
            "first_seen": row["first_seen"],
            "last_seen": row["last_seen"],
            "status": row["status"],
        } for row in rows]

    def close(self) -> None:
        with self._lock:
            self.conn.close()

    @staticmethod
    def _task_row(row: sqlite3.Row) -> dict[str, Any]:
        data = dict(row)
        data["plan"] = json.loads(data.pop("plan_json") or "[]")
        data["gate"] = json.loads(data.pop("gate_json") or "{}")
        return data
