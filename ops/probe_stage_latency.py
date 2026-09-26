"""把 TTFB 40.9 秒拆开：检索 / 规划 / 首段生成各吃多少。

为什么先做这个：轮 84 只测到「首字前空等 40.9s、整段 74.7s」，没有证据说明这 40 秒是规划调用
（PLAN_MAX_TOKENS=2000）造成的，还是 arXiv/OpenAlex 一路 406、429 的重试与熔断造成的。
两个病因处置相反——前者砍计划配额（伤内容），后者修源与退避（不动内容）。先分解再动手。

容器内跑：python /tmp/probe_stage_latency.py [重复次数]
"""
from __future__ import annotations

import statistics
import sys
import time

sys.path.insert(0, "/app")
sys.path.insert(0, ".")

import llm                                        # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.conversation import mentor         # noqa: E402
from companion.literature import engine           # noqa: E402

REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 2

CASES = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
]


def med(xs: list[float]) -> float:
    return statistics.median(xs) if xs else float("nan")


async def first_and_total(prompt: str) -> tuple[float, float, int]:
    """返回 (首段耗时, 整段耗时, 段数)。"""
    t0 = time.time()
    first = None
    n = 0
    async for delta in mentor.chat_stream(prompt, system=mentor.SYSTEM, temperature=0.7,
                                         max_tokens=mentor.REPLY_MAX_TOKENS,
                                         timeout=mentor.REPLY_TIMEOUT):
        if first is None:
            first = time.time() - t0
        n += 1
    return (first if first is not None else 0.0, time.time() - t0, n)


def main() -> int:
    if getattr(llm, "LLM_MOCK", False):
        print("LLM_MOCK=1：通道是假的，量不到真时延。必须在云端跑。")
        return 3
    t_search, t_plan, t_first, t_full, n_papers, plan_hit = [], [], [], [], [], 0
    for r in range(REPS):
        for say in CASES:
            turn = dm.prepare_turn(say, None)
            intent = turn["intent"]

            t0 = time.time()
            papers = engine.search_for_intent(intent, limit=8) if intent else []
            t_search.append(time.time() - t0)
            n_papers.append(float(len(papers)))

            t0 = time.time()
            plan = mentor.make_plan(user_text=say, intent=intent, history=None,
                                    memory_ctx="", papers=papers)
            t_plan.append(time.time() - t0)
            plan_hit += bool(plan)

            prompt = mentor.build_prompt(user_text=say, intent=intent, history=None,
                                         memory_ctx="", papers=papers,
                                         gaps=turn.get("gaps"), plan=plan)
            try:
                f, tot, n = llm.run_async(first_and_total(prompt))
            except Exception as exc:  # noqa: BLE001 — 单点失败不该毁掉整份测量
                print(f"  流式异常 {type(exc).__name__}: {str(exc)[:120]}", flush=True)
                continue
            t_first.append(f)
            t_full.append(tot)
            print(f"第 {r + 1} 轮｜检索 {t_search[-1]:5.1f}s（{len(papers)} 篇）"
                  f"｜规划 {t_plan[-1]:5.1f}s（{'有' if plan else '无'}计划）"
                  f"｜回复首段 {f:5.1f}s｜回复整段 {tot:5.1f}s｜{n} 段", flush=True)

    print(f"\n=== 中位数（n={len(t_search)}，计划产出 {plan_hit}/{len(t_search)}）===")
    print(f"检索        {med(t_search):6.1f}s   论文数中位 {med(n_papers):.0f} 篇")
    print(f"规划调用    {med(t_plan):6.1f}s   ← 首字之前必须等它")
    print(f"回复首段    {med(t_first):6.1f}s")
    print(f"回复整段    {med(t_full):6.1f}s")
    print(f"首字前合计（检索+规划）≈ {med(t_search) + med(t_plan):.1f}s")
    share = (med(t_plan) / max(0.01, med(t_search) + med(t_plan)))
    print(f"规划占首字前比例 ≈ {share:.0%}")
    print("\n判读口径：规划占大头 → 砍配额/拆小；检索占大头 → 修源与退避，别动内容质量。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
