"""检查评委的 reason 字段有没有信息量——如果它是在套话，就不该拿它当改进依据。

动机：这轮所有方向判断都引用过"评委败因词频（具体可执行 14×、更具体 15×）"。
但如果评委给 161 对写的其实是同一句话，那这个词频就是它模板的产物，不是我们内容的信号。
读法：reason 去重后的唯一值数、最常见一条的占比、以及"同一个词出现在多少比例的对局里"。

用法：python 输出/scripts/probe_reason_diversity.py <含 PAIRS_JSON 的文本文件> [...]
"""
from __future__ import annotations

import collections
import json
import pathlib
import re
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
    rows = [r for p in paths for r in load(p)]
    reasons = [str(r.get("judge_reason", "")).strip() for r in rows if r.get("judge_reason")]
    uniq = collections.Counter(reasons)
    print(f"n={len(rows)}｜reason 非空 {len(reasons)} 条｜唯一表述 {len(uniq)} 种"
          f"｜重复率 {100 * (1 - len(uniq) / max(1, len(reasons))):.0f}%")
    for text, c in uniq.most_common(8):
        print(f"  {c:>3}×（{100 * c / len(reasons):.0f}%）{text[:56]}")
    print("\n按词根的出现率（同一对局只算一次）：")
    stems = collections.Counter()
    for t in reasons:
        for w in set(re.findall(r"[一-鿿]{2,5}", t)):
            stems[w] += 1
    for w, c in stems.most_common(12):
        print(f"  {100 * c / len(reasons):>3.0f}%  {w}")
    win = [str(r.get("judge_reason", "")) for r in rows if "2.0" in str(r.get("outcome", ""))]
    lose = [str(r.get("judge_reason", "")) for r in rows if "裸问" in str(r.get("outcome", ""))]
    print(f"\n胜局 reason 平均长度 {sum(map(len, win)) / max(1, len(win)):.0f} 字"
          f"｜负局 {sum(map(len, lose)) / max(1, len(lose)):.0f} 字"
          f"｜胜局唯一表述 {len(set(win))}/{len(win)}｜负局 {len(set(lose))}/{len(lose)}")

    # 关键一问：同一个词是不是在胜局里也在说？如果是，它就不是"我们为什么输"的信号，
    # 而是评委自己的口头禅——过去几轮把它当败因来定方向，属于拿噪声当证据。
    print("\n同一词根在胜局/负局里的出现率对比（差距小＝没有信息量）：")
    for w, _c in stems.most_common(8):
        pw = sum(1 for t in win if w in t) / max(1, len(win))
        pl = sum(1 for t in lose if w in t) / max(1, len(lose))
        se = (pw * (1 - pw) / max(1, len(win)) + pl * (1 - pl) / max(1, len(lose))) ** 0.5
        z = (pl - pw) / se if se else 0.0
        print(f"  {w:<7} 胜局 {100 * pw:>3.0f}% ｜ 负局 {100 * pl:>3.0f}% ｜ 差 {100 * (pl - pw):+.0f}pp"
              f"，z={z:+.1f}" + ("　←─ 与胜负无关" if abs(z) < 2 else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
