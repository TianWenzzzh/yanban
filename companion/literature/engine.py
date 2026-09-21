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
    """中文主题 → 英文检索关键词。

    线上实测根因：原实现让模型"输出空格分隔的关键词"却用 chat_json 按 JSON 解析，
    于是**每次**都解析失败被静默吞掉，英译从未真正生效过（有真实 key 也一样）。
    改为按文本取词，并校验结果确实不含中文才采用。
    """
    from llm import LLM_MOCK, chat

    if not _needs_en_translation(query):
        return query
    if LLM_MOCK:
        return query
    try:
        text = await chat(
            "把下面的中文研究主题转成英文学术检索关键词。只输出 3-5 个关键词本身，用空格分隔，"
            "不要编号、不要标点、不要解释：\n主题：" + query,
            temperature=0.1, max_tokens=80, retries=1, timeout=25.0)
        words = re.sub(r"\b\d+\s*[\.、）)]\s*", " ", text or "")   # 去掉 "1. " 之类的列表编号
        words = re.sub(r"[,;，；、]+", " ", words)                  # 分隔符统一成空格
        words = " ".join(words.split()).strip(" 。.=\"'“”‘’（）()[]【】")
        if words and not _needs_en_translation(words) and len(words) <= 160:
            return words
    except Exception:  # noqa: BLE001 — 翻译失败用原查询，但上层会打 query_fallback 标记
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
        "abstract": (raw.get("abstract") or "")[:1600],   # 600 → 1600：对比表抽取的落地校验只能依据入库文本，截太短会大面积「未知」
        "citation_count": raw.get("citations"),
        "open_access": bool(raw.get("open_access") or False),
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


def _attach_reasons(papers: list[dict], intent, feedback: dict | None = None) -> None:
    """打分 + 推荐理由。评分原则（§13）：引用不是唯一——近年论文不被高引老论文碾压。

    feedback={"rejected": {keys}, "favorite": {keys}}：用户反馈必须改变排序（任务书验收项）。
    """
    import math

    def keys(p: dict) -> set[str]:
        return {k for k in ((p.get("doi") or "").lower().strip(),
                            re.sub(r"\W+", "", (p.get("title") or "").lower())[:60]) if k}

    rejected = (feedback or {}).get("rejected") or set()
    favorites = (feedback or {}).get("favorite") or set()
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
        overlap = keys(p)
        if overlap & rejected:
            score -= 0.6
            reasons.append("你之前标过不相关，已降权")
        if overlap & favorites:
            score += 0.3
            reasons.append("与你收藏过的论文同一条路线")
        if not reasons:
            reasons = ["与你的研究主题语义相关"]
        p["recommendation_reason"] = reasons
        p["scores"]["final"] = round(max(0.05, min(1.0, score)), 3)


def _intent_feedback(project_id: str) -> dict | None:
    """读 Paper Memory 里用户给过的收藏/排除，喂给排序（失败不影响检索）。"""
    try:
        from companion.memory import paper_memory
        return {
            "rejected": {k for p in paper_memory.list_papers(project_id, status="rejected")
                         for k in ((p.get("doi") or "").lower().strip(),
                                   re.sub(r"\W+", "", (p.get("title") or "").lower())[:60]) if k},
            "favorite": {k for p in paper_memory.list_papers(project_id, status="favorite")
                         for k in ((p.get("doi") or "").lower().strip(),
                                   re.sub(r"\W+", "", (p.get("title") or "").lower())[:60]) if k},
        }
    except Exception:  # noqa: BLE001 — 反馈读不到就按无反馈排序
        return None


async def _attach_tldr(papers: list[dict]) -> None:
    """一句话 TLDR：LLM 从 abstract 压缩；MOCK/失败时用摘要前 120 字兜底（不新增信息）。

    红线：LLM 只碰 tldr 这一个字段，title/doi/year/venue/citations 一律保持 Provider 原值。
    """
    from llm import LLM_MOCK, chat_json

    for p in papers:
        abstract = (p.get("abstract") or "").strip()
        p["tldr"] = abstract[:120] + ("…" if len(abstract) > 120 else "")
    todo = [(i, p) for i, p in enumerate(papers[:5]) if (p.get("abstract") or "").strip()]
    if not todo or LLM_MOCK:
        return
    listing = "\n".join(f"[{i}] {p['title'][:90]} :: {(p['abstract'] or '')[:400]}" for i, p in todo)
    try:
        data = await chat_json(
            "给每篇论文写一句中文 TLDR（≤40字，只能依据给出的摘要，不得添加摘要里没有的信息）。"
            '返回 JSON：{"tldr": {"序号": "句子"}}\n\n' + listing,
            temperature=0.2, max_tokens=500)
        got = data.get("tldr") if isinstance(data, dict) else None
        if isinstance(got, dict):
            for i, p in todo:
                v = str(got.get(str(i)) or "").strip()
                if v:
                    p["tldr"] = v
    except Exception:  # noqa: BLE001 — TLDR 生成失败就留摘要兜底
        pass


