"""计划 478 字里，每个字段各占多少——决定该删谁。

轮 87 定了性质：规划耗时 95% 是解码，所以省时间的唯一按比例杠杆是**内容量**。
但删字段等于删内容，必须先知道哪些字段贵、哪些字段其实没人消费（闸门/正文都不读它）。
这份探针只打印，不判断，也不改产品代码。

容器内跑：python /tmp/probe_plan_fields.py [重复次数]
"""
from __future__ import annotations

import json
import statistics
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, ".")

import llm                                        # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.conversation import mentor          # noqa: E402
from companion.literature import engine            # noqa: E402

REPS = int(sys.argv[1]) if len(sys.argv) > 1 else 2

SAYS = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
    "我已经读了二十来篇多智能体协作的论文，想整理成综述，但不知道按什么线组织",
]


def leaves(obj, prefix=""):
    """把计划展平成「字段路径 -> 字符数」，数组按元素计数。"""
    out = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.update(leaves(v, f"{prefix}.{k}" if prefix else k))
    elif isinstance(obj, list):
        for v in obj:
            out.update(leaves(v, prefix + "[]"))
        out[prefix + "（条目数）"] = str(len(obj))
    else:
        s = str(obj or "")
        out[prefix] = str(len(s))
    return out


acc: dict[str, list[float]] = {}
counts: dict[str, list[float]] = {}
total = []
for r in range(REPS):
    for say in SAYS:
        turn = dm.prepare_turn(say, None)
        intent = turn["intent"]
        papers = engine.search_for_intent(intent, limit=8) if intent else []
        plan = mentor.make_plan(user_text=say, intent=intent, history=None,
                                memory_ctx="", papers=papers)
        if not plan:
            print("（本轮没产出计划）", flush=True)
            continue
        flat = leaves(plan)
        size = len(json.dumps(plan, ensure_ascii=False))
        total.append(float(size))
        for k, v in flat.items():
            if k.endswith("（条目数）"):
                counts.setdefault(k, []).append(float(v))
            else:
                acc.setdefault(k, []).append(float(v))
        print(f"第 {r + 1} 轮｜计划 {size} 字", flush=True)

print(f"\n=== 每字段字符数中位（总计划中位 {med_v if False else (statistics.median(total) if total else 0):.0f} 字，n={len(total)}）===")
for k, v in sorted(acc.items(), key=lambda kv: -statistics.median(kv[1])):
    n = counts.get(k + "（条目数）")
    tag = f"×{statistics.median(n):.0f} 条" if n else ""
    print(f"{k:34s} {statistics.median(v):6.0f} 字 {tag}")
print("\n（下面这张表用来配闸门消费面：本地 grep plan_block / violations / plan_dropped 读了哪些键）")
