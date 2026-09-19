"""对话编排入口：用户消息 → 状态机推进 → 回复。

Phase A：覆盖 DISCOVER/CLARIFY/FORMULATE 与 SEARCH 触发；
实际检索由 literature.engine 提供（Phase C 接入，Phase A 先以 stub 交付空结果+说明）。
"""
from __future__ import annotations

import json
import uuid
from typing import Any

from companion import db
from companion.conversation.interview_agent import compose_interview_reply
from companion.conversation.state_machine import State
from companion.intent.clarification import clarification_gaps
from companion.intent.extractor import extract_update
from companion.intent.model import ResearchIntent


def _conn():
    return db.get_conn()


# ── 项目与意图存取 ────────────────────────────────────────────────────
def create_project(user_id: str = "default", name: str = "") -> str:
    conn = _conn()
    pid = uuid.uuid4().hex[:12]
    now = db.utcnow()
    conn.execute(
        "INSERT INTO projects (id, user_id, name, state, created_at, updated_at) VALUES (?,?,?,?,?,?)",
        (pid, user_id, name or "新研究", State.DISCOVER.value, now, now),
    )
    conn.execute(
        "INSERT INTO research_intents (project_id, intent_json, updated_at) VALUES (?,?,?)",
        (pid, db.dumps(ResearchIntent(project_id=pid).model_dump()), now),
    )
    conn.commit()
    db.write_event(conn, pid, "project_created", f"创建研究项目 {name or pid}")
    conn.commit()
    return pid


def load_intent(project_id: str) -> ResearchIntent | None:
    row = _conn().execute(
        "SELECT intent_json FROM research_intents WHERE project_id=?", (project_id,)
    ).fetchone()
    return ResearchIntent(**json.loads(row["intent_json"])) if row else None


def save_intent(intent: ResearchIntent) -> None:
    conn = _conn()
    conn.execute(
        "UPDATE research_intents SET intent_json=?, updated_at=? WHERE project_id=?",
        (db.dumps(intent.model_dump()), db.utcnow(), intent.project_id),
    )
    conn.commit()


def set_state(project_id: str, state: State) -> None:
    conn = _conn()
    conn.execute(
        "UPDATE projects SET state=?, updated_at=? WHERE id=?",
        (state.value, db.utcnow(), project_id),
    )
    conn.commit()


def get_state(project_id: str) -> State:
    row = _conn().execute("SELECT state FROM projects WHERE id=?", (project_id,)).fetchone()
    return State(row["state"]) if row else State.DISCOVER


def add_message(project_id: str, role: str, content: str, meta: dict | None = None) -> None:
    conn = _conn()
    conv = conn.execute(
        "SELECT id FROM conversations WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
        (project_id,),
    ).fetchone()
    if not conv:
        cid = uuid.uuid4().hex[:12]
        conn.execute(
            "INSERT INTO conversations (id, project_id, created_at) VALUES (?,?,?)",
            (cid, project_id, db.utcnow()),
        )
    else:
        cid = conv["id"]
    conn.execute(
        "INSERT INTO messages (conversation_id, role, content, meta_json, created_at) VALUES (?,?,?,?,?)",
        (cid, role, content, db.dumps(meta or {}), db.utcnow()),
    )
    conn.commit()


def project_snapshot(project_id: str) -> dict[str, Any]:
    conn = _conn()
    proj = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    intent = load_intent(project_id)
    msgs = conn.execute(
        "SELECT role, content, created_at FROM messages WHERE conversation_id IN "
        "(SELECT id FROM conversations WHERE project_id=?) ORDER BY created_at LIMIT 200",
        (project_id,),
    ).fetchall()
    papers = conn.execute(
        "SELECT paper_json, status FROM papers WHERE project_id=? ORDER BY created_at DESC LIMIT 100",
        (project_id,),
    ).fetchall()
    return {
        "project_id": project_id,
        "state": proj["state"] if proj else State.DISCOVER.value,
        "intent": intent.model_dump() if intent else None,
        "messages": [dict(m) for m in msgs],
        "papers": [dict(json.loads(p["paper_json"]), status=p["status"]) for p in papers],
    }


# ── 核心入口 ─────────────────────────────────────────────────────────
def handle_message(user_text: str, project_id: str | None = None) -> dict[str, Any]:
    """用户一句话 → 推进状态机 → 回复。Phase A 主路径。"""
    if not project_id:
        project_id = create_project(name=user_text[:24])
    conn = _conn()
    if not conn.execute("SELECT id FROM projects WHERE id=?", (project_id,)).fetchone():
        raise ValueError(f"project {project_id} 不存在")
    intent = load_intent(project_id) or ResearchIntent(project_id=project_id)
    add_message(project_id, "user", user_text)

    state = get_state(project_id)
    # 1) 提取增量（规则通道）
    update = extract_update(user_text, intent)
    changed = intent.apply_update(update)
    if changed:
        save_intent(intent)
        db.write_event(conn, project_id, "intent_updated",
                       f"更新字段：{','.join(changed)}", {"changed": changed})

    papers: list[dict] = []
    # 2) 状态推进
    if state in (State.DISCOVER, State.CLARIFY):
        reply = compose_interview_reply(intent)
        if reply:
            set_state(project_id, State.CLARIFY)
            add_message(project_id, "assistant", reply, {"kind": "clarify", "changed": changed})
            gaps = list(clarification_gaps(intent))[:3]
            return {"project_id": project_id, "state": State.CLARIFY.value,
                    "reply": reply, "intent": intent.model_dump(), "gaps": gaps}
        # 信息足够 → FORMULATE
        set_state(project_id, State.FORMULATE)

    if state in (State.DISCOVER, State.CLARIFY, State.FORMULATE) or intent.confidence >= 0.62:
        set_state(project_id, State.SEARCH)
        # 检索：Phase C 接入 engine；Phase A 使用 stub（任务书允许：受阻记录绕行）
        try:
            from companion.literature.engine import search_for_intent
            from companion.memory import paper_memory
            papers = search_for_intent(intent, limit=8)
            if papers:
                paper_memory.save_many(project_id, papers, status="recommended")
        except Exception as exc:  # noqa: BLE001 — engine 未就绪或失败不阻断对话
            papers = []
            add_message(project_id, "assistant", "", {"kind": "search_error", "error": str(exc)[:200]})
        query = intent.topic or intent.user_goal[:40] or "研究文献"
        add_message(project_id, "assistant",
                    f"已按你的方向「{query}」完成一轮检索（{len(papers)} 篇），可在论文列表查看。",
                    {"kind": "search_done", "count": len(papers)})
        reply = (f"信息够了，我先按「{query}」给你第一轮文献（{len(papers)} 篇）。"
                 f"看到结果后告诉我哪些感兴趣、哪些不需要，我会继续收敛。")
        set_state(project_id, State.DELIVER)
        add_message(project_id, "assistant", reply, {"kind": "deliver"})
        return {"project_id": project_id, "state": State.DELIVER.value, "reply": reply,
                "intent": intent.model_dump(), "papers": papers}

    # 兜底：继续 CLARIFY
    reply = compose_interview_reply(intent) or "可以再多说一点你的想法吗？"
    set_state(project_id, State.CLARIFY)
    add_message(project_id, "assistant", reply, {"kind": "clarify"})
    return {"project_id": project_id, "state": State.CLARIFY.value,
            "reply": reply, "intent": intent.model_dump()}
