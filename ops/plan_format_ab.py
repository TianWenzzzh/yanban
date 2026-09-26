"""对照实验：同一批规划内容，JSON 写法 vs 紧凑行写法，各花多少解码时间。

为什么要先量再改：轮 88 算出计划 510 字里约 120 字是 JSON 脚手架，推断「换行协议能省约 25% 规划耗时」。
但这是**推断**，而改 `plan_prompt` + `normalize_plan` + 两道 plan 闸门是一笔不小的重构。
所以这里不碰产品代码：同一个规划提示词分别按两种格式各要一次输出，比时间也比字节。
预登记的判定规则（跟轮 86 同一套）：**行协议中位耗时下降 ≥20% 才值得改，否则直接去做杠杆②**。

容器内跑：python /tmp/plan_format_ab.py [重复次数]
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

SAYS = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
    "我已经读了二十来篇多智能体协作的论文，想整理成综述，但不知道按什么线组织",
]

LINE_SYSTEM = "你在为一段导师回复做规划，不写给学生看的话。按行输出，不用 JSON、不加解释。"
LINE_SPEC = """请只用下面的行格式输出同一份规划（每行一条，竖线分隔，字段顺序固定）：
情境|一句话
动作|做什么|用什么|用量|怎么验收
里程碑|节点|交付
风险|最容易踩的坑|怎么避
交付|可交付物
追问|最该问的那一个问题
候选|选什么|适合谁|不适合谁
组织线|轴名|桶=归入判据;桶=归入判据|与其他线的关系|何时不适用
证据|论文编号，逗号分隔"""


def med(xs):
    return statistics.median(xs) if xs else float("nan")


def main() -> int:
    if getattr(llm, "LLM_MOCK", False):
        print("LLM_MOCK=1：量不到真时延，必须带真密钥在云端跑。")
        return 3
    t_json, t_line, c_json, c_line = [], [], [], []
    for r in range(REPS):
        for say in SAYS:
            turn = dm.prepare_turn(say, None)
            intent = turn["intent"]
            papers = engine.search_for_intent(intent, limit=8) if intent else []
            prompt = mentor.plan_prompt(user_text=say, intent=intent, history=None,
                                        memory_ctx="", papers=papers)

            t0 = time.time()
            plan = mentor.make_plan(user_text=say, intent=intent, history=None,
                                    memory_ctx="", papers=papers)
            t_json.append(time.time() - t0)
            import json
            blob = json.dumps(plan, ensure_ascii=False) if plan else ""
            c_json.append(float(len(blob)))

            # 行协议版：沿用同一份输入（含论文块），只换输出格式的要求
            head = prompt.split("只输出 JSON")[0]
            t0 = time.time()
            try:
                raw = llm.run_async(llm.chat(head + "\n\n" + LINE_SPEC, system=LINE_SYSTEM,
                                             temperature=0.2, max_tokens=1200, retries=1,
                                             timeout=60.0))
                raw = str(raw or "")
            except Exception as exc:  # noqa: BLE001
                print(f"  行协议调用失败 {type(exc).__name__}: {str(exc)[:90]}")
                raw = ""
            t_line.append(time.time() - t0)
            c_line.append(float(len(raw)))
            print(f"第 {r + 1} 轮｜JSON {t_json[-1]:5.1f}s / {len(blob):3d} 字"
                  f"｜行式 {t_line[-1]:5.1f}s / {len(raw):3d} 字"
                  f"｜行式非空行 {sum(1 for l in raw.splitlines() if '|' in l)}", flush=True)

    print(f"\n=== 中位数（n={len(t_json)}）===")
    print(f"JSON 版  {med(t_json):5.1f}s   {med(c_json):.0f} 字")
    print(f"行式版    {med(t_line):5.1f}s   {med(c_line):.0f} 字")
    save = (med(t_json) - med(t_line)) / max(0.01, med(t_json))
    print(f"耗时变化  {save:+.0%}（预登记规则：≥20% 才做序列化改造，否则直接去做杠杆②）")
    print("注意：两版提示词不完全同构（行式版复用了 JSON 版的输入段 + 换掉输出规格），"
          "所以这是**量级判断**，不是严格控制实验；真要落地还得比质量口径。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
