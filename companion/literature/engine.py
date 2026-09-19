"""文献检索引擎：ResearchIntent → 多源检索 → 去重 → 排序 → 推荐理由。

Phase A：最小桩——复用 sources.multi_source_search（Crossref+arXiv），
输出统一 Paper dict。Phase C 扩展为 Provider 体系 + OpenAlex/SemanticScholar + 七级 Ranking。
"""
from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from uuid import uuid4

log = logging.getLogger("yanban.companion.literature")


def _query_from_intent(intent) -> str:
    parts = [intent.topic or ""]
    parts += [f for f in (intent.current_focus or []) if f]
    query = " ".join(p for p in parts if p).strip()
    return query or intent.user_goal[:60] or "research"


def _normalize(raw: dict, source: str) -> dict:
    """把 sources.py 原始条目规范为统一 Paper dict。"""
    title = (raw.get("title") or "").strip()
    doi = (raw.get("doi") or "").strip()
    year = raw.get("year")
    try:
        year = int(year)
    except (TypeError, ValueError):
        year = None
    return {
        "id": uuid4().hex[:12],
        "title": title,
        "authors": raw.get("authors") or [],
        "year": year,
        "venue": raw.get("venue") or "",
        "doi": doi,
        "url": raw.get("url") or (f"https://doi.org/{doi}" if doi else ""),
        "abstract": (raw.get("abstract") or "")[:600],
        "citation_count": raw.get("citations"),
        "open_access": False,
        "source": [source],
        "scores": {},
        "recommendation_reason": [],
    }


def _dedup(papers: list[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for p in papers:
        norm_title = re.sub(r"\W+", "", p["title"].lower())
        key = ("doi:" + p["doi"].lower()) if p["doi"] else ("t:" + norm_title[:60])
        if key in seen or not p["title"]:
            continue
        seen.add(key)
        out.append(p)
    return out


def _attach_reasons(papers: list[dict], intent) -> None:
    year_from = intent.paper_preferences.year_from
    for p in papers:
        reasons = []
        if year_from and p.get("year") and p["year"] >= year_from:
            reasons.append(f"{p['year']} 年发表，符合你要求的近几年论文")
        if p.get("citation_count") and p["citation_count"] >= 50:
            reasons.append(f"被引 {p['citation_count']}，是该方向的代表性工作")
        if intent.topic and intent.topic.lower() in p["title"].lower():
            reasons.append("标题与你的研究主题直接匹配")
        if p.get("open_access"):
            reasons.append("开放获取，可直接阅读全文")
        p["recommendation_reason"] = reasons or ["与你的研究主题语义相关"]
        p["scores"]["final"] = round(min(1.0, 0.4 + 0.02 * min((p.get("citation_count") or 0), 100) / 2
                                         + (0.2 if year_from and p.get("year") and p["year"] >= year_from else 0)
                                         + (0.1 if p.get("open_access") else 0)), 3)


def search_for_intent(intent, limit: int = 8) -> list[dict]:
    """入口：ResearchIntent → 结构化 Paper 列表（Crossref+arXiv 并行，复用 sources.py）。"""
    import asyncio

    from sources import arxiv_search_raw, crossref_search

    query = _query_from_intent(intent)
    if not query:
        return []
    per = max(limit, 6)

    async def _gather():
        return await asyncio.gather(
            crossref_search(query, per),
            arxiv_search_raw(query, per),
            return_exceptions=True,
        )

    try:
        crossref, arxiv = asyncio.run(_gather())
    except RuntimeError:
        return []  # 事件循环内调用时降级：无结果不阻断对话

    papers: list[dict] = []
    if isinstance(crossref, list):
        papers += [_normalize(r, "crossref") for r in crossref]
    else:
        log.warning("crossref failed: %s", crossref)
    if isinstance(arxiv, list):
        papers += [_normalize(r, "arxiv") for r in arxiv]
    else:
        log.warning("arxiv failed: %s", arxiv)

    papers = _dedup(papers)
    if year_from := intent.paper_preferences.year_from:
        strict = [p for p in papers if p.get("year") and p["year"] >= year_from - 1]
        papers = strict or papers
    _attach_reasons(papers, intent)
    papers.sort(key=lambda p: -p["scores"].get("final", 0))
    return papers[:limit]
