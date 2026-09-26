"""一次性离线测量（不进仓）：反证料到底只能从哪一路来源里长出来。

`_limitation_hits` 的取料面是 `evidence.sources(paper)` = 标题 + TLDR + 摘要（PDF 正文没有就不给）。
如果池子里 TLDR 常年为空、而否定句几乎只出现在摘要的某一段，那 P1 的供给上限就是
"摘要里作者恰好写了 However" —— 再怎么改措辞闸门都不会变。这个数决定 P1 下一步该不该转去要 PDF。
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, ".")

os.environ.setdefault("LLM_MOCK", "1")
from companion.intent.model import ResearchIntent        # noqa: E402
from companion.literature import engine, evidence        # noqa: E402

TOPICS = ["multi-agent collaboration", "medical image segmentation",
          "photovoltaic power forecasting", "graph neural network recommendation",
          "reinforcement learning robot manipulation", "federated learning privacy preserving",
          "teacher professional development online"]

rare_total = 0
per_source = {}
for topic in TOPICS:
    papers = engine.search_for_intent(ResearchIntent(project_id="src", topic=topic), limit=8)
    rare = evidence.rare_tokens(papers)
    n_abs = sum(1 for p in papers if len((p.get("abstract") or "").strip()) >= 80)
    n_tldr = sum(1 for p in papers if (p.get("tldr") or "").strip())
    where = {"标题": 0, "摘要": 0, "TLDR": 0}
    for p in papers:
        for label, body in evidence.sources(p):
            for sent in evidence._sentences(body) or ([body.strip()] if body.strip() else []):
                if not evidence.NEGATION_RE.search(sent):
                    continue
                if rare is not None and len(evidence._tokens(sent) & rare) < evidence.MIN_TOKENS:
                    continue
                where[label] = where.get(label, 0) + 1
                break
    per_source[topic] = where
    print(f"=== {topic}｜池 {len(papers)} 篇｜有摘要 {n_abs}｜有 TLDR {n_tldr}"
          f"｜可用反证句来源 {where}")
    rare_total += sum(where.values())

tot = {"标题": 0, "摘要": 0, "TLDR": 0}
for w in per_source.values():
    for k, v in w.items():
        tot[k] = tot.get(k, 0) + v
print(f"\n=== 合计可用料 {rare_total} 条的来源分布：{tot}")
print("判读：若『标题/TLDR』两路几乎为 0，说明反证只能从摘要里现捡 —— "
      "P1 的天花板由『作者是否在摘要里写了 limitation』决定，与闸门措辞无关。")
