"""P1 的前置测量：论文池里到底有没有「相反/局限」素材可注入？

probe_critique_depth 连测两个情景，每一节的「相反」都是 0。这有两种可能：
A) 池子里根本没有带否定/局限标记的原文 → 反证注入无从下手，是**负结果**，要照实写，
   并把矛头指回取数面（只有 Crossref 活着、单源 8 篇）；
B) 池子里有，但 survey 按「节的首句」当论断去核对时匹配不上 → 闸门该换个 claim 口径。
分不清就不许写闸门（先测量再写闸门）。容器内跑：python /tmp/probe_counter_supply.py
"""
from __future__ import annotations

import sys

sys.path.insert(0, "/app")

import llm                                                         # noqa: E402
from companion.intent.model import ResearchIntent                   # noqa: E402
from companion.literature import engine, evidence                   # noqa: E402

TOPICS = ["multi-agent collaboration", "medical image segmentation",
          "photovoltaic power forecasting"]

for topic in TOPICS:
    it = ResearchIntent(project_id="supply", topic=topic)
    papers = engine.search_for_intent(it, limit=8)
    print(f"\n=== {topic}｜池子 {len(papers)} 篇｜带摘要 "
          f"{sum(1 for p in papers if len((p.get('abstract') or '').strip()) >= 80)} 篇")
    sv = evidence.survey(topic, papers)
    print(f"  survey(topic)：支持 {sv['support']}｜相反 {sv['against']}｜核对 {sv['checked']} 篇"
          f"｜hits {[(h['idx'], h['stance']) for h in sv['hits']]}")
    neg_total = 0
    for n, p in enumerate(papers, start=1):
        recs = evidence.sources(p)
        bad = []
        for label, body in recs:
            for sent in evidence._sentences(body):
                if evidence.NEGATION_RE.search(sent):
                    bad.append((label, sent[:110]))
        if bad:
            neg_total += 1
            print(f"  [{n}] 带否定/局限标记的句子 {len(bad)} 条｜例：{bad[0][1]}")
    print(f"  判读：池子里 {neg_total}/{len(papers)} 篇含否定/局限标记；"
          f"survey(topic) 相反={sv['against']} —— 0 且 neg_total=0 才是真没料")
