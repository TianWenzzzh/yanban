"""「光伏功率预测」连续三轮 0 篇论文的逐步定位（`g66`/`g66e`/`g67` 都是这一条）。

产品里检索有 6 个可能吃光的环节：英译 → 查询式变体 → 各 Provider（含熔断）→ 四档摘要阶梯 →
去重 → `filter_relevant`（要求标题里真出现主题词）。日志只告诉我们"0 篇"，说不出是哪一环。
这里把每一环的中间量都打出来，**不改任何产品代码**（要改就照读数改，不猜）。

容器内跑：python /tmp/probe_zero_papers.py
"""
from __future__ import annotations

import sys

sys.path.insert(0, "/app")

import llm                                                         # noqa: E402
from companion.conversation import dialogue_manager                 # noqa: E402
from companion.literature import engine                             # noqa: E402
from companion.literature.providers import base                     # noqa: E402
from companion.literature.providers.crossref_arxiv import (         # noqa: E402
    ArxivProvider, CrossrefProvider)
from companion.literature.providers.openalex import OpenAlexProvider       # noqa: E402
from companion.literature.providers.semantic_scholar import (       # noqa: E402
    SemanticScholarProvider)

SAY = "我们实验室在做光伏功率预测，我想找一个还没人做的点"
FOLLOW = "有两年历史数据，15 分钟采样，想赶在明年春天投一篇"

turn = dialogue_manager.handle_message(SAY, None)
turn = dialogue_manager.handle_message(FOLLOW, turn["project_id"])
pid = turn["project_id"]
intent = dialogue_manager.load_intent(pid)
print(f"项目 {pid}｜topic={getattr(intent, 'topic', '')!r}")
from companion.memory import paper_memory                       # noqa: E402
saved = paper_memory.list_papers(pid)
print(f"产品这两轮实际入库 {len(saved)} 篇｜intent.extra={ {k: v for k, v in (intent.extra or {}).items() if k != 'papers'} }")

base_q = engine._query_from_intent(intent)
en_q = llm.run_async(engine._english_query(base_q))
cjk = engine._needs_en_translation(base_q)
translated = cjk and en_q != base_q
print(f"① base_query={base_q!r}")
print(f"② en_query={en_q!r}｜cjk={cjk} translated={translated}")
queries = [en_q] if translated else [base_q]
queries += [q for q in engine.variant_queries(intent, queries[0]) if q not in queries]
print(f"③ 送库查询式 {len(queries)} 条：{queries}")

PROVS = [CrossrefProvider(), ArxivProvider(), OpenAlexProvider(), SemanticScholarProvider()]
found = []
for p in PROVS:
    items = llm.run_async(p.safe_search(queries[0], 8)) or []
    ab = sum(1 for x in items if (x.get("abstract") or "").strip())
    print(f"④ {p.name:16s} 返回 {len(items):2d} 条｜带摘要 {ab:2d} 条"
          f"｜样例 {(items[0]['title'][:52] if items else '—')}")
    found += [engine._normalize(r, p.name) for r in items]

dedup = engine._dedup(found)
tokens = engine.topic_tokens(queries, getattr(intent, "topic", "") or "")
kept = engine.filter_relevant(dedup, tokens)
print(f"⑤ 去重后 {len(dedup)} 条 → filter_relevant 后 {len(kept)} 条"
      f"（丢掉 {len(dedup) - len(kept)}）")
print(f"⑥ 主题词元 {sorted(tokens)[:10]}")
for p in dedup[:5]:
    tl = (p.get("title") or "").lower()
    print(f"    命中 {sum(1 for t in tokens if t in tl)}/{len(tokens)}｜{p['title'][:60]}")
print(f"\n判读：④ 全 0 → 供给问题（Provider 被熔断或摘要阶梯太窄）；"
      f"④ 有数而 ⑤ 归零 → 相关性门槛或主题词元取错；"
      f"③ 里还是中文原词 → 英译那一步就没成。熔断余量 {len(base._OUTAGE)} 条。")
