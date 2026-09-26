"""各 Provider 的「摘要产出率」实测：报告到底有没有原文可对。

动机（轮 102）：`g66b` 显示线上项目论文库里 `abstract` 键都在，但**长度中位 = 0**——
三个项目 18 篇论文没有一篇带摘要。这意味着：
- 综述提示词里 `mentor.papers_block(papers)` 只能给模型标题，模型写出的 [n] 角标是**凭标题的先验**，
  不是凭检索到的原文；`grounding_report` 于是大面积报「真缺口」；
- 刚上的「每节必须挂引用」闸门在这种情况下只会逼模型多挂几个对不上原文的角标 —— **补引用
  反而可能降低诚信**。所以先把这条查明，再决定闸门上不上。

用法：python /tmp/probe_abstract_yield.py　（容器内跑，走真实外网；不花模型调用）
"""
from __future__ import annotations

import sys

sys.path.insert(0, "/app")

import llm                                                         # noqa: E402
from companion.literature.providers.crossref_arxiv import (        # noqa: E402
    ArxivProvider, CrossrefProvider)
from companion.literature.providers.openalex import OpenAlexProvider       # noqa: E402
from companion.literature.providers.semantic_scholar import (      # noqa: E402
    SemanticScholarProvider)

QUERIES = ["multi-agent reinforcement learning cooperation",
           "medical image segmentation brain tumor",
           "photovoltaic power forecasting deep learning"]
PROVIDERS = [("openalex", OpenAlexProvider()), ("crossref", CrossrefProvider()),
             ("semantic_scholar", SemanticScholarProvider()), ("arxiv", ArxivProvider())]

total_n = total_abs = 0
for pname, prov in PROVIDERS:
    parts = []
    for q in QUERIES:
        try:
            got = llm.run_async(prov.search(q, limit=8))
        except Exception as exc:  # noqa: BLE001 — 一家挂了就标 ✗，不许毁掉整份读数
            parts.append(f"{q.split()[0][:6]}:✗{type(exc).__name__} {str(exc)[:70]}")
            continue
        n = len(got)
        with_abs = sum(1 for p in got if (p.get("abstract") or "").strip())
        lens = sorted(len(p.get("abstract") or "") for p in got)
        total_n += n
        total_abs += with_abs
        parts.append(f"{q.split()[0][:6]}:{with_abs}/{n}（中位 {lens[n // 2] if n else '—'} 字）")
    print(f"■ {pname:16s} " + "｜".join(parts), flush=True)

print("\n=== 汇总 ===")
print(f"带摘要条目 {total_abs}/{total_n} = {(total_abs / total_n if total_n else 0):.0%}"
      "　（四家 Provider × 三个查询合计，分子分母可与上面逐格相加核对）")
print("判读：这个比例就是「综述有多少原文可对」。若接近 0，问题不在提示词也不在接地判定，"
      "而在**检索层根本没把摘要带回来**——补引用只会补出对不上原文的角标。")
