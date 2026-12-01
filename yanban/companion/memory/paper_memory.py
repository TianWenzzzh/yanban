"""Paper Memory：记录用户对每篇论文的行为与反馈，驱动下一轮 Ranking。"""
from __future__ import annotations

import json

from companion import db
from companion.literature.engine import paper_key


def _identity_key(paper: dict) -> tuple[str, str] | None:
    key = paper_key(paper)
    if key:
        return key
    doi = str(paper.get("doi") or "").strip().casefold()
    legacy = doi.removeprefix("https://doi.org/").removeprefix("http://doi.org/").removeprefix("doi:").strip()
    return ("legacy-doi", legacy) if legacy else None


def _identity_keys(paper: dict) -> set[tuple[str, str]]:
    key = _identity_key(paper)
    return ({key} if key else set()) | {('arxiv', alias) for alias in paper.get('arxiv_aliases') or []}


def _compatible_title_match(paper: dict, existing: dict) -> bool:
    before, after = _identity_keys(existing), _identity_keys(paper)
    if not before and not after:
        return True
    if not before or not after:
        return False
    combined = before | after
    # 同 kind 出现两个不同值（不同 DOI 或不同 arXiv ID）＝冲突，题名不足以合并；
    # 预印本(arxiv)↔发表版(doi)是不同 kind，可作别名桥接。与 engine._paper_groups 同口径。
    return len(combined) == len({kind for kind, _ in combined})


def _title_key(paper: dict) -> str:
    return " ".join(str(paper.get("title") or "").casefold().split())


def save_many(project_id: str, papers: list[dict], status: str = "recommended") -> int:
    """入库并让检索结果复用同一项目下已存在的论文 ID 和反馈。"""
    conn = db.get_conn()
    now = db.utcnow()
    inserted = 0
    existing = list_papers(project_id)
    for paper in papers:
        identities = _identity_keys(paper)
        title = _title_key(paper)
        match = next((item for item in existing if identities & _identity_keys(item)), None)
        if match is None and title:
            matches = [item for item in existing if _title_key(item) == title
                       and _compatible_title_match(paper, item)]
            if len(matches) == 1:
                match = matches[0]
        if match is not None:
            stored = {k: v for k, v in match.items() if k not in {"status", "user_feedback"}}
            updated = {**stored, **{k: v for k, v in paper.items() if v and k not in {"status", "user_feedback"}},
                       "id": match["id"]}
            if updated != stored:
                conn.execute("UPDATE papers SET paper_json=? WHERE id=? AND project_id=?",
                             (json.dumps(updated, ensure_ascii=False), match["id"], project_id))
            paper.update(updated, status=match["status"], user_feedback=match["user_feedback"])
            continue
        conn.execute(
            "INSERT INTO papers (id, project_id, paper_json, status, created_at) VALUES (?,?,?,?,?)",
            (paper.get("id"), project_id, json.dumps(paper, ensure_ascii=False), status, now),
        )
        existing.append(dict(paper, status=status, user_feedback=""))
        inserted += 1
    conn.commit()
    return inserted


def record_feedback(project_id: str, paper: dict, status: str, reason: str = "") -> dict:
    """用户反馈（favorite/read/rejected/too_hard...）→ upsert Paper Memory。"""
    conn = db.get_conn()
    title = paper.get("title", "")
    row = conn.execute(
        "SELECT id FROM papers WHERE project_id=? AND paper_json LIKE ?",
        (project_id, f'%{title[:60]}%'),
    ).fetchone()
    pid = paper.get("id")
    if pid and not conn.execute("SELECT 1 FROM papers WHERE id=? AND project_id=?", (pid, project_id)).fetchone():
        pid = None  # 显式 id 不属于本项目：不用它，避免 ON CONFLICT 改写他项目那条
    pid = pid or (row["id"] if row else __import__("uuid").uuid4().hex[:12])
    existing = conn.execute("SELECT paper_json FROM papers WHERE id=? AND project_id=?", (pid, project_id)).fetchone()
    merged = json.loads(existing["paper_json"]) if existing else paper
    merged.update({k: v for k, v in paper.items() if v})
    merged["id"] = pid  # blob 内 id 必须等于本项目行键，避免把他项目 id 带进本项目
    conn.execute(
        "INSERT INTO papers (id, project_id, paper_json, status, user_feedback, created_at) "
        "VALUES (?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET status=excluded.status, "
        "user_feedback=excluded.user_feedback, paper_json=excluded.paper_json",
        (pid, project_id, json.dumps(merged, ensure_ascii=False), status, reason, db.utcnow()),
    )
    db.write_event(conn, project_id, "paper_feedback",
                   f"论文[{title[:40]}] 状态→{status}" + (f"（{reason}）" if reason else ""),
                   {"status": status, "reason": reason, "title": title})
    conn.commit()
    return {"paper_id": pid, "title": title, "status": status, "reason": reason}


def list_papers(project_id: str, status: str | None = None) -> list[dict]:
    if status:
        rows = db.get_conn().execute(
            "SELECT paper_json, status, user_feedback FROM papers WHERE project_id=? AND status=? "
            "ORDER BY created_at DESC", (project_id, status),
        ).fetchall()
    else:
        rows = db.get_conn().execute(
            "SELECT paper_json, status, user_feedback FROM papers WHERE project_id=? "
            "ORDER BY created_at DESC", (project_id,),
        ).fetchall()
    return [dict(json.loads(r["paper_json"]), status=r["status"], user_feedback=r["user_feedback"]) for r in rows]


def visible_papers(project_id: str, *, status: str | None = None, year_from: int = 0,
                   open_access: bool = False, min_citations: int = 0,
                   sort: str = "relevance") -> list[dict]:
    """表内可见的那批料：**筛选与排序只在这里实现一次**，导出端与列表端都走它。

    为什么要收在一处：前台表格按这三个条件筛（它需要保留全量来做"N/M 篇"的分母），
    导出端一旦各写一遍筛法，"导出与表内逐行一致"就迟早各说一套。
    排序同值时按 id 二次排（再退到标题），否则同一份库两次打开顺序会抖。
    """
    rows = list_papers(project_id, status=status)
    out = [p for p in rows
           if (not year_from or (p.get("year") or 0) >= year_from)
           and (not open_access or p.get("open_access"))
           and (p.get("citation_count") or 0) >= min_citations]
    if sort in ("citations", "year"):
        key = "citation_count" if sort == "citations" else "year"
        out.sort(key=lambda p: (-(p.get(key) or 0), str(p.get("id") or p.get("title") or "")))
    elif sort != "relevance":
        raise ValueError(f"sort 只支持 relevance / citations / year，收到 {sort!r}")
    return out


def library_counts(project_id: str) -> dict[str, int]:
    """本项目库里现成的料：有摘要的篇数、PDF 已缓存的篇数（顶部计数条用）。"""
    rows = db.get_conn().execute(
        "SELECT id, paper_json FROM papers WHERE project_id=?", (project_id,),
    ).fetchall()
    from companion.paper.downloader import pdf_path_for
    abstracts = pdfs = 0
    for r in rows:
        if (json.loads(r["paper_json"]).get("abstract") or "").strip():
            abstracts += 1
        if pdf_path_for(project_id, r["id"]):
            pdfs += 1
    return {"abstracts": abstracts, "pdfs": pdfs}
