"""查「报告里有角标、接地却是 0.0」到底是产品问题还是测量口径问题。

动机：`g66` 里 case 1 的「相关工作分类」有 6 个引用句，`grounding_report` 却给 coverage=0.0
（同一节在 `g65` 是 0.833）。两种解释完全不同：
① 论文库里摘要缺失 → 探针拿的池子根本没文本可对，0.0 是「测不了」被印成了「没依据」；
② 摘要在，但那 6 句确实对不上任何摘要 → 真的挂了空引用，比没引用更糟。
区分办法：把最新几个项目的摘要长度分布打出来，再对它们已落盘的综述用同一份池子复算。

容器内跑：python /tmp/probe_abstract_pool.py
"""
from __future__ import annotations

import sys

sys.path.insert(0, "/app")

import companion.db as db_module                                     # noqa: E402
import companion.knowledge as knowledge                              # noqa: E402
from companion.conversation import report                             # noqa: E402
from companion.literature import evidence                             # noqa: E402
from companion.memory import paper_memory                             # noqa: E402

conn = db_module.get_conn()
rows = list(conn.execute(
    "select id, name from projects order by created_at desc limit 6"))
print(f"最新 {len(rows)} 个项目（探针每跑一次就新建项目，最新这几个都是探针留下的）")
for pid, name in rows:
    papers = [p for p in paper_memory.list_papers(pid) if p.get("title")]
    lens = sorted(len(p.get("abstract") or "") for p in papers)
    print(f"\n■ {str(name)[:26]:28s} pid={pid} 论文 {len(papers)} 篇"
          f"｜摘要>200 字 {sum(1 for x in lens if x > 200)} 篇"
          f"｜长度中位 {lens[len(lens) // 2] if lens else '—'}"
          f"｜有 tldr {sum(1 for p in papers if p.get('tldr'))} 篇"
          f"｜键 {sorted({k for p in papers for k in p})[:12]}")
    title = next((n["note"] for n in knowledge.list_notes(pid)
                  if str(n["note"]).startswith("综述")), None)
    if not title:
        continue
    body, _tags = knowledge.strip_front(knowledge.get_note(pid, title) or "")
    if "降级骨架" in body:
        print("    降级报告，不调模型 → 不参与接地统计")
        continue
    for head, text in [s for s in report.split_sections(body) if s[1].strip()]:
        gr = evidence.grounding_report(text, papers)
        if gr["cited_sentences"]:
            print(f"    {head[:20]:22s} 引用句 {gr['cited_sentences']}｜可核对 {gr['grounded']}"
                  f"｜编号错位 {gr['misnumbered']}｜真缺口 {gr['true_gap']}"
                  f"｜coverage {gr['coverage']}")
