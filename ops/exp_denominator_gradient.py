"""离线体检：候选分母到底有没有梯度（零模型调用，直接吃 g100 已落盘的逐样本行）。

为什么先做这一步再改判据：预登记里的 P1'（接地率 `grounded/cited`）有个我没验证过的风险——
两个臂的回复常常都是"每一句都挂了角标且可核对"，于是**两边都等于 1.0**，
换分母只是从"违规撞地板"换成"接地率饱和"，再花三小时换一个未决。
g98/g100 已经各撞过一次地板，所以这次先在**已有数据**上量清楚再选。

⚠️ 边界（跑之前就想明白）：这一步是**挑尺子**，不是出新读数。
它只回答"哪个量在这批数据上有变化、平局多少"；任何"A 比 B 好"的说法在这里都不成立——
同一条数据上先挑了分母、再报胜率就是循环论证，所以这份体检**不打印 p 值、不打印谁赢**，
只打印可用性结构。真正的判定必须等 n=24 的新样本按选定的分母跑。

用法：PYTHONUTF8=1 python 输出/scripts/exp_denominator_gradient.py
"""
from __future__ import annotations

import math
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
EVID = ROOT / "code" / "yanban" / "docs" / "evidence" / "g100_plan_ab_n24.txt"
ROW = re.compile(
    r"^\[\d+\] case (\d+) 臂 ([AB])｜闸门前违规 (\d+) 条（.*?）｜闸门后 (\d+)｜"
    r"计划=(有|无)｜卡 (\d+)｜长度 (\d+)｜接地 (\d+)/(\d+)")


def need(m: int) -> int:
    """m 对不等里至少要多少对同向才双侧 p<0.05（取**最大**合格少数侧 k，门槛 = m-k）。"""
    ok = [k for k in range(m // 2 + 1)
          if 2.0 * sum(math.comb(m, i) for i in range(0, k + 1)) / 2.0 ** m < 0.05]
    return m - max(ok) if ok else -1


def load() -> list[dict]:
    rows = []
    for ln in EVID.read_text(encoding="utf-8").splitlines():
        mt = ROW.match(ln.strip())
        if not mt:
            continue
    # 只认逐样本行（`[..] case N 臂 X`），判读行与哨兵行不进来
        rows.append(dict(case=int(mt.group(1)), arm=mt.group(2), viol_pre=int(mt.group(3)),
                         viol_post=int(mt.group(4)), plan=mt.group(5) == "有", cards=int(mt.group(6)),
                         length=int(mt.group(7)), grounded=int(mt.group(8)), cited=int(mt.group(9))))
    return rows


def pairs(rows: list[dict]) -> list[tuple[dict, dict]]:
    by = {"A": {}, "B": {}}
    for r in rows:
        by[r["arm"]][r["case"]] = r
    return [(by["A"][c], by["B"][c]) for c in sorted(set(by["A"]) & set(by["B"]))]


def profile(name: str, prs: list[tuple[float, float]], note: str) -> tuple[int, int, int]:
    """一行的体检：可用对数 / 平局数 / 判显著要多少同向。**不算 p、不判胜负。**"""
    m = sum(1 for a, b in prs if a != b)
    tie = len(prs) - m
    k = need(m) if m else -1
    print(f"  {name:<22} 可用 {len(prs):>2} 对｜不等 {m:>2}｜平局 {tie:>2}"
          f"｜判显著需 {k if k > 0 else '—'}/{m or '—'}"
          + (f"（{100 * k / m:.0f}%）" if k > 0 and m else "") + f"　← {note}")
    return len(prs), tie, m


def main() -> int:
    if not EVID.is_file():
        print(f"读不到 {EVID.name} ⇒ 体检不出数（不猜）")
        return 2
    rows = load()
    if len(rows) < 2 or len({r["arm"] for r in rows}) < 2:
        print(f"逐样本行只解出 {len(rows)} 条（形状对不上就说对不上）⇒ RC=2")
        return 2
    prs = pairs(rows)
    print(f"g100 逐样本行 {len(rows)} 条 ⇒ 成对 {len(prs)} 对（本体检只描述可用性，不判胜负）")

    profile("D1 闸门前违规条数", [(x["viol_pre"], y["viol_pre"]) for x, y in prs],
            "g100 的旧 P1：平局多半是两臂都 0")
    profile("D1b 闸门后违规条数", [(x["viol_post"], y["viol_post"]) for x, y in prs],
            "闸门修完之后的残差，通常更平")

    both_cards = [(x, y) for x, y in prs if x["cards"] and y["cards"]]
    profile("D2 接地句数（绝对）", [(x["grounded"], y["grounded"]) for x, y in both_cards],
            "带卡子集；⚠️ 与长度同向才涨，是长度代理")
    ge3 = [(x, y) for x, y in both_cards if x["cited"] >= 3 and y["cited"] >= 3]
    profile("D3 接地率 cited>=3", [(x["grounded"] / x["cited"], y["grounded"] / y["cited"]) for x, y in ge3],
            "预登记的 P1'：这里平局多 = 两边都饱和 1.0")
    profile("D4 引用句数 cited", [(x["cited"], y["cited"]) for x, y in both_cards],
            "同样是长度代理，但比 D2 少一层饱和")
    # D3 被体检判死之后唯一还没试过的形状：**除以长度**而不是除以 cited——
    # 分母连续 ⇒ 不会有"两边都 1.0"的饱和，也不会把"写得长"直接当成"有净贡献"。
    dens = [(x, y) for x, y in both_cards if x["length"] and y["length"]]
    profile("D5 接地句/百字", [(100 * x["grounded"] / x["length"], 100 * y["grounded"] / y["length"])
                              for x, y in dens], "D2 除以长度：消掉长度代理，也不饱和")
    profile("D6 引用句/百字", [(100 * x["cited"] / x["length"], 100 * y["cited"] / y["length"])
                              for x, y in dens], "D4 除以长度，同上")
    profile("D7 违规/百字", [(100 * x["viol_pre"] / x["length"], 100 * y["viol_pre"] / y["length"])
                             for x, y in prs if x["length"] and y["length"]],
            "旧 P1 除以长度：把两臂都 0 的平局保住（0 仍等于 0）")
    prof_sat = sum(1 for x, y in both_cards if x["cited"] and x["grounded"] == x["cited"])
    print(f"  附：A 臂带卡且接地率=1.0 的有 {prof_sat}/{len(both_cards)} 条"
          f"（B 臂 {sum(1 for x, y in both_cards if y['cited'] and y['grounded'] == y['cited'])}/{len(both_cards)}）"
          f"⇒ D3 的分母上限就摆在这")
    print(f"\n判读：本脚本不出 p、不判谁赢（那是新样本按选定分母跑完的活）。"
          f"选分母的唯一标准是**平局占比最低且它不是长度的代理**。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