# 离题滤除用的通用词：这些词命中了不算相关（生态学的 review 不该被推给做钓鱼检测的学生）。
GENERIC_TOKENS = {"review", "reviews", "study", "studies", "analysis", "approach", "based", "using",
                  "novel", "research", "system", "systems", "method", "methods", "application",
                  "effect", "effects", "result", "results", "case", "new", "a", "an", "of", "and",
                  "for", "with", "on", "in", "to", "the", "检测", "研究", "分析", "系统", "方法",
                  "综述", "基于", "应用", "问题"}


def topic_tokens(queries: list[str], topic: str = "") -> set[str]:
    toks: set[str] = set()
    for text in [*queries, topic]:
        for w in re.findall(r"[a-zA-Z]{3,}|[一-鿿]{2,6}", (text or "").lower()):
            if w not in GENERIC_TOKENS:
                toks.add(w)
    return toks


def relevance(paper: dict, tokens: set[str]) -> int:
    text = f"{paper.get('title', '')} {paper.get('abstract') or ''} {paper.get('tldr') or ''}".lower()
    return sum(1 for t in tokens if t in text)


def filter_relevant(papers: list[dict], tokens: set[str]) -> list[dict]:
    """命中主题词太少的直接不推荐；全滤光就返回空，让上层如实说"这轮没找到直接相关的"。

    两条口径都是线上实测逼出来的：
    ① 只用拉丁词判定——英译没生效时（MOCK/超时）中文主题配英文标题必然零命中，
       那跨语言不是"离题"证据，硬滤会把可用文献全滤光；
    ② 英文标题必须自己含一个主题词——只看"标题+摘要"的词数时，做 UAV 航空摄影的论文
       靠摘要里复用的 detection / learning 两个词就能混进钓鱼检测的推荐列表（轮 33 实测 2/18）。
       中文标题判不了跨语言，所以只免掉②，不免①的字数下限。
    """
    latin = {t for t in tokens if re.search(r"[a-zA-Z]", t)}
    if not latin:
        return papers
    floor = 1 if len(latin) <= 3 else 2
    kept: list[dict] = []
    for p in papers:
        title = p.get("title") or ""
        if relevance(p, latin) < floor:
            continue
        if _needs_en_translation(title) or any(t in title.lower() for t in latin):
            kept.append(p)
    return kept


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
    cjk = _needs_en_translation(base_query)
    translated = cjk and en_query != base_query
    if cjk and not translated:
        # 英译没生效（MOCK/超时/失败）会拿中文原词直送英文库——标记出来让上层如实提示。
        intent.extra["query_fallback"] = True
    # 线上实测：翻译成功时再把中文原词一起送库，会混进「变电站接地网施工」「加油站VOCs监测」
    # 这类只沾了「检测」二字的无关文献，所以译成就只用英文式查询。
    queries = [en_query] if translated else [base_query]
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
    # 离题滤除：线上盲评实测到 2/18 轮把生态学期刊推给做钓鱼检测的学生，宁可少推也不硬凑
    tokens = topic_tokens(queries, getattr(intent, "topic", "") or "")
    kept = filter_relevant(papers, tokens)
    if dropped := len(papers) - len(kept):
        intent.extra["off_topic_dropped"] = dropped
    intent.extra["low_relevance"] = bool(papers) and not kept
    papers = kept
    if year_from := intent.paper_preferences.year_from:
        strict = [p for p in papers if p.get("year") and p["year"] >= year_from - 1]
        papers = strict or papers
    _attach_reasons(papers, intent, _intent_feedback(intent.project_id))
    papers.sort(key=lambda p: -p["scores"].get("final", 0))
    top = papers[:limit]
    await _attach_tldr(top)
    return top


def search_for_intent(intent, limit: int = 8) -> list[dict]:
    """入口（同步上下文专用）：ResearchIntent → 多 Provider 检索 → 去重 → 排序 → 理由。

    注意：内部用 asyncio.run，禁止在已有事件循环中调用（FastAPI 同步端点运行于
    线程池，无此问题）。
    """
    return asyncio.run(search_for_intent_async(intent, limit))
