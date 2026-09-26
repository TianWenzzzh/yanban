"""两趟版（现行 ask_stream）的计划字段完整度基线：给轮 87 单趟测出的 25% 找一个可比对象。

没有这条基线就不能说"合成一趟会把规划作用稀释"——25% 听着低，
但如果现在的两趟版也就 40%，那差值才是可承受的量；如果两趟版是 90%，25% 就是硬伤。
所以这轮先补测量，不动架构。

容器内跑：python /tmp/probe_plan_completeness.py [重复次数]
"""
from __future__ import annotations

import statistics
import sys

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
# 顶层键才是计划的结构；PLAN_BUDGET 里混着 do/with/dose/check 这类**嵌套子字段**，
# 拿它当分母会造出「完整度 25%」这种假数字（本会话第 5 次指标口径错，见轮 89 记账）。
TOP_KEYS = ["situation", "actions", "milestones", "artifact", "options",
            "pitfall", "axes", "evidence", "question"]


def selfcheck() -> int:
    """新指标必须先被一个手算样例钉住，否则它量出来什么我都可能照着做错决定。"""
    demo = {"situation": "s", "actions": [{"do": "a"}, {"do": "b"}], "milestones": [],
            "artifact": "x", "options": [{"pick": "p"}], "pitfall": "p", "axes": [],
            "evidence": [1, 2], "question": ""}
    got = fill_ratio(demo)
    hit = {k for k in TOP_KEYS if k in got[1]}
    print(f"自检：样例应判 6/9=67%，实得 {got[0]:.0%}；命中 {sorted(hit)}")
    if abs(got[0] - 6 / 9) > 0.01 or hit != {"situation", "actions", "artifact",
                                              "options", "evidence", "pitfall"}:
        print("自检不过 —— 指标定义有问题，这份测量不能用。")
        return 1
    return 0


def fill_ratio(plan):
    """返回 (命中率, 命中字段列表)。数组字段要非空才算填了。"""
    if not isinstance(plan, dict):
        return 0.0, []
    keys = [k for k in TOP_KEYS
            if plan.get(k) not in (None, "", [], {})]
    return (len(keys) / len(TOP_KEYS), keys)


def depth(plan) -> float:
    """有内容的字段里，平均写了多少字（比完整度更能说明'规划有没有真的在想'）。"""
    if not isinstance(plan, dict):
        return 0.0
    vals = [str(v) for v in plan.values() if v not in (None, "", [], {})]
    return (sum(len(v) for v in vals) / len(vals)) if vals else 0.0


def main() -> int:
    if selfcheck():
        return 1
    if getattr(llm, "LLM_MOCK", False):
        print("LLM_MOCK=1：出不了真计划。必须云端跑。")
        return 3
    ratios, depths, sizes, made = [], [], [], 0
    HITS: dict[str, int] = {}
    for r in range(REPS):
        for say in CASES:
            turn = dm.prepare_turn(say, None)
            intent = turn["intent"]
            papers = engine.search_for_intent(intent, limit=8) if intent else []
            plan = mentor.make_plan(user_text=say, intent=intent, history=None,
                                    memory_ctx="", papers=papers)
            made += bool(plan)
            ratio, keys = fill_ratio(plan)
            ratios.append(ratio)
            depths.append(depth(plan))
            sizes.append(len(str(plan or "")))
            for k in keys:
                HITS[k] = HITS.get(k, 0) + 1
            counts = {k: len(plan[k]) for k in ("actions", "milestones", "options", "axes")
                      if isinstance(plan, dict) and isinstance(plan.get(k), list)}
            print(f"第 {r + 1} 轮｜有计划={'是' if plan else '否'}｜顶层字段完整度 {ratio:.0%}"
                  f"｜每字段均 {depths[-1]:.0f} 字｜命中 {keys}｜条目数 {counts}", flush=True)
    n = len(ratios)
    print(f"\n=== 两趟版基线 n={n}（计划产出 {made}/{n}）===")
    print(f"字段完整度中位 {statistics.median(ratios):.0%}")
    print(f"有内容字段平均字数中位 {statistics.median(depths):.0f} 字")
    print(f"计划序列化长度中位 {statistics.median(sizes):.0f} 字")
    print("\n逐字段命中率（决定哪些字段是长期空转的死重量，删它们才是压规划解码的正路）：")
    for k, cnt in sorted(HITS.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {k:12s} {cnt}/{n} = {cnt / n:.0%}")
    print("\n对照（轮 87 单趟版）：字段完整度中位 25%。两者差值才是合成一趟的真实代价。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
