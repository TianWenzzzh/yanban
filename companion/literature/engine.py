"""文献检索引擎：ResearchIntent → 多源检索 → 去重 → 排序 → 推荐理由。

Phase A：最小桩——复用 sources.multi_source_search（Crossref+arXiv），
输出统一 Paper dict。Phase C 扩展为 Provider 体系 + OpenAlex/SemanticScholar + 七级 Ranking。
"""
from __future__ import annotations

import asyncio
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


def _needs_en_translation(text: str) -> bool:
    """含 CJK 字符 → arXiv/OpenAlex 等英文库需要英译关键词。"""
    return any("\u4e00" <= ch <= "\u9fff" for ch in text)


async def _english_query(query: str) -> str:
    """中文主题 → 英文检索关键词（LLM；MOCK/失败时返回原查询）。"""
    from llm import LLM_MOCK, chat_json

    if not _needs_en_translation(query):
        return query
    if LLM_MOCK:
        return query
    try:
        d = await chat_json(
            f'把研究主题翻译成 3-5 个英文检索关键词（学术用语，空格分隔），不要输出其他内容：\n主题：{query}',
            temperature=0.1, max_tokens=60)
        kws = d.get("keywords") if isinstance(d, dict) else None
        if isinstance(kws, list) and kws:
            return " ".join(str(k) for k in kws)
        if isinstance(d, dict) and d.get("mock"):
            return query
    except Exception:  # noqa: BLE001 — 翻译失败用原查询
        pass
    return query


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
    """打分 + 推荐理由。评分原则（§13）：引用不是唯一——近年论文不被高引老论文碾压。"""
    import math

    year_from = intent.paper_preferences.year_from
    for p in papers:
        reasons = []
        score = 0.4
        year = p.get("year")
        if year_from and year:
            if year >= year_from:
                score += 0.25
                reasons.append(f"{year} 年发表，符合你要求的近几年论文")
            else:
                score -= 0.3
        cit = p.get("citation_count") or 0
        if cit >= 50:
            score += 0.2
            reasons.append(f"被引 {cit}，是该方向的代表性工作")
        elif cit >= 10:
            score += 0.1
        if intent.topic and intent.topic.lower() in p["title"].lower():
            score += 0.15
            reasons.append("标题与你的研究主题直接匹配")
        if p.get("open_access"):
            score += 0.1
            reasons.append("开放获取，可直接阅读全文")
        if not reasons:
            reasons = ["与你的研究主题语义相关"]
        p["recommendation_reason"] = reasons
        p["scores"]["final"] = round(max(0.05, min(1.0, score)), 3)


async def search_for_intent_async(intent, limit: int = 8) -> list[dict]:
    """入口（异步）：ResearchIntent → 多 Provider 并行检索 → 去重 → 排序 → 理由。

    Provider 失败自动降级（safe_search 返回空），单源故障用户无感知。
    中文主题自动英译后再查英文库（arXiv/OpenAlex 对中文查询效果差）。
    """
    from companion.literature.providers.base import _client  # noqa: F401
    from companion.literature.providers.crossref_arxiv import ArxivProvider, CrossrefProvider
    from companion.literature.providers.openalex import OpenAlexProvider
    from companion.literature.providers.semantic_scholar import SemanticScholarProvider

    base_query = _query_from_intent(intent)
    if not base_query:
        return []
    en_query = await _english_query(base_query)
    queries = [q for q in dict.fromkeys([base_query, en_query]) if q]
    providers = [CrossrefProvider(), ArxivProvider(), OpenAlexProvider(), SemanticScholarProvider()]
    per = max(limit, 6)

    async def _gather():
        tasks = []
        for q in queries:
            tasks += [p.safe_search(q, per) for p in providers]
        return await asyncio.gather(*tasks)

    results = await _gather()
    source_names = [p.name for p in providers] * len(queries)
    papers: list[dict] = []
    for name, items in zip(source_names, results):
        papers += [_normalize(r, name) for r in (items or [])]

    papers = _dedup(papers)
    if year_from := intent.paper_preferences.year_from:
        strict = [p for p in papers if p.get("year") and p["year"] >= year_from - 1]
        papers = strict or papers
    _attach_reasons(papers, intent)
    papers.sort(key=lambda p: -p["scores"].get("final", 0))
    return papers[:limit]


def search_for_intent(intent, limit: int = 8) -> list[dict]:
    """入口（同步上下文专用）：ResearchIntent → 多 Provider 检索 → 去重 → 排序 → 理由。

    注意：内部用 asyncio.run，禁止在已有事件循环中调用（FastAPI 同步端点运行于
    线程池，无此问题）。
    """
    return asyncio.run(search_for_intent_async(intent, limit))
