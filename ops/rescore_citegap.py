"""用当前（新）接地判据重算一遍 probe_citation_gap 存下的现场，量化"套话降权"改了多少判定。

为什么能离线跑：探针把每条回复的带角标句与当轮论文卡的 title/abstract 都存进了 fixture，
接地判定只吃这两样。于是仪器改动可以在**同一批现场**上前后对比，不必再烧一轮云端调用。

用法：PYTHONUTF8=1 python 输出/scripts/rescore_citegap.py <fixture.json>
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, r"E:\AIC智能体迁移包\code\yanban")

from companion.literature import evidence   # noqa: E402


def classify_new(sent: str, papers: list[dict], idxs: list[int], rare) -> str:
    if not evidence._tokens(sent):
        return "unparseable"
    if any(evidence.best_spans(sent, papers[i], rare=rare)
           for i in idxs if 0 <= i < len(papers)):
        return "grounded_cited"
    if any(evidence.best_spans(sent, p, rare=rare) for p in papers):
        return "misnumbered"
    return "no_evidence"


def main() -> int:
    rows = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    order = ["grounded_cited", "misnumbered", "no_evidence", "unparseable"]
    grid: dict[tuple[str, str], int] = {}
    n_sent = 0
    for rec in rows:
        papers = rec["papers"]
        rare = evidence.rare_tokens(papers)
        for sent, idxs, old in zip(rec["cited"], rec["idxs"], rec["kinds"]):
            n_sent += 1
            key = (old, classify_new(sent, papers, idxs, rare))
            grid[key] = grid.get(key, 0) + 1
    print(f"重算 {len(rows)} 条回复 / {n_sent} 个带角标句")
    print(f"{'旧判据(行)/新判据(列)':16s}" + "".join(f"{k[:12]:>14s}" for k in order))
    for o in order:
        print(f"{o:16s}" + "".join(f"{grid.get((o, m), 0):>14d}" for m in order))
    demoted = sum(v for (o, m), v in grid.items()
                  if o == "grounded_cited" and m != "grounded_cited")
    promoted = sum(v for (o, m), v in grid.items()
                   if o != "grounded_cited" and m == "grounded_cited")
    old_ok = sum(v for (o, m), v in grid.items() if o == "grounded_cited")
    print(f"旧口径接地 {old_ok}/{n_sent}"
          f" → 新口径 {old_ok - demoted + promoted}/{n_sent}"
          f"（套话假阳性被打回 {demoted} 句，反向多认 {promoted} 句）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
