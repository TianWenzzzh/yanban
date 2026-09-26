"""离线复算 P2 的配对差值 CI：探针中途死了也不把几小时的调用丢掉。

为什么需要它：`probe_scored_rubric` 只在跑完整份后才打印 CI（这是预登记的规矩），
可 60 份 × 两臂要跑几个钟头，中途容器重启/网络断就什么都没了——逐样本行其实已经打在输出里。
这个脚本吃同一份公式（`ci95` 照抄探针），只把"跑完没跑完"这件事分开报：
带 RUBRIC_JSON 的 = 完整份，能当预登记结论用；只有逐样本行的 = 部分样本，如实标 n。

用法：python 输出/scripts/rescore_rubric_rows.py <探针输出文件>
自检：python 输出/scripts/rescore_rubric_rows.py --selfcheck   （手算样例不过就拒绝出数）
"""
from __future__ import annotations

import json
import math
import re
import statistics
import sys


def ci95(xs: list[float]) -> tuple[float, float]:
    """与 probe_scored_rubric.ci95 同一公式（改了那边要同步这里，否则两边读数不可比）。"""
    m = statistics.mean(xs)
    if len(xs) < 2:
        return (m, m)
    se = statistics.stdev(xs) / math.sqrt(len(xs))
    return (m - 1.96 * se, m + 1.96 * se)


def rows_from(text: str) -> tuple[list[tuple[float, float]], bool]:
    """优先吃 `=== RUBRIC_JSON ===` 之后的权威转储；没有才退回逐样本行（部分样本）。"""
    if "=== RUBRIC_JSON ===" in text:
        tail = text.split("=== RUBRIC_JSON ===", 1)[1].strip().splitlines()
        for ln in tail:
            ln = ln.strip()
            if not ln.startswith("["):
                continue
            data = json.loads(ln)
            return [(float(d["ours"]), float(d["base"])) for d in data], True
    pat = re.compile(r"2\.0 通过 (\d+)/(\d+)｜等长强基线 (\d+)/(\d+)")
    out: list[tuple[float, float]] = []
    for m in pat.finditer(text):
        o_ok, o_n, b_ok, b_n = (int(x) for x in m.groups())
        if o_n and b_n:
            out.append((o_ok / o_n, b_ok / b_n))
    return out, False


def lengths_from(text: str) -> list[tuple[int, int]]:
    """逐样本行尾的「长度 X/Y」——两臂长度是这套仪表唯一的混淆变量，必须单独报。

    为什么不能只看总均值：评委对长短有偏置（本项目实测"更长那条赢"65%，
    与《Length-Controlled AlpacaEval》arxiv.org/abs/2404.04475 一致），
    所以差值必须按"谁更长"分层看一次，否则排版差异会被读成质量差异。
    """
    return [(int(a), int(b)) for a, b in re.findall(r"长度 (\d+)/(\d+)", text)]


def pearson(pairs: list[tuple[float, float]]) -> float | None:
    if len(pairs) < 3:
        return None
    xs = [p[0] for p in pairs]
    ys = [p[1] for p in pairs]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    sxy = sum((x - mx) * (y - my) for x, y in pairs)
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx <= 0 or syy <= 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def stratify(rows: list[tuple[float, float]], lens: list[tuple[int, int]]) -> None:
    if len(rows) != len(lens):
        print(f"⚠ 长度行 {len(lens)} 条 vs 样本 {len(rows)} 份对不上——**不出分层数**，"
              f"宁可不报也不拿错位的数据算相关")
        return
    long_ours = [r[0] - r[1] for r, (lo, lb) in zip(rows, lens) if lo > lb]
    long_base = [r[0] - r[1] for r, (lo, lb) in zip(rows, lens) if lo < lb]
    same = [(r[0] - r[1]) for r, (lo, lb) in zip(rows, lens) if lo == lb]
    print(f"\n按「谁更长」分层（差值 = 2.0 通过率 − 基线通过率）：")
    for name, part in (("2.0 更长", long_ours), ("基线更长", long_base), ("一样长", same)):
        if part:
            print(f"  {name} n={len(part)}｜平均差 {100 * statistics.mean(part):+.1f}pp")
        else:
            print(f"  {name} n=0｜（这一层没有样本，不填 0）")
    r = pearson([(float(lo - lb), r0 - r1) for (r0, r1), (lo, lb) in zip(rows, lens)])
    print("长度差与通过率差的皮尔逊 r = "
          + (f"{r:+.3f}（n={len(rows)}）" if r is not None else "算不出来（样本 <3 或某一侧无变异）"))
    print("读法：如果只在「自己更长」那一层才领先，那这个领先里混着长度偏置，不能全记在内容上。")


