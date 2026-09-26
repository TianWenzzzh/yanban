"""把 P3 A/B 的「可用对为什么只有 9」按**处理前可判定的维度**交叉归因（零模型调用）。

为什么需要它：`g157` 那份读数只印了「可用对 9｜下限 8」，看不出另 15 对是怎么丢的，
于是"换抽样框"只能凭猜。这一台把 `g156_ab_cases.json` 的 `kind` 与 `g157` 的逐条卡片数交叉，
结论直接决定第二场（`probe_gap_subquery_ab_v2.py`）的母体。

判据（跑前写死）：
  F1 两臂卡片数必须从证据文件里**逐字 parse**（不重跑、不猜），parse 到的 case 数必须等于用例数；
  F2 交叉表按 kind 分组，每组报「尝试对数 / 可用对数（两臂都 ≥1 卡）」；
  F3 某一组可用数为 0 且尝试数 ≥5 ⇒ 必须显式印成"该维度完全不出可用对"（这是换框的依据），
     不许混在总可用率里被平均掉。
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

EV = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(
    r"E:/AIC智能体迁移包/code/yanban/docs/evidence")
CASES = EV / "g156_ab_cases.json"
RUN = EV / "g157_gap_subquery_ab.txt"
OUT = EV / "g161_frame_attrition.txt"

LINE = re.compile(r"^\[\d+\] case (\d+) 臂 ([AB])｜卡 (\d+)")


def main() -> int:
    doc = json.loads(CASES.read_text(encoding="utf-8"))
    cases = doc["cases"]
    cards: dict[int, dict[str, int]] = {}
    for line in RUN.read_text(encoding="utf-8").splitlines():
        m = LINE.match(line.strip())
        if m:
            cards.setdefault(int(m.group(1)), {})[m.group(2)] = int(m.group(3))
    if len(cards) != len(cases):
        print(f"判读：证据里 parse 到 {len(cards)} 个 case，用例却有 {len(cases)} 条 ⇒ "
              "parse 或文件配错了，不出数（RC=2）")
        return 2
    groups: dict[str, list[int]] = {}
    for i, c in enumerate(cases, 1):
        kind = str(c.get("kind") or "?")
        usable = 1 if (cards[i].get("A", 0) >= 1 and cards[i].get("B", 0) >= 1) else 0
        groups.setdefault(kind, [0, 0])
        groups[kind][0] += 1
        groups[kind][1] += usable
    lines = [
        "g161：P3 A/B 第一场的可用对为什么只有 9 —— 按处理前维度交叉归因（零模型调用）",
        f"输入：{CASES.name}（{len(cases)} 对，meta.kinds={json.dumps(doc['meta']['kinds'], ensure_ascii=False)}）"
        f" × {RUN.name}（逐行 parse 卡片数）",
        "",
        "kind｜尝试对数｜可用对数（两臂都 ≥1 卡）",
    ]
    for kind, (n, u) in sorted(groups.items(), key=lambda kv: -kv[1][1]):
        lines.append(f"{kind}｜{n}｜{u}")
    total_t = sum(v[0] for v in groups.values())
    total_u = sum(v[1] for v in groups.values())
    lines += ["", f"合计｜{total_t}｜{total_u}", ""]
    dead = [k for k, (n, u) in groups.items() if u == 0 and n >= 5]
    alive = [k for k, (n, u) in groups.items() if u and u == n]
    lines += [
        f"F2/F3 判读：{'、'.join(f'「{k}」尝试 {groups[k][0]} 对、可用 0 对 ⇒ 这个维度完全不出可用对' for k in dead) or '没有整组归零的维度'}",
        f"        {'、'.join(f'「{k}」尝试 = 可用 = {groups[k][1]} 对 ⇒ 100% 出可用对' for k in alive) or '没有整组可用的维度'}",
        "⇒ 第二场（probe_gap_subquery_ab_v2.py）的母体只取 100% 那一类（`select_ab_cases.py --only first`），"
        "并把可用对下限抬到 13（>12）；这是**新的一场预登记**，不是回头改 g157 的判据。",
    ]
    OUT.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8"))
    print("\n".join(lines))
    print(f"\n落地 {OUT.name}（{OUT.stat().st_size} 字节）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
