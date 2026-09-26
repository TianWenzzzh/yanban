"""判断题打分器的体检：同一份题，能不能把"真好"和"已知更差"分开。

为什么必须先做：配对盲评因锚点不过线被作废之后，我手上只剩"判断题打分制"这把尺子。
换一把没验过的尺子不叫修仪器。所以这里用与锚点体检相同的对立面（空话 / 半截 / 编造 / 跑题），
看打分器给"好回复"与"对立面"的通过率差多少。

达标线：三类硬对立面（filler / truncated / fabricated）的通过率差各 ≥25pp，且方向为正。
不达标 → 打分器同样不能用，只剩真人盲测（G13）这一条路，必须如实上报。

跑法：uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py \\
        输出/scripts/probe_rubric_validity.py 输出/scripts/anchor_pairs.json 输出/scripts/blind_eval.py
"""
from __future__ import annotations

import json
import pathlib
import statistics
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, "/tmp")
sys.path.insert(0, ".")

import llm                                            # noqa: E402
from probe_scored_rubric import RUBRIC_PROMPT, RUBRIC_SYSTEM, SCORE_PROMPT, SCORE_SYSTEM  # noqa: E402

import os

DATA = json.loads(pathlib.Path(os.environ.get("ANCHOR_FILE", "/tmp/anchor_pairs.json"))
                   .read_text(encoding="utf-8"))
STRICT = ("filler", "truncated", "fabricated")
THRESHOLD = 0.25


def items_for(say: str) -> list[str]:
    data = llm.run_async(llm.chat_json(RUBRIC_PROMPT.format(say=say.split("学生接着说：")[0],
                                                            follow=say),
                                       system=RUBRIC_SYSTEM, temperature=0.3,
                                       max_tokens=800, retries=1, timeout=60.0))
    return [str(x).strip()[:90] for x in ((data or {}).get("items") or []) if str(x).strip()][:10]


def rate(reply: str, items: list[str], say: str) -> float:
    data = llm.run_async(llm.chat_json(
        SCORE_PROMPT.format(say=say.split("学生接着说：")[0], follow=say, reply=reply[:2000],
                            n=len(items), items="\n".join(f"{i + 1}. {t}" for i, t in enumerate(items))),
        system=SCORE_SYSTEM, temperature=0.0, max_tokens=400, retries=1, timeout=60.0))
    raw = (data or {}).get("results") if isinstance(data, dict) else data
    hits = [1 for x in (raw or []) if str(x).strip() in ("1", "true", "True", "yes")]
    return len(hits) / max(1, len(items))


def main() -> int:
    if getattr(llm, "LLM_MOCK", False):
        print("LLM_MOCK=1：打分器体检要真模型，这里不出数。")
        return 3
    gaps = {k: [] for k in DATA["anchors"][0]["bad"]}
    for case in DATA["anchors"]:
        say = case["say"]
        items = items_for(say)
        if not items:
            print("出题失败，跳过一条")
            continue
        good = rate(case["good"], items, say)
        line = [f"好回复 {100 * good:.0f}%"]
        for kind, bad in case["bad"].items():
            g = good - rate(bad, items, say)
            gaps[kind].append(g)
            line.append(f"{kind} {100 * g:+.0f}pp")
        print("  " + "｜".join(line))
    print("\n通过率的落差（好回复 − 对立面），达标线 ≥25pp：")
    bad = 0
    for kind in ("filler", "truncated", "fabricated", "off_topic"):
        v = gaps.get(kind) or []
        if not v:
            continue
        m = statistics.mean(v)
        mark = ""
        if kind in STRICT:
            ok = m >= THRESHOLD
            mark = "　✓" if ok else "　✗ 打分器分不出来"
            bad += 0 if ok else 1
        print(f"  {kind:<11} 平均 {100 * m:+.0f}pp（n={len(v)}）{mark}")
    if bad:
        print("→ 判断器打分制同样不合格：目前唯一可信的质量口径只剩真人盲测（G13）。")
        return 1
    print("→ 打分器达标，可以作为主指标使用（仍需 ≥2 次同 build 重复）。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