def report(rows: list[tuple[float, float]], complete: bool, lens: list[tuple[int, int]] | None = None) -> int:
    a = [r[0] for r in rows]
    b = [r[1] for r in rows]
    lo, hi = ci95([x - y for x, y in rows])
    print(f"样本 {len(rows)} 份（{'完整份：探针自己已打印过 CI，这里是复核' if complete else '仅逐样本行 = 部分样本'}）")
    print(f"判断题通过率：2.0 = {100 * statistics.mean(a):.0f}%　等长强基线 = {100 * statistics.mean(b):.0f}%")
    print(f"逐份配对差 95% CI [{100 * lo:+.0f}pp, {100 * hi:+.0f}pp]")
    print(f"长度：2.0 中位 {statistics.median([x[0] for x in lens]) if lens else '没有'}"
          f"　基线中位 {statistics.median([x[1] for x in lens]) if lens else '没有'}")
    if lens:
        stratify(rows, lens)
    if not complete:
        print("⚠ 部分样本：这份 CI 不得当预登记结论用（预登记要 n≥57），只能说明方向。")
        return 4
    if len(rows) < 57:
        print(f"⚠ 跑完了但 n={len(rows)} < 57：CI 比设计宽，按预登记的判据要如实标注欠样本。")
        return 4
    return 0


def selfcheck() -> int:
    rows = [(1.0, 0.5), (0.5, 1.0), (1.0, 0.0)]
    diffs = [x - y for x, y in rows]
    lo, hi = ci95(diffs)
    got = (round(statistics.mean(diffs), 4), round(lo, 3), round(hi, 3))
    want = (0.3333, -0.531, 1.198)      # 手算：均值 1/3；stdev=0.76376；se=0.44096；1.96se=0.86428
    print(f"自检：均值 {got[0]}，CI {got[1]}…{got[2]}（期望 {want[0]}，{want[1]}…{want[2]}）")
    bad = 0 if got == want else 1
    # 分层与相关的手算夹具①：y 恰好 = x/800 → r 必为 +1；
    # 2.0 更长那两层差值 = 0.5 与 1.0 → 均值 0.75；基线更长那层 = −0.5。
    s1 = strat_stats(rows, [(900, 500), (400, 800), (1000, 200)])
    if s1 != (0.75, -0.5, 1.0):
        bad += 1
        print(f"❌ 分层①算错：{s1}，应为 (0.75, -0.5, 1.0)")
    else:
        print("✅ 分层①（2.0 更长→差值更大）：0.75 / -0.5 / r=+1.0")
    # 夹具②：符号反过来（谁更长谁反而输）→ r 必为 −1，防的是我把 x/y 顺序写反。
    # 手算：y = −x/1600（长度差 800/600/−800 → 通过率差 −0.5/−0.375/+0.5）
    #   2.0 更长层 = 前两条，均值 (−0.5 + −0.375)/2 = −0.4375；基线更长层 = 第三条 = +0.5。
    s2 = strat_stats([(0.2, 0.7), (0.25, 0.625), (0.75, 0.25)],
                     [(900, 100), (800, 200), (100, 900)])
    if s2 != (-0.4375, 0.5, -1.0):
        bad += 1
        print(f"❌ 分层②算错：{s2}，应为 (-0.4375, 0.5, -1.0)")
    else:
        print("✅ 分层②（反向）：2.0 更长层 -0.4375 / 基线更长层 +0.5 / r=-1.0")
    # 夹具③：行数对不上时必须拒绝出数，而不是拿错位的前 2 条硬算。
    if strat_stats([(1.0, 0.0), (0.0, 1.0)], [(100, 900)]) is not None:
        bad += 1
        print("❌ 行数不匹配却仍然出了数")
    else:
        print("✅ 分层③：长度行与样本数不一致 → 拒绝出数（None）")
    print("自检未过就不出数" if bad else "自检全过")
    return 1 if bad else 0


def strat_stats(rows: list[tuple[float, float]], lens: list[tuple[int, int]]):
    """分层统计的纯函数版（自检用）：行数不匹配返回 None。"""
    if len(rows) != len(lens):
        return None
    long_ours = [r[0] - r[1] for r, (lo, lb) in zip(rows, lens) if lo > lb]
    long_base = [r[0] - r[1] for r, (lo, lb) in zip(rows, lens) if lo < lb]
    r = pearson([(float(lo - lb), r0 - r1) for (r0, r1), (lo, lb) in zip(rows, lens)])
    if not long_ours or not long_base or r is None:
        return None
    return (round(statistics.mean(long_ours), 4), round(statistics.mean(long_base), 4), round(r, 3))


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--selfcheck":
        return selfcheck()
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    text = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    rows, complete = rows_from(text)
    if not rows:
        print("输出里一份样本都没有（既无 RUBRIC_JSON 也无逐样本行）——没有数可印，不是 0%")
        return 1
    return report(rows, complete, lengths_from(text))


if __name__ == "__main__":
    raise SystemExit(main())
