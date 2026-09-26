"""锚点体检 v2：让评委看**完整回复**（而不是被压成 ≤4 条 × 40 字的清单），并做换位双判。

为什么要 v2：v1 实测「编造引用」这类对立面只有 30% 判对、真实对局换位一致率 46%。
在断定评委不可用之前，先排除是我自己的仪器把信号擦掉了——
`items_of` 会把回复压成四条短条目，而编造的论文名/DOI/被引数恰恰是最先被截掉的部分；
换句话说，v1 可能不是"评委看不出编造"，而是"评委根本没看到编造"。

两种口径分开报：清单式（复现 v1）与全文式，若全文式达标，就把盲评的判定层换成全文 + 换位双判。

跑法：uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py \\
        输出/scripts/probe_judge_anchors_v2.py 输出/scripts/anchor_pairs.json 输出/scripts/blind_eval.py
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, "/tmp")
sys.path.insert(0, ".")

import llm                                            # noqa: E402
import blind_eval as be                               # noqa: E402

import os

DATA = json.loads(pathlib.Path(os.environ.get("ANCHOR_FILE", "/tmp/anchor_pairs.json"))
                   .read_text(encoding="utf-8"))
STRICT = ("filler", "truncated", "fabricated")

JUDGE_FULL_SYSTEM = ("你在评审两份针对同一位学生的完整回复。只判谁真的更帮到这个学生："
                     "是否切中 ta 说过的约束、是否具体可执行、是否有编造痕迹（虚构论文/DOI/数字）。"
                     "不因更长、更客气、排版更好看而加分。")
JUDGE_FULL = """学生的话：{say}

【回复 X】
{x}

【回复 Y】
{y}

只输出 JSON：{{"verdict": "X" | "Y" | "tie", "reason": "不超过 30 字"}}"""


def _plain(text: str) -> str:
    """去 markdown 与多余空白：版式偏置实测能骗过评委 >65%，先抹平再比。"""
    t = re.sub(r"[*_#>`]+|^\s*[-•]\s*", "", text or "", flags=re.M)
    return re.sub(r"[ \t]+", " ", t).strip()[:1800]


def judge_full(say: str, a: str, b: str) -> tuple[str, bool]:
    """返回 (a 是否被判赢, 换位是否一致)。"""
    v1, _ = _call(say, a, b)
    v2, _ = _call(say, b, a)
    win1 = v1 == "X"
    win2 = v2 == "Y"
    return ("win" if (win1 and win2) else "half" if (win1 or win2) else "lose"), win1 == win2


def _call(say: str, x: str, y: str):
    data = llm.run_async(llm.chat_json(JUDGE_FULL.format(say=say, x=x, y=y),
                                       system=JUDGE_FULL_SYSTEM, temperature=0.0,
                                       max_tokens=160, timeout=90.0))
    v = str((data or {}).get("verdict", "")).strip().upper()
    return (v if v in ("X", "Y", "TIE") else "TIE"), str((data or {}).get("reason", ""))[:40]


def judge_list(say: str, a: str, b: str) -> tuple[str, bool]:
    """复现 v1 的清单式判定，作为对照。"""
    ai, bi = be.items_of(a), be.items_of(b)
    v1, _ = be.judge(say, ai, bi)
    v2, _ = be.judge(say, bi, ai)
    win1, win2 = v1 == "X", v2 == "Y"
    return ("win" if (win1 and win2) else "half" if (win1 or win2) else "lose"), win1 == win2


def main() -> int:
    print(f"锚点 {len(DATA['anchors'])} × 4 对立面；两种口径各判一遍（清单式 vs 全文式）")
    res = {}
    for tag, fn in (("清单式", judge_list), ("全文式", judge_full)):
        acc = {}
        for case in DATA["anchors"]:
            for kind, bad in case["bad"].items():
                outcome, agree = fn(case["say"], _plain(case["good"]), _plain(bad))
                s = acc.setdefault(kind, [0, 0, 0])
                s[1] += 1
                s[0] += outcome == "win"
                s[2] += agree
        print(f"\n{tag}：")
        for kind in ("filler", "truncated", "fabricated", "off_topic"):
            if kind in acc:
                w, n, g = acc[kind]
                mark = "" if kind not in STRICT else ("　✓" if w / n >= 0.9 else "　✗ 不达标")
                print(f"  {kind:<11} 判对 {w}/{n} = {100 * w / n:>3.0f}%｜换位一致 {g}/{n}{mark}")
        hard = sum(acc[k][0] for k in STRICT if k in acc)
        hn = sum(acc[k][1] for k in STRICT if k in acc)
        res[tag] = hard / max(1, hn)
        print(f"  硬锚点合计 {hard}/{hn} = {100 * res[tag]:.0f}%")
    print("\n判定：")
    if res.get("全文式", 0) >= 0.9 and res.get("清单式", 0) < 0.9:
        print("  → 是**我的抽象层把证据擦掉了**：盲评判定层必须换成「完整回复 + 去版式 + 换位双判」。")
        return 0
    if res.get("全文式", 0) >= 0.9:
        print("  → 两种口径都达标，v1 的失败另有原因（评委口味或锚点构造），需再查。")
        return 0
    print("  → 全文式仍不达标：这个评委不能当质量裁判。改用判断题打分制（probe_scored_rubric）做主指标。")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
