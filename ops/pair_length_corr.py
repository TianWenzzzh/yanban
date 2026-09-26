"""从 blind_eval 的 PAIRS_JSON 转储里回答两个具体问题：
①长度是不是胜负的实质因素（在同一批数据内部比较，不靠跨轮对比）；
②评委败因词频（"更具体""更有条理"这类话到底指向什么）。

用法：python 输出/scripts/pair_length_corr.py <含 PAIRS_JSON 的文本文件> [...]
"""
from __future__ import annotations

import collections
import json
import pathlib
import re
import statistics
import sys

MARKER = "=== PAIRS_JSON ==="


def load(path: pathlib.Path) -> list[dict]:
    txt = path.read_text(encoding="utf-8", errors="replace")
    if MARKER not in txt:
        raise SystemExit(f"{path}: 没有 {MARKER}")
    return json.loads(txt.split(MARKER, 1)[1].strip().splitlines()[0])


def main() -> int:
    paths = [pathlib.Path(a) for a in sys.argv[1:]]
    if not paths:
        print(__doc__)
        return 2
    rows: list[dict] = []
    for p in paths:
        rows += load(p)

    win = [r for r in rows if "2.0" in str(r.get("outcome", ""))]
    lose = [r for r in rows if "裸问" in str(r.get("outcome", ""))]
    other = len(rows) - len(win) - len(lose)
    la = lambda r: len(str(r.get("yanban", "")))
    lb = lambda r: len(str(r.get("plain", "")))

    print(f"合并 n={len(rows)}（胜 {len(win)}／负 {len(lose)}／其他 {other}）")
    if not win or not lose:
        print("outcome 取值不认识：", sorted({str(r.get('outcome')) for r in rows}))
        return 1

    print(f"我方长度：胜局均值 {statistics.mean(map(la, win)):.0f}｜负局均值 {statistics.mean(map(la, lose)):.0f}")
    print(f"对手长度：胜局均值 {statistics.mean(map(lb, win)):.0f}｜负局均值 {statistics.mean(map(lb, lose)):.0f}")

    ranked = sorted(rows, key=la)
    half = len(ranked) // 2
    lo, hi = ranked[:half], ranked[half:]

    def f(rs: list[dict]) -> str:
        w = sum(1 for r in rs if "2.0" in str(r.get("outcome")))
        return f"{100 * w / len(rs):.0f}%"

    print(f"按我方长度切半：较短一半胜率 {f(lo)}（均值 {statistics.mean(map(la, lo)):.0f} 字）"
          f"｜较长一半 {f(hi)}（均值 {statistics.mean(map(la, hi)):.0f} 字）")

    ge = [r for r in rows if la(r) >= lb(r)]
    lt = [r for r in rows if la(r) < lb(r)]
    if ge:
        print(f"我方≥对手长度：胜 {sum(1 for r in ge if '2.0' in str(r.get('outcome')))}/{len(ge)} = {f(ge)}")
    if lt:
        print(f"我方<对手长度：胜 {sum(1 for r in lt if '2.0' in str(r.get('outcome')))}/{len(lt)} = {f(lt)}")
    ratio = [la(r) / max(1, lb(r)) for r in rows]
    print(f"长度比（我方/对手）：均值 {statistics.mean(ratio):.2f} 中位 {statistics.median(ratio):.2f}")

    print("\n评委败因（负局，按 2 字以上词根粗聚合）：")
    cnt = collections.Counter()
    for r in lose:
        reason = str(r.get("judge_reason", ""))
        for w in re.findall(r"[一-鿿]{2,6}", reason):
            cnt[w] += 1
    for w, c in cnt.most_common(14):
        print(f"  {c:>2}× {w}")
    print("\n负局样本（前 6 条评委原话）：")
    for r in lose[:6]:
        print(f"  [{la(r)}/{lb(r)} 字] {str(r.get('judge_reason',''))[:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
