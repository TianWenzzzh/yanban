"""量产品路径真正的首字：走 `mentor.ask_stream`，从调用到第一个**正文字符**。

为什么单独做一个：轮 85 的分段探针量的是 make_plan + chat_stream 两段，而轮 91 之后
流式路径不再等整份计划（只等 actions 闭合）。要用同一把尺比 A/B，就得直接量
"用户等到第一个字"这一件事本身，而不是把各段加起来推算。

容器内跑：python /tmp/probe_stream_ttfb.py [重复次数]
"""
from __future__ import annotations

import statistics
import sys
import time

sys.path.insert(0, "/app")
sys.path.insert(0, ".")

import llm                                        # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.conversation import mentor          # noqa: E402
from companion.literature import engine            # noqa: E402

REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 3

CASES = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
    "我已经读了二十来篇多智能体协作的论文，想整理成综述，但不知道按什么线组织",
]


async def measure(user_text: str, intent, papers) -> tuple[float, float, int, str]:
    t0 = time.time()
    first = None
    n = 0
    pieces = []
    async for d in mentor.ask_stream(user_text=user_text, intent=intent, papers=papers):
        if first is None:
            first = time.time() - t0
        n += 1
        pieces.append(d)
    return (first or 0.0, time.time() - t0, n, "".join(pieces))


def main() -> int:
    if getattr(llm, "LLM_MOCK", False):
        print("LLM_MOCK=1：量不到真时延，必须云端跑。")
        return 3
    ttfb, total, lens = [], [], []
    for r in range(REPS):
        for say in CASES:
            turn = dm.prepare_turn(say, None)
            intent = turn["intent"]
            papers = engine.search_for_intent(intent, limit=8) if intent else []
            try:
                f, tot, n, text = llm.run_async(measure(say, intent, papers))
            except Exception as exc:  # noqa: BLE001 — 一条失败不许把整份测量带走
                import traceback
                traceback.print_exc(file=sys.stdout)
                print(f"!! 该样本作废：{type(exc).__name__}", flush=True)
                continue
            if not text.strip():
                print("!! 空回复，样本作废（不当 0 秒算）", flush=True)
                continue
            ttfb.append(f)
            total.append(tot)
            lens.append(float(len(text)))
            print(f"第 {r + 1} 轮｜正文首字 {f:5.1f}s｜整段 {tot:5.1f}s｜{n} 段 / {len(text)} 字"
                  f"｜plan_fail={getattr(intent, 'extra', {}).get('plan_fail', '无')}", flush=True)
    print(f"\n=== n={len(ttfb)} ===")
    print(f"正文首字中位 {statistics.median(ttfb):.1f}s（最差 {max(ttfb):.1f}s）")
    print(f"整段完成中位 {statistics.median(total):.1f}s")
    print(f"回复长度中位 {statistics.median(lens):.0f} 字")
    print("对照（轮 85/86 同实例分段推算）：正文首字约 21.2s，回复整段中位 15.8s。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
