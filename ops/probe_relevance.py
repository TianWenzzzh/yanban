"""检索相关性逐篇体检：为什么这篇被留下 / 那篇被滤掉，把词和命中都打出来。

容器内跑：python /tmp/probe_relevance.py
只做检索，不发消息、不写项目数据。
"""
import asyncio
import sys

sys.path.insert(0, "/app")

from companion.intent.model import ResearchIntent           # noqa: E402
from companion.literature import engine                      # noqa: E402

TOPICS = [
    ("多模态钓鱼网站检测", ["深度学习只学过一点", "要近两年的英文文献", "开放获取优先"]),
    ("高光谱遥感图像分类", ["有一批自采数据", "没有 GPU"]),
    ("联邦学习隐私保护", ["想投 CCF 会议"]),
]


async def main() -> int:
    for topic, focus in TOPICS:
        intent = ResearchIntent(project_id="probe-rel", topic=topic, user_goal="发论文")
        intent.current_focus = focus
        base = engine._query_from_intent(intent)
        en = await engine._english_query(base)
        queries = [en] if en != base else [base]
        toks = engine.topic_tokens(queries, topic)
        from companion.literature.providers.crossref_arxiv import ArxivProvider, CrossrefProvider
        from companion.literature.providers.openalex import OpenAlexProvider
        from companion.literature.providers.semantic_scholar import SemanticScholarProvider
        providers = [CrossrefProvider(), ArxivProvider(), OpenAlexProvider(), SemanticScholarProvider()]
        results = await asyncio.gather(*[p.safe_search(queries[0], 8) for p in providers])
        papers = engine._dedup([engine._normalize(r, p.name)
                                for p, items in zip(providers, results) for r in (items or [])])
        await engine._attach_tldr(papers)
        kept = {id(p) for p in engine.filter_relevant(papers, toks)}
        print(f"\n=== 主题 {topic}｜查询「{queries[0][:60]}」｜主题词 {sorted(toks)[:12]}")
        print(f"    返回 {len(papers)} 篇，滤除 {len(papers) - len(kept)} 篇")
        for p in papers:
            pool = engine._tokens_for(p.get("title") or "", toks)
            title = (p.get("title") or "").lower()
            body = f"{p.get('title', '')} {p.get('abstract') or ''} {p.get('tldr') or ''}".lower()
            hits = sorted(t for t in pool if t in body)
            title_hits = sorted(t for t in pool if t in title)
            print(f"    {'留' if id(p) in kept else '滤'}｜命中 {len(hits)} 标题锚 {title_hits[:3]}"
                  f"｜{p.get('title', '')[:72]}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
