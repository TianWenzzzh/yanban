"""研伴 2.0 Companion API：全部挂载在 /companion 前缀（追加式，不动既有端点）。"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from companion import db
from companion.conversation import dialogue_manager
from companion.conversation.state_machine import State
from companion.literature import engine
from companion.memory import paper_memory, project_memory, user_memory

router = APIRouter(prefix="/companion", tags=["companion-2.0"])


class ChatBody(BaseModel):
    user_text: str
    project_id: str | None = None
    user_id: str = "default"


class FeedbackBody(BaseModel):
    project_id: str
    paper: dict[str, Any]
    status: str  # recommended | to_read | read | favorite | rejected
    reason: str = ""


class SearchBody(BaseModel):
    project_id: str
    limit: int = 8


# ── 项目与会话 ────────────────────────────────────────────────────────
@router.post("/project")
def create_project(body: dict | None = None) -> dict:
    name = (body or {}).get("name", "")
    user = (body or {}).get("user_id", "default")
    pid = project_memory.create_project(user_id=user_id, name=name)
    return {"project_id": pid}


@router.get("/project/{project_id}")
def get_project(project_id: str) -> dict:
    snap = dialogue_manager.project_snapshot(project_id)
    if snap["intent"] is None and not snap["messages"]:
        raise HTTPException(404, f"project {project_id} 不存在")
    return snap


@router.post("/chat")
def chat(body: ChatBody) -> dict:
    if not body.user_text.strip():
        raise HTTPException(400, "user_text 不能为空")
    try:
        return dialogue_manager.handle_message(body.user_text.strip(), body.project_id)
    except ValueError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.post("/search")
def run_search(body: SearchBody) -> dict:
    intent = dialogue_manager.load_intent(body.project_id)
    if intent is None:
        raise HTTPException(404, f"project {body.project_id} 不存在")
    papers = engine.search_for_intent(intent, limit=body.limit)
    paper_memory.save_many(body.project_id, papers, status="recommended")
    return {"count": len(papers), "papers": papers}


# ── 反馈（写 Paper Memory，影响下一轮 Ranking）────────────────────────
@router.post("/paper/feedback")
def paper_feedback(body: FeedbackBody) -> dict:
    rec = paper_memory.record_feedback(
        project_id=body.project_id, paper=body.paper, status=body.status, reason=body.reason,
    )
    return {"ok": True, "paper_memory": rec}


@router.get("/paper/{project_id}")
def list_papers(project_id: str, status: str | None = None) -> dict:
    return {"papers": paper_memory.list_papers(project_id, status=status)}


# ── 用户与记忆（只读快照）────────────────────────────────────────────
@router.get("/memory/{user_id}")
def memory_snapshot(user_id: str) -> dict:
    return user_memory.snapshot(user_id)
