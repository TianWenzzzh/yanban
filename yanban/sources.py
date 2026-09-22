"""多源学术检索（literature_partner 的数据源层）。

数据源优先级：
1. Crossref（无需 key，覆盖 1.4 亿+ DOI 记录，含中文期刊）——主力
2. arXiv（英文预印本，已有）——并行补充
3. Semantic Scholar（无 key 限流极紧，暂列备用，带退避；申请 key 后可升主力）

统一输出结构化 Markdown 清单；单源失败不影响其它源（部分结果优于无结果）。
"""

from __future__ import annotations

import asyncio
import re
import xml.etree.ElementTree as ET

import httpx

ATOMIC = "{http://www.w3.org/2005/Atom}"
UA = {"User-Agent": "YanbanResearchAgent/1.0 (mailto:yanban-team@example.org)"}


def clean_abstract(raw: str) -> str:
    """Crossref 的摘要带 JATS 标记（<jats:p>…），不剥掉标签就是一堆噪声。"""
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", raw or "")).strip()


SELECT = "title,author,issued,DOI,container-title,is-referenced-by-count,abstract"


def _to_hit(it: dict) -> dict:
    title = (it.get("title") or ["(untitled)"])[0]
    authors = [f"{a.get('given', '')} {a.get('family', '')}".strip() for a in (it.get("author") or [])][:3]
    year_parts = (it.get("issued") or {}).get("date-parts") or [[None]]
    return {
        "title": title,
        "authors": authors,
        "year": year_parts[0][0],
        "venue": (it.get("container-title") or [""])[0],
        "doi": it.get("DOI", ""),
        "citations": it.get("is-referenced-by-count", 0),
        "abstract": clean_abstract(it.get("abstract"))[:1600],
    }


ABSTRACT_FILTERS = ("has-abstract:true,type:journal-article,from-pub-date:2021-01-01",
                    "has-abstract:true,type:journal-article",
                    "has-abstract:true",
                    "")   # 最后一档＝不带过滤：冷门主题宁可拿回没摘要的条目，也别空手


async def _crossref_once(topic: str, limit: int, filters: str = "") -> list[dict]:
    params = {"query": topic, "rows": min(limit, 20), "select": SELECT, "sort": "relevance"}
    if filters:
        # 逗号是 Crossref 的 AND
        params["filter"] = filters
    async with httpx.AsyncClient(timeout=30, headers=UA) as client:
        r = await client.get("https://api.crossref.org/works", params=params)
        r.raise_for_status()
    items = r.json()["message"]["items"]
    return [_to_hit(it) for it in items]


async def crossref_search(topic: str, limit: int) -> list[dict]:
    """Crossref：返回 [{title, authors, year, venue, doi, citations, abstract}]。

    带 `has-abstract:true` 是实测决定的（轮 102）：不带时 24 条检索结果里 **0 条有摘要**
    （`g66c`），而唯一给摘要的 OpenAlex 被共享出口 IP 的每日额度打满（`g66d`：Retry-After
    ≈9.6 小时）。没有摘要，`papers_block` 就只剩标题可写，综述里的 [n] 角标全对不上原文。
    逐级放松（限期刊+新 → 限期刊 → 只要有摘要 → 不限），拿到结果就停。
    """
    for filters in ABSTRACT_FILTERS:
        got = await _crossref_once(topic, limit, filters)
        if got:
            return got
    return []


async def arxiv_search_raw(topic: str, limit: int) -> list[dict]:
    """arXiv：返回统一结构（复用既有限流退避经验：429/超时退避重试）。"""
    query = " AND ".join(f"all:{w}" for w in topic.split() if w)
    params = {"search_query": query or f"all:{topic}", "start": 0, "max_results": min(limit, 20), "sortBy": "relevance"}
    root = None
    last_exc = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=45) as client:
                r = await client.get("https://export.arxiv.org/api/query", params=params)
            if r.status_code == 200:
                root = ET.fromstring(r.text)
                break
            if r.status_code == 429 or r.status_code >= 500:
                last_exc = RuntimeError(f"arXiv HTTP {r.status_code}")
                await asyncio.sleep(10 * (attempt + 1))
                continue
            r.raise_for_status()
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            await asyncio.sleep(10 * (attempt + 1))
            continue
    if root is None:
        raise RuntimeError(f"arXiv 不可用: {last_exc}")
    out = []
    for entry in root.findall(f"{ATOMIC}entry"):
        title = " ".join((entry.findtext(f"{ATOMIC}title") or "").split())
        authors = [a.findtext(f"{ATOMIC}name") for a in entry.findall(f"{ATOMIC}author")][:3]
        year = (entry.findtext(f"{ATOMIC}published") or "")[:4]
        out.append({
            "title": title,
            "authors": [a for a in authors if a],
            "year": year,
            "venue": "arXiv",
            "doi": (entry.findtext(f"{ATOMIC}id") or "").replace("http://arxiv.org/abs/", "arXiv:"),
            "citations": None,
        })
    return out


def _fmt(papers: list[dict], source: str) -> list[str]:
    lines = []
    for i, p in enumerate(papers, 1):
        authors = ", ".join(p["authors"]) if p["authors"] else "佚名"
        cit = f" · 被引 {p['citations']}" if p.get("citations") is not None else ""
        lines.append(f"{i}. **{p['title']}**")
        lines.append(f"   [{p['year']}] {authors} ｜ {p['venue'] or '未知来源'} ｜ {p['doi']}{cit} ｜ 源:{source}")
    return lines


async def multi_source_search(topic: str, limit: int = 10) -> str:
    """多源并发检索，聚合为 Markdown 清单；单源失败保留另一源结果。"""
    per = max(limit // 2, 3)
    results = await asyncio.gather(
        crossref_search(topic, per),
        arxiv_search_raw(topic, per),
        return_exceptions=True,
    )
    crossref, arxiv = results
    sections = [f"主题「{topic}」多源检索结果（Crossref + arXiv 并发）：", ""]

    if isinstance(crossref, list) and crossref:
        sections.append(f"### Crossref（期刊/会议，{len(crossref)} 篇）")
        sections.extend(_fmt(crossref, "Crossref"))
        sections.append("")
    elif isinstance(crossref, Exception):
        sections.append(f"### Crossref 暂不可用（{str(crossref)[:80]}）")
        sections.append("")

    if isinstance(arxiv, list) and arxiv:
        sections.append(f"### arXiv（预印本，{len(arxiv)} 篇）")
        sections.extend(_fmt(arxiv, "arXiv"))
    elif isinstance(arxiv, Exception):
        sections.append(f"### arXiv 暂不可用（{str(arxiv)[:80]}）")

    ok_sources = sum(1 for r in results if isinstance(r, list) and r)
    if ok_sources == 0:
        raise RuntimeError("所有数据源均不可用（可能触发限流，请约 1 分钟后重试）")
    return "\n".join(sections)
