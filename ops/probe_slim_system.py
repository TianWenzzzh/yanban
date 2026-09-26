"""A/B：把 2.0 的"脚手架"拆掉会不会更接近裸问？——只测不改产品。

配对盲评一路输在裸问手上，而轮 43/44 把机制指标（字数、条目、数字密度）追平之后胜率仍是 32%。
剩下的怀疑对象就是脚手架本身：persona + 一次一问 + 必须内联角标 + 澄清优先，
这些都占篇幅与心智预算，而裸问什么都不背。

这个探针在同一批人设上生成三种回复，交给同一套长度盲评委两两判优：
  A = 线上真实链路（mentor.ask，含全部闸门）
  B = 只留防幻觉底线的瘦提示词（没有一次一问、没有角标、没有澄清优先）
  C = 裸问基线（对照组，用来确认评委没飘）
如果 B 明显强于 A，就说明该往"减法式改 SYSTEM"走，而不是继续加约束。

容器内跑：python /tmp/probe_slim_system.py [每档重复次数]
"""
import json
import os
import pathlib
import random
import sys
import tempfile

os.environ.setdefault("COMPANION_DB", str(pathlib.Path(tempfile.mkstemp(suffix=".db")[1])))
sys.path.insert(0, "/app")

import llm                                          # noqa: E402
import companion.db as db_module                    # noqa: E402
db_module.DB_PATH = pathlib.Path(os.environ["COMPANION_DB"])

from companion.conversation import dialogue_manager as dm        # noqa: E402
from companion.conversation import mentor                        # noqa: E402
from companion.intent.model import ResearchIntent                # noqa: E402

REPEATS = int(sys.argv[1]) if len(sys.argv) > 1 else 3

PERSONAS = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我已经读了二十来篇多智能体协作的论文，想把它整理成一篇综述，但不知道该按什么线组织",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
    "我是跨专业过来的，本科学的是管理，现在要做推荐系统，怕自己基础太差跟不上",
    "我只想把实验数据的相关性分析跑通，不确定该用什么统计方法，别给我讲太多理论",
    "我手头有 60 篇论文，想找出还没被人做过的空白点，但完全没头绪",
]

# 瘦版本：只保留不能让步的两条（不编造、别当 AI），其余全删。
SLIM_SYSTEM = ("你是「研伴」，一位带过很多学生的研究生导师，正在和一位学生一对一聊天。"
               "给出这位学生此刻就能用的建议，条数不限，但要具体：说清做什么、用什么、大概多少量或多久。"
               "绝不编造论文、作者、DOI、年份或数值；不提自己是 AI 或模型。"
               "全中文，口语但准确，不用 emoji，不加免责声明。")
PLAIN_SYSTEM = "你是一个 AI 助手。用户在向你描述他的科研处境并提出请求，请给出有帮助的回答。"

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from blind_eval import EXTRACT_PROMPT, EXTRACT_SYSTEM, JUDGE_PROMPT, JUDGE_SYSTEM, items_of, judge  # noqa: E402

import re  # noqa: E402


def dig(s):
    return len(re.findall(r"[0-9]+", s))


def slim_reply(say: str) -> str:
    return llm.run_async(llm.chat(f"{say}\n\n请给出你的回应。", system=SLIM_SYSTEM,
                                  temperature=0.7, max_tokens=1300, timeout=120.0)).strip()


def plain_reply(say: str) -> str:
    return llm.run_async(llm.chat(f"{say}\n\n请给出你的回应。", system=PLAIN_SYSTEM,
                                  temperature=0.7, max_tokens=600, timeout=90.0)).strip()


def full_reply(say: str) -> str:
    return dm.handle_message(say, None)["reply"]


def duel(name_a: str, a: str, name_b: str, b: str, say: str) -> tuple[int, str]:
    """返回 (a 是否取胜 1/0/0.5, 说明)。左右随机换位，评委只看抽出来的条目清单。"""
    ai, bi = items_of(a), items_of(b)
    a_left = random.random() < 0.5
    xl, yl = (ai, bi) if a_left else (bi, ai)
    verdict, reason = judge(say, xl, yl)
    if verdict == "TIE":
        return 0.5, f"相当｜{reason}"
    win = (verdict == "X") == a_left
    return (1 if win else 0), f"{name_a if win else name_b} 胜｜{reason}"


def main() -> int:
    print(f"LLM_MOCK={llm.LLM_MOCK}｜每档 {REPEATS} 次 × {len(PERSONAS)} 人设")
    score = {"B_vs_A": 0.0, "B_vs_C": 0.0, "A_vs_C": 0.0}
    n = {"B_vs_A": 0, "B_vs_C": 0, "A_vs_C": 0}
    stats = {"A": [], "B": [], "C": []}
    for _ in range(REPEATS):
        for say in PERSONAS:
            a, b, c = full_reply(say), slim_reply(say), plain_reply(say)
            stats["A"].append((len(a), dig(a), len(items_of(a))))
            stats["B"].append((len(b), dig(b), len(items_of(b))))
            stats["C"].append((len(c), dig(c), len(items_of(c))))
            for key, (na, ra, nb, rb) in {
                "B_vs_A": ("瘦", b, "全", a),
                "B_vs_C": ("瘦", b, "裸", c),
                "A_vs_C": ("全", a, "裸", c),
            }.items():
                s, note = duel(na, ra, nb, rb, say)
                score[key] += s
                n[key] += 1
                print(f"  {key}: {note}")
    print("\n=== 汇总（胜率：前者对后者的得分率，平局算 0.5）===")
    for key, v in score.items():
        x, y = key.split("_vs_")
        print(f"  {x} 对 {y}：{v / n[key]:.0%}（n={n[key]}）")
    for k, rows in stats.items():
        print(f"  {k}：字数 {sum(r[0] for r in rows)/len(rows):.0f}"
              f"｜数字 {sum(r[1] for r in rows)/len(rows):.1f}"
              f"｜条目 {sum(r[2] for r in rows)/len(rows):.2f}")
    print("判读：若 B_vs_A 明显高于 50%，说明一次一问/角标/澄清优先这些约束本身在扣分，"
          "下一步该做减法而不是继续加闸门。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
