"""Episodic Memory：重要科研决策事件的存取与检索。"""
from __future__ import annotations

from companion import db


def record(project_id: str, kind: str, summary: str, detail: dict | None = None) -> None:
    conn = db.get_conn()
    db.write_event(conn, project_id, kind, summary, detail)
    conn.commit()


def recent(project_id: str, limit: int = 20) -> list[dict]:
    rows = db.get_conn().execute(
        "SELECT kind, summary, created_at FROM events WHERE project_id=? "
        "ORDER BY id DESC LIMIT ?", (project_id, limit),
    ).fetchall()
    return [dict(r) for r in rows]
