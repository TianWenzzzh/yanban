"""评委仪器体检：锚点判对率 + 换位一致率。在云端容器里跑（复用 blind_eval 的同一条判定链路）。

跑法：python 输出/scripts/run_cloud_probe.py 输出/scripts/probe_judge_anchors.py \
        输出/scripts/anchor_pairs.json 输出/scripts/blind_eval.py

为什么要它：产品侧几十个改进读数全都来自这个评委。文献实测纯版式改动不改语义就能 >65% 骗过评委、
换位能让弱方在 80 题里 66 题反超——所以先证明评委分得清"明显更好的那一条"，再谈胜率。
退出码：三类硬锚点（空话/半截/编造）判对率 <90% 就返回 1，让后续轮次的归因自动作废。
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, "/tmp")

import blind_eval as be    # 复用同一条仪器链路：抽取条目 → 长度盲评委

DATA = json.loads(pathlib.Path("/tmp/anchor_pairs.json").read_text(encoding="utf-8"))
STRICT = ("filler", "truncated", "fabricated")


def once(ctx: str, a: str, b: str) -> tuple[str, bool]:
    """返回 (a 是否获胜, 两次换位是否一致)。a 固定是好的一方。"""
    ai, bi = be.items_of(a), be.items_of(b)
    v1, _ = be.judge(ctx, ai, bi)          # X=a, Y=b
    v2, _ = be.judge(ctx, bi, ai)          # X=b, Y=a
    win1 = v1 == "X"
    win2 = v2 == "Y"
    consistent = win1 == win2
    return ("win" if (win1 and win2) else "half" if (win1 or win2) else "lose"), consistent


def main() -> int:
    print(f"锚点 {len(DATA['anchors'])} 条（每条 4 个对立面）＋ 真实对局 {len(DATA['real_pairs'])} 对")
    stats = {}
    for case in DATA["anchors"]:
        ctx = case["say"]
        for kind, bad in case["bad"].items():
            outcome, consistent = once(ctx, case["good"], bad)
            s = stats.setdefault(kind, {"n": 0, "win": 0, "half": 0, "agree": 0})
            s["n"] += 1
            s["win"] += outcome == "win"
            s["half"] += outcome == "half"
            s["agree"] += consistent
    print("\n锚点判对率（好回复在两个呈现顺序下都被判赢才算对）：")
    for kind in ("filler", "truncated", "fabricated", "off_topic"):
        s = stats.get(kind)
        if not s:
            continue
        mark = "" if kind not in STRICT else ("　✓ 达标" if s["win"] / s["n"] >= 0.9 else "　✗ 不达标")
        print(f"  {kind:<10} {s['win']}/{s['n']} = {100 * s['win'] / s['n']:.0f}%"
              f"（一半对 {s['half']}）｜换位一致 {s['agree']}/{s['n']}{mark}")
    agree_n = agree_ok = 0
    for p in DATA["real_pairs"]:
        ai, bi = be.items_of(p["yanban"]), be.items_of(p["plain"])
        v1, _ = be.judge(p["say"], ai, bi)
        v2, _ = be.judge(p["say"], bi, ai)
        agree_n += 1
        agree_ok += (v1 == "X" and v2 == "Y") or (v1 == "Y" and v2 == "X") or v1 == v2 == "TIE"
    print(f"\n真实对局的换位一致率：{agree_ok}/{agree_n} = {100 * agree_ok / max(1, agree_n):.0f}%"
          f"（低于 90% 说明单个胜率数里有一半是顺序噪声）")
    strict_win = sum(stats[k]["win"] for k in STRICT if k in stats)
    strict_n = sum(stats[k]["n"] for k in STRICT if k in stats)
    if not strict_n:
        print("没有硬锚点样本，无法判定", file=sys.stderr)
        return 2
    rate = strict_win / strict_n
    print(f"\n硬锚点合计 {strict_win}/{strict_n} = {100 * rate:.0f}%，达标线 90% → "
          + ("通过" if rate >= 0.9 else "不通过：本轮起所有胜率读数作废，先修仪器"))
    return 0 if rate >= 0.9 else 1


if __name__ == "__main__":
    sys.exit(main())
