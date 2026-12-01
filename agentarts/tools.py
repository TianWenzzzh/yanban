"""AgentArts MCP 工具：检索真实文献、核对引用依据。

这里只依赖研伴已有的数据源与证据模块，不引入 MCP/FastAPI，便于离线测试。
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from companion.literature import engine, evidence

MAX_LIMIT = 20
DEFAULT_LIMIT = 8


def _paper_payload(paper: dict) -> dict:
    return {
        "id": paper.get("id", ""),
        "title": paper.get("title", ""),
        "authors": paper.get("authors", []),
        "year": paper.get("year"),
        "venue": paper.get("venue", ""),
        "doi": paper.get("doi", ""),
        "url": paper.get("url", ""),
        "abstract": (paper.get("abstract") or "")[:1600],
        "tldr": paper.get("tldr", ""),
        "citation_count": paper.get("citation_count"),
        "open_access": bool(paper.get("open_access")),
        "recommendation_reason": paper.get("recommendation_reason", []),
        "scores": paper.get("scores", {}),
    }


async def _search_providers(query: str, limit: int, year_from: int | None) -> list[dict]:
    from companion.literature.providers.crossref_arxiv import ArxivProvider, CrossrefProvider
    from companion.literature.providers.openalex import OpenAlexProvider
    from companion.literature.providers.semantic_scholar import SemanticScholarProvider

    providers = [CrossrefProvider(), ArxivProvider(), OpenAlexProvider(), SemanticScholarProvider()]
    per_source = max(limit, 6)
    batches = await asyncio.gather(
        *(p.safe_search(query, per_source) for p in providers),
        return_exceptions=True,
    )

    found: list[dict] = []
    for provider, batch in zip(providers, batches):
        if isinstance(batch, BaseException):
            continue
        for raw in batch or []:
            found.append(engine.normalize_hit(raw, provider.name))

    papers = engine.dedup_papers(found)
    tokens = engine.topic_tokens([query], query)
    papers = engine.filter_relevant(papers, tokens)
    if year_from:
        filtered = [p for p in papers if p.get("year") and int(p["year"]) >= year_from]
        if filtered:
            papers = filtered
    papers.sort(key=lambda p: (-(p.get("citation_count") or 0), -(p.get("year") or 0), p.get("title", "")))
    return papers[:limit]


async def search_literature(query: str, limit: int = DEFAULT_LIMIT, year_from: int | None = None) -> dict:
    """检索真实学术文献，返回结构化论文清单。"""
    text = (query or "").strip()
    if not text:
        raise ValueError("query 不能为空")
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = DEFAULT_LIMIT
    limit = max(1, min(limit, MAX_LIMIT))
    papers = await _search_providers(text, limit, year_from)
    papers = papers[:limit]
    return {
        "query": text,
        "count": len(papers),
        "papers": [_paper_payload(p) for p in papers],
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def ground_claims(text: str, papers: list[dict], bilingual: bool = False) -> dict:
    """核对带引用标记的结论能否在给定论文原文/摘要中找到依据。

    bilingual=False 是默认值：不发起模型调用，结果可离线复算。
    """
    if not (text or "").strip():
        raise ValueError("text 不能为空")
    if not isinstance(papers, list) or not papers:
        return {
            "cited_sentences": 0,
            "grounded": 0,
            "misnumbered": 0,
            "true_gap": 0,
            "coverage": None,
            "supports": [],
            "ungrounded_samples": [],
            "rows": [],
            "note": "papers 为空，未进行依据核对",
        }
    report = evidence.grounding_report(text, papers, bilingual=bilingual)
    return {
        "cited_sentences": report["cited_sentences"],
        "grounded": report["grounded"],
        "misnumbered": report["misnumbered"],
        "true_gap": report["true_gap"],
        "coverage": report["coverage"],
        "bilingual": report["bilingual"],
        "gloss_used": report["gloss_used"],
        "supports": report["supports"],
        "ungrounded_samples": report["ungrounded_samples"],
        "rows": report["rows"],
    }
