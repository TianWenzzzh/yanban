"""在真实评测转储上"预跑"候选闸门：先看它会抓到多少条、抓到的是不是都是输的对局。

为什么先跑这个再写生产代码：闸门一旦误伤好回复，学生拿到的就是重采样的啰嗦版本；
而 450 字这条写在提示词里，模型遵守率并不 100%——得先看清分布，才知道阈值定在哪
才既抓得到"126 字的空回复"，又不误伤"380 字但条条能用"的回复。

用法（在 code/yanban 目录下）：
    python ../../输出/scripts/probe_length_gate.py <含 PAIRS_JSON 的文本文件> [...]
"""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "code" / "yanban"))

from companion.conversation import mentor  # noqa: E402

MARKER = "=== PAIRS_JSON ==="
THRESHOLDS = (120, 200, 300, 380, 450, 600)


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
    won = lambda r: "2.0" in str(r.get("outcome", ""))
    texts = [str(r.get("yanban", "")) for r in rows]
    lens = [len(t) for t in texts]
    print(f"n={len(rows)}｜我方长度 均值 {statistics.mean(lens):.0f} 中位 {statistics.median(lens):.0f}"
          f" 最短 {min(lens)} 最长 {max(lens)}")

    print("\n阈值 → 低于阈值的条数占比、其中判负占比、以及「低长度但现有闸门全放过」的条数：")
    for th in THRESHOLDS:
        under = [r for r, n in zip(rows, lens) if n < th]
        if not under:
            print(f"  <{th:>3} 字：0 条")
            continue
        loses = [r for r in under if not won(r)]
        pas = [r for r in under
               if not any(mentor.violations(str(r.get("yanban", "")), papers=[], history=[{"role": "user"}]).values())]
        print(f"  <{th:>3} 字：{len(under):>2} 条（{100 * len(under) / len(rows):.0f}%）"
              f"｜其中判负 {len(loses)} 条（{100 * len(loses) / len(under):.0f}%）"
              f"｜现有闸门全放过 {len(pas)} 条")

    print("\n现有闸门与长度同时命中的情况（看新闸门会不会与 no_quantity 重复）：")
    n_q = sum(1 for t in texts if mentor.thin_quant(t))
    n_s = sum(1 for t in texts if mentor.no_substance(t, []))
    short300 = [t for t, n in zip(texts, lens) if n < 300]
    both = sum(1 for t in short300 if mentor.thin_quant(t) or mentor.no_substance(t, []))
    print(f"  thin_quant 命中 {n_q}/{len(rows)}｜no_substance 命中 {n_s}/{len(rows)}"
          f"｜<300 字 {len(short300)} 条中已被上述两道抓到 {both} 条 → 新闸门净新增 {len(short300) - both} 条")

    print("\n胜局长度分布（误伤风险就看这里）：")
    wl = sorted(len(str(r.get("yanban", ""))) for r in rows if won(r))
    print(f"  胜局 n={len(wl)}：{wl}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
