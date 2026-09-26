"""单趟流式（计划+正文一次生成）可行性测量：先量清楚再决定要不要改架构。

背景（轮 84-86 的实测链）：内容首字 40.9s 里规划调用占 19.1s，而回复流自己只要 0.7s；
砍计划配额无效（模型不贴着「≤N 字」写）。剩下的两条路里，"真删字段"要先有质量口径，
另一条是**把规划与正文合成一次流式生成**——首字立刻有，计划仍是正文的前置。
这是 Perplexity/WorkBuddy 那类产品的常见形态（先把"思路"显示出来，再写正文）。

但动架构之前必须先量三件事，否则就是拿重构赌一个没验证过的假设：
1. 同一个模型能不能在一条流里先给出**可解析的 JSON 计划**、再给正文（分隔符遵守率）；
2. 合成一趟之后 TTFB 与整段耗时各是多少（对比 轮 85 的 0.7s / 15.8s 与两趟的 19.1s+）；
3. 计划里的字段完整度会不会掉（掉太多就说明"先规划"这个作用被稀释了）。

容器内跑：python /tmp/probe_single_pass.py [重复次数]
只测量，不改产品代码；结论写进 ITERATION_LOG 后再决定要不要动 `ask_stream`。
"""
from __future__ import annotations

import json
import re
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
SEP_PLAN = "#PLAN#"
SEP_ANSWER = "#ANSWER#"

SYSTEM = "你是一位研究生导师的助手：先给规划，再写给学生的回复。"


def one_pass_prompt(user_text: str, intent, papers) -> str:
    return (
        f"学生说：{user_text}\n"
        f"已检索到的论文（只能用这些，不得编造）：\n{mentor.papers_block(papers)}\n\n"
        f"输出格式必须严格是：先一行 {SEP_PLAN}，紧跟一个 JSON 对象"
        f"（字段与字数上限同下），再一行 {SEP_ANSWER}，之后是给学生的中文回复正文。\n"
        + mentor.plan_prompt(user_text=user_text, intent=intent, history=None,
                             memory_ctx="", papers=papers).replace(
                                 "只输出 JSON", f"只输出 {SEP_PLAN} + JSON + {SEP_ANSWER} + 正文")
    )


def med(xs):
    return statistics.median(xs) if xs else float("nan")


async def stream_once(prompt: str) -> tuple[float, float, float, str]:
    """返回 (流首字, **正文首字**, 整段, 全文)。

    两个首字必须分开量：流首字往往是 JSON 草稿的第一个字符，
    而学生真正等的正文要等草稿写完才开始 —— 把它们混成一个数会把"没有收益"读成"30 倍提升"。
    """
    t0 = time.time()
    first = None
    answer_at = None
    parts = []
    seen = ""
    async for d in llm.chat_stream(prompt, system=SYSTEM, temperature=0.5,
                                   max_tokens=3000, timeout=120.0):
        if first is None:
            first = time.time() - t0
        parts.append(d)
        if answer_at is None:
            seen += d
            i = seen.find(SEP_ANSWER)
            if i >= 0:
                rest = seen[i + len(SEP_ANSWER):].strip()
                if rest:      # 标记后还得真有正文才算
                    answer_at = time.time() - t0
    return (first or 0.0, answer_at or 0.0, time.time() - t0, "".join(parts))


def split_out(text: str) -> tuple[str, str]:
    m = re.search(re.escape(SEP_PLAN) + r"(.*)" + re.escape(SEP_ANSWER) + r"(.*)", text or "", re.S)
    if not m:
        return "", ""
    return m.group(1).strip(), m.group(2).strip()


def main() -> int:
    if getattr(llm, "LLM_MOCK", False):
        print("LLM_MOCK=1：量不到真时延，必须云端跑。")
        return 3
    ttfb, ans_ttfb, total, ok_sep, ok_json, field_ratio, ans_len = [], [], [], 0, 0, [], []
    want = set(mentor.PLAN_BUDGET)
    for r in range(REPS):
        for say in CASES:
            turn = dm.prepare_turn(say, None)
            intent = turn["intent"]
            papers = engine.search_for_intent(intent, limit=8) if intent else []
            f, a, tot, raw = llm.run_async(stream_once(one_pass_prompt(say, intent, papers)))
            ttfb.append(f)
            ans_ttfb.append(a)
            total.append(tot)
            pj, ans = split_out(raw)
            sep_hit = bool(pj or ans)
            ok_sep += sep_hit
            plan = None
            if pj:
                try:
                    plan = json.loads(pj)
                    ok_json += 1
                except Exception:  # noqa: BLE001 — 解析失败本身就是这轮要量的量
                    plan = None
            if isinstance(plan, dict):
                keys = {k for k, v in plan.items() if v not in (None, "", [], {})}
                field_ratio.append(len(keys & want) / max(1, len(want)))
            ans_len.append(len(ans))
            print(f"第 {r + 1} 轮｜流首字 {f:4.1f}s｜正文首字 {a:5.1f}s｜整段 {tot:5.1f}s"
                  f"｜分隔符遵守={'是' if sep_hit else '否'}"
                  f"｜JSON可解析={'是' if plan else '否'}｜正文 {len(ans)} 字", flush=True)

    n = len(ttfb)
    print(f"\n=== 汇总 n={n} ===")
    print(f"TTFB 中位 {med(ttfb):.2f}s   整段中位 {med(total):.1f}s")
    print(f"分隔符遵守 {ok_sep}/{n}   JSON 可解析 {ok_json}/{n}")
    print(f"计划字段完整度（命中/需要）中位 {med(field_ratio):.0%}" if field_ratio else "计划字段：无有效样本")
    print(f"正文长度中位 {med([float(x) for x in ans_len]):.0f} 字")
    print("\n对照基线（轮 85/86 实测）：两趟串行 规划 19.1s + 回复首段 0.7s = 内容首字 ~19.8s；"
          "回复整段中位 15.8s。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
