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


# ── PDF（Phase D）────────────────────────────────────────────────────
class FetchPdfBody(BaseModel):
    project_id: str
    paper: dict[str, Any]


@router.post("/paper/fetch-pdf")
async def fetch_pdf(body: FetchPdfBody) -> dict:
    """解析 OA 来源 → 下载缓存 → 记录路径。"""
    from companion.paper.downloader import download_pdf
    path = await download_pdf(body.paper, body.project_id)
    if not path:
        raise HTTPException(404, "未找到可下载的合法 OA PDF（该论文可能仅摘要可见）")
    paper_id = body.paper.get("id") or path.stem
    return {"paper_id": paper_id, "path": str(path), "pdf_url": f"/companion/paper/{body.project_id}/{path.name}"}


@router.get("/paper/{project_id}/{filename}")
def serve_pdf(project_id: str, filename: str):
    """流式返回已缓存的 PDF 文件。"""
    from fastapi.responses import FileResponse
    from companion.paper.downloader import PDF_DIR
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(400, "非法文件名")
    path = PDF_DIR / project_id / filename
    if not path.exists():
        raise HTTPException(404, "PDF 未缓存")
    return FileResponse(str(path), media_type="application/pdf", filename=filename)


@router.post("/paper/{project_id}/{filename}/parse")
def parse_paper_pdf(project_id: str, filename: str) -> dict:
    from companion.paper.downloader import PDF_DIR
    from companion.paper.parser import parse_pdf
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(400, "非法文件名")
    path = PDF_DIR / project_id / filename
    if not path.exists():
        raise HTTPException(404, "PDF 未缓存")
    parsed = parse_pdf(str(path))
    return {"sections": list(parsed["sections"].keys()), "pages": len(parsed["pages"]),
            "section_previews": {k: v[:200] for k, v in parsed["sections"].items()}}


class QABody(BaseModel):
    question: str
    filename: str


@router.get("/map/{project_id}")
def research_map(project_id: str) -> dict:
    """研究地图 v1：按关键词把论文聚类为路线，标记阅读状态。"""
    papers = paper_memory.list_papers(project_id)
    root: dict[str, dict] = {}
    for p in papers:
        words = {w.lower() for w in (p.get("title", "") + " " + p.get("abstract", "")).split()
                 if len(w) > 4}
        primary = p.get("title", "未分类")[:24]
        for w in sorted(words)[:2]:
            node = root.setdefault(w.capitalize(), {"papers": 0, "statuses": {}})
            node["papers"] += 1
            node["statuses"][p.get("status", "recommended")] = node["statuses"].get(p.get("status", "recommended"), 0) + 1
        root.setdefault("_titles", {}).setdefault(primary, p.get("status", "recommended"))
    return {"project_id": project_id, "routes": {k: v for k, v in root.items() if k != "_titles"},
            "titles": root.get("_titles", {})}


@router.post("/paper/{project_id}/qa")
def paper_qa(project_id: str, body: QABody) -> dict:
    from companion.paper.downloader import PDF_DIR
    from companion.paper.qa import answer_with_paper
    if "/" in body.filename or ".." in body.filename:
        raise HTTPException(400, "非法文件名")
    path = PDF_DIR / project_id / body.filename
    if not path.exists():
        raise HTTPException(404, "PDF 未缓存")
    return answer_with_paper(body.question, str(path), project_id)
