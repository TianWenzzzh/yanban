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

# 「这条记忆是谁写的」只按生产写入点认：kind 不在这张表里 = 不知道，不猜一个来填。
SOURCE_WHO = {
    "user_note": "你显式让我记住",
    "paper_feedback": "你在论文上的标记",
    "assumption_feedback": "你确认/纠正了研伴的理解",
    "intent_updated": "研伴从你这轮话里抽取",
    "profile_learned": "研伴从你这轮话里学的画像",
    "state_change": "研伴状态机记的阶段切换",
    "commitment": "研伴规划时记的台账",
}


def source_label(kind: str, detail: dict | None) -> str:
    """把 events.detail_json 里已有的东西翻成一行出处；库里没有就返回空串。

    空串是有效读数，不是失败：前端据此显式写「无出处记录」。库里查不到的字段一律不补，
    因为记忆面板的意义是"这条凭什么算数"，编一句出处等于把它变成装饰。
    """
    d = detail or {}
    who = SOURCE_WHO.get(kind, "")
    if kind == "paper_feedback" and d.get("title"):
        return f"{who}：《{str(d['title'])[:80]}》"
    if kind == "assumption_feedback" and d.get("text"):
        return f"{who}：「{str(d['text'])[:60]}」"
    return who

