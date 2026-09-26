"""抽查产物正文（验收写的是「抽查 5 份产物亲眼读，不许只看分数」）。

只读，不改任何数据。输出每份报告：
① 各节**首句**（反证注入的作用点就在第一句，尺子也按首句核对）；
② 接地率最低那一节的**全文**；
③ 该节首句里拉丁术语的数量与 survey 复算读数。
容器内跑：python /tmp/probe_read_reports.py [份数]
"""
from __future__ import annotations

import json
import re
import sys

sys.path.insert(0, "/app")

from companion import db, knowledge                             # noqa: E402
from companion.conversation import report as R                  # noqa: E402
from companion.literature import evidence                       # noqa: E402

WANT = int(sys.argv[1]) if len(sys.argv) > 1 else 5
CITE = re.compile(r"\[\d{1,2}\]")
LATIN = re.compile(r"[A-Za-z][A-Za-z0-9\-]{4,}")

conn = db.get_conn()
rows = conn.execute(
    "SELECT id, name, updated_at FROM projects ORDER BY updated_at DESC LIMIT 120").fetchall()


def sections(body: str) -> list[tuple[str, str]]:
    return [(h, t) for h, t in R.split_sections(body)
            if h and h not in R.LOCKED_SECTIONS and t.strip()]


def worst_key(text: str, papers: list[dict]) -> float:
    cov = evidence.grounding_report(text, papers)["coverage"]
    return cov if cov is not None else 9.0


found = 0
for r in rows:
    vault = knowledge._vault(r["id"])
    if not vault.exists():
        continue
    pr = conn.execute("SELECT paper_json FROM papers WHERE project_id=? "
                      "ORDER BY created_at DESC LIMIT 8", (r["id"],)).fetchall()
    papers = []
    for p in pr:
        try:
            papers.append(json.loads(p["paper_json"]))
        except Exception:  # noqa: BLE001 — 脏行跳过，不影响抽查
            pass
    if len(papers) < 2:
        continue
    for f in sorted(vault.glob("*.md")):
        text = f.read_text(encoding="utf-8")
        if "## 引用论文" not in text:
            continue                       # 只认综述报告
        body, _tags = knowledge.strip_front(text)
        secs = sections(body)
        if len(secs) < 3:
            continue
        found += 1
        print(f"\n########## 报告 {found}｜项目 {r['id']}（{r['name'][:24]}）｜{f.name[:36]}｜{len(body)} 字")
        for head, txt in secs:
            first = R._first_sentence(txt)
            latin = LATIN.findall(first)
            print(f"  【{head[:20]}】引用句 {len(CITE.findall(txt))}｜首句拉丁术语 {latin[:3]}")
            print(f"      {first[:120]}")
        worst = min(secs, key=lambda s: worst_key(s[1], papers))
        g = evidence.grounding_report(worst[1], papers)
        sv = evidence.survey(R._first_sentence(worst[1]), papers)
        print(f"  ---- 接地最低的一节【{worst[0][:20]}】coverage={g['coverage']} "
              f"引用句 {g['cited_sentences']}｜站得住 {g['grounded']}｜挂错篇 {g['misnumbered']}｜真缺 {g['true_gap']}")
        print(f"       survey(该节首句)：支持 {sv['support']}｜相反 {sv['against']}｜核对 {sv['checked']} 篇")
        print("  >>> 全文 >>>")
        print(worst[1][:900])
        print("  <<< 结束 <<<")
        if found >= WANT:
            print(f"\n已抽查 {found} 份，停止。")
            sys.exit(0)

print(f"\n近 120 个项目里只找到 {found} 份可抽查的综述报告。")
