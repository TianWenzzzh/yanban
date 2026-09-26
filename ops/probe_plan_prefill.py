"""规划调用那 19 秒花在哪：prefill/排队 还是 解码。

为什么要单独问这个：轮 86 把提示词里的字数配额从 1790 砍到 995，规划耗时 20.8s→19.1s 几乎不动。
有两种解释，处置完全相反：
  甲 解码占大头，但模型根本不贴配额写（实际产出没变小）→ 该砍的是**字段与条目数**（会伤内容，需质量 A/B）；
  乙 prefill/排队占大头 → 砍输出根本不省时间，连砍条目数也没用，只能把规划**挪出首字阻塞路径**，
     或者缩**输入**（少喂几篇论文进规划提示词）。
所以这里用同一个提示词测三件事：max_tokens=1 的地板、完整规划、以及**实际产出的字节数**
（最后这个是关键：配额减半但产出字节没减半，就证明是甲）。

容器内跑：python /tmp/probe_plan_prefill.py [重复次数]
"""
from __future__ import annotations

import json
import statistics
import sys
import time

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
]


def med(xs):
    return statistics.median(xs) if xs else float("nan")


def main() -> int:
    if getattr(llm, "LLM_MOCK", False):
        print("LLM_MOCK=1：通道是假的，量不到真时延。")
        return 3
    floor, full, out_len, p_tokens = [], [], [], []
    for r in range(REPS):
        for say in SAYS:
            turn = dm.prepare_turn(say, None)
            intent = turn["intent"]
            papers = engine.search_for_intent(intent, limit=8) if intent else []
            prompt = mentor.plan_prompt(user_text=say, intent=intent, history=None,
                                        memory_ctx="", papers=papers)
            n_in = len(prompt)

            t0 = time.time()
            try:
                llm.run_async(llm.chat_json(prompt, system=mentor.PLAN_SYSTEM, temperature=0.2,
                                            max_tokens=1, retries=0, timeout=60.0))
            except Exception:  # noqa: BLE001 — 只要耗时，异常也算量到了
                pass
            floor.append(time.time() - t0)

            t0 = time.time()
            plan = mentor.make_plan(user_text=say, intent=intent, history=None,
                                    memory_ctx="", papers=papers)
            full.append(time.time() - t0)
            blob = json.dumps(plan, ensure_ascii=False) if plan else ""
            out_len.append(float(len(blob)))
            print(f"第 {r + 1} 轮｜输入 {n_in} 字｜地板(max_tokens=1) {floor[-1]:5.1f}s"
                  f"｜完整规划 {full[-1]:5.1f}s｜计划实际产出 {len(blob)} 字"
                  f"（配额上限 {mentor.plan_quota_chars()}）", flush=True)

    print(f"\n=== 中位数（n={len(full)}）===")
    print(f"地板（max_tokens=1） {med(floor):5.1f}s   ← 不含解码的时间下限")
    print(f"完整规划            {med(full):5.1f}s")
    print(f"计划实际产出        {med(out_len):.0f} 字（提示词配额 {mentor.plan_quota_chars()} 字）")
    decode = med(full) - med(floor)
    print(f"解码净耗时          {decode:5.1f}s   占总规划 {decode / max(0.01, med(full)):.0%}")
    if decode < 0.35 * med(full):
        print("判读：乙——时间几乎与产出无关（prefill/排队为主）。砍输出没用，"
              "要么把规划挪出首字阻塞路径，要么缩输入（少喂论文）。")
    else:
        print("判读：甲——解码占大头。既然配额减半而实际产出字节也几乎没变，"
              "说明模型不贴配额；要省时间只能真删字段/条目数（需质量 A/B 把关）。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
