"""轮 54（R3）：检索层查询分支 + 结果不足时回炉。

依据：《Characterizing Deep Research》(arxiv.org/html/2508.04183v1) 把"深度"操作化为
≥10 次查询 / ~20 个原子信息单元，并测出系统分层差异主要来自**分支数与回溯次数**（F1 ~0.55 vs <0.35）。
我们现在只发 1 条查询（英译成功就只用英文式），命中不足就直接少推——
少推是对的（离题滤除救过我们），但"少推"和"不再试一次"是两件事。

变体只从学生自己给过的信息拼，不引入任何外部词，避免把检索式跑偏（本仓库有前科：
把 current_focus 的"近两年/开放获取"拼进检索式，英译成 recent/open/access 污染了相关性判定）。
"""
import pathlib
import py_compile
import sys

P = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\companion\literature\engine.py")
src = P.read_text(encoding="utf-8")

OLD_FN = '''def _query_from_intent(intent) -> str:'''
NEW_FN = '''# 一条查询只覆盖主题一个面；下面这些变体都只从学生自己给过的字段里取词。
MAX_QUERY_VARIANTS = 3


def variant_queries(intent, main_query: str) -> list[str]:
    """主查询之外，再用「主题 + 学生接受的方向」「主题 + 他自己的目标说法」各拼一条。

    返回去重后的查询列表（含主查询），最多 MAX_QUERY_VARIANTS 条。
    """
    topic = (getattr(intent, "topic", "") or "").strip()
    out = [main_query]
    facets = [d.strip() for d in (getattr(intent, "accepted_directions", None) or []) if d.strip()]
    goal = (getattr(intent, "user_goal", "") or "").strip()
    for extra in facets[:1] or ([goal] if goal else []):
        piece = " ".join(extra.split()[:6]) if _is_latin(extra) else extra[:12]
        if piece and piece.lower() not in main_query.lower():
            out.append(f"{topic} {piece}".strip() if topic else piece)
    if goal and facets and goal not in " ".join(out) and len(out) < MAX_QUERY_VARIANTS:
        short = " ".join(goal.split()[:6]) if _is_latin(goal) else goal[:12]
        out.append(f"{topic} {short}".strip() if topic else short)
    return list(dict.fromkeys(q for q in out if q))[:MAX_QUERY_VARIANTS]


def _is_latin(text: str) -> bool:
    """中英混排时按空格取词，纯中文只能整段截断——送英文库时这条差异会直接影响命中。"""
    return sum(ch.isascii() for ch in text) > len(text) * 0.6


def _backfill_query(intent, queries: list[str]) -> str:
    """结果不够时的回炉式：退回到更宽的主题式（去掉修饰词），仍只用学生给过的词。"""
    topic = (getattr(intent, "topic", "") or "").strip()
    if topic and topic not in queries:
        return topic
    full = _query_from_intent(intent)
    return full if full and full not in queries else ""


'''
assert src.count(OLD_FN) == 1
src = src.replace(OLD_FN, NEW_FN, 1)

OLD_Q = '''    queries = [en_query] if translated else [base_query]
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
    papers = kept'''
NEW_Q = '''    queries = [en_query] if translated else [base_query]
    queries += [q for q in variant_queries(intent, queries[0]) if q not in queries]
    providers = [CrossrefProvider(), ArxivProvider(), OpenAlexProvider(), SemanticScholarProvider()]
    per = max(limit, 6)

    async def _gather(qs: list[str]):
        tasks = []
        for q in qs:
            tasks += [p.safe_search(q, per) for p in providers]
        return await asyncio.gather(*tasks)

    async def _collect(qs: list[str]):
        results = await _gather(qs)
        source_names = [p.name for p in providers] * len(qs)
        found: list[dict] = []
        for name, items in zip(source_names, results):
            found += [_normalize(r, name) for r in (items or [])]
        return found

    papers = _dedup(await _collect(queries))
    # 离题滤除：线上盲评实测到 2/18 轮把生态学期刊推给做钓鱼检测的学生，宁可少推也不硬凑
    tokens = topic_tokens(queries, getattr(intent, "topic", "") or "")
    kept = filter_relevant(papers, tokens)
    if dropped := len(papers) - len(kept):
        intent.extra["off_topic_dropped"] = dropped
    # 分支后仍然不足 4 篇：退回更宽的主题式再试一次（只多花一轮，不降低相关性门槛）
    wider = _backfill_query(intent, queries) if len(kept) < 4 else ""
    if wider:
        queries.append(wider)
        papers = _dedup(papers + await _collect([wider]))
        tokens = topic_tokens(queries, getattr(intent, "topic", "") or "")
        kept = filter_relevant(papers, tokens)
        intent.extra["off_topic_dropped"] = max(0, len(papers) - len(kept))
        intent.extra["query_backfilled"] = True
    intent.extra["query_variants"] = len(queries)
    intent.extra["low_relevance"] = bool(papers) and not kept
    papers = kept'''
if src.count(OLD_Q) != 1:
    print(f"检索主段锚点命中 {src.count(OLD_Q)} 次", file=sys.stderr)
    sys.exit(1)
src = src.replace(OLD_Q, NEW_Q, 1)
P.write_text(src, encoding="utf-8")
py_compile.compile(str(P), doraise=True)
print("2 处锚点命中，编译通过")
