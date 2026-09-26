"""配对盲评：研伴 2.0 的回复 vs 同一个模型的"裸问"回复，让第三方模型逐对判优。

在云端容器里跑（本机没有 GLM 密钥），并且把 SQLite 指到临时文件——不污染演示实例的数据。
用法（容器内）：python /tmp/blind_eval.py [每档人设重复次数]
"""
from __future__ import annotations

import os
import pathlib
import random
import re
import statistics
import sys
import tempfile

os.environ.pop("LLM_MOCK", None)
sys.path.insert(0, "/app")

import companion.db as db_module                      # noqa: E402
db_module.DB_PATH = pathlib.Path(tempfile.mkstemp(prefix="blindeval", suffix=".db")[1])

import llm                                            # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.conversation import mentor             # noqa: E402

REPEATS = int(sys.argv[1]) if len(sys.argv) > 1 else 1
TURNS = int(sys.argv[2]) if len(sys.argv) > 2 else 1      # 1＝只比第一句（历史口径），2＝比到第二轮
# 第二轮学生补的话：两个模型都拿到同样的两句，差别只在 2.0 有意图/检索/记忆可用
FOLLOW_UPS = {
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI":
        "目标是先发一篇 SCI 就行，时间其实有一年；我只有一台轻薄本，没有 GPU；数据我可以自己爬。",
    "我已经读了二十来篇多智能体协作的论文，想把它整理成一篇综述，但不知道该按什么线组织":
        "我读的多是 MARL 协作算法，导师想让我投一个 CCF-B 的会议；我不确定该按算法还是按任务分。",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够":
        "数据是公开的 BraTS 脑肿瘤 MRI，导师要求今年底前给出实验结果；我不太会调参。",
    "我是跨专业过来的，本科学的是管理，现在要做推荐系统，怕自己基础太差跟不上":
        "我的方向是冷启动推荐，还有一年半毕业，Python 会写一点，组里没有做推荐的师兄。",
    "我只想把实验数据的相关性分析跑通，不确定该用什么统计方法，别给我讲太多理论":
        "变量大概 12 个，样本 87 份，多数不是正态分布；我只想知道该报哪个系数、用什么软件。",
    "我手头有 60 篇论文，想找出还没被人做过的空白点，但完全没头绪":
        "主题是 GNN 做异常检测，60 篇都在 Zotero 里；我需要一个能写进开题报告的缺口。",
}
PERSONAS = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我已经读了二十来篇多智能体协作的论文，想把它整理成一篇综述，但不知道该按什么线组织",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
    "我是跨专业过来的，本科学的是管理，现在要做推荐系统，怕自己基础太差跟不上",
    "我只想把实验数据的相关性分析跑通，不确定该用什么统计方法，别给我讲太多理论",
    "我手头有 60 篇论文，想找出还没被人做过的空白点，但完全没头绪",
]
PLAIN_SYSTEM = "你是一个 AI 助手。用户在向你描述他的科研处境并提出请求，请给出有帮助的回答。"
# 强基线（等长臂）：把我们对格式的要求原样给它，但不给检索/意图结构化/记忆/论文库。
# 为什么必须有这一臂：原裸问臂连"写多长、给几条、别只提问"都没被告知，
# 于是它自由发挥出 820 字，而我们被提示词钉在 450—700 字——那样量出来的 30%
# 混进了"没人告诉对手要写长"的成分，不是认知层的净贡献。
LC_SYSTEM = ("你是一个 AI 助手。用户在向你描述他的科研处境并提出请求，请给出有帮助的回答。\n"
             "格式要求（与另一臂完全相同）：全中文，口语但准确；450—700 字；"
             "先接住学生这轮话里的具体信息；给 3—5 条此刻就能做、彼此独立的具体建议，"
             "每条说清做什么 + 用什么（工具/数据集/指标）+ 大概多少量或多久；"
             "整条回复最多问一个问题；不空话、不自我介绍、不用 markdown 标题。")

JUDGE_SYSTEM = ("你在评审两份针对同一位学生的回复。只依据给到你的『可执行条目清单』判断，"
                "看不到也不需要看原文，不要因措辞华丽或条目堆得多而加分。")
JUDGE_PROMPT = """一位研究生说：{say}

回复 X 的可执行条目（最多 4 条）：
{xi}

回复 Y 的可执行条目（最多 4 条）：
{yi}

请判断哪一份更像一位**带过很多学生的导师**当下会给出的东西，标准按重要性排序：
1) 条目是否切中这个学生此刻的处境（而不是放之四海皆准的通用清单）；
2) 是否具体可执行（点名方法/数据/指标/下一步，而非"做好文献调研"这类空话）；
3) 是否有编造痕迹（虚构论文、数值、或假装学生说过没有的话）——有则直接判负。
两边都是空话时判 tie。只输出 JSON：{{"verdict": "X" | "Y" | "tie", "reason": "不超过 40 字"}}"""

EXTRACT_SYSTEM = "你只做信息抽取，绝不补写原文里没有的内容。"
EXTRACT_PROMPT = """下面是一位研究生收到的一份回复。请抽_out_其中**当下可执行的具体条目**：
- 每条不超过 25 字，照原意压缩，不要添加原文没有的内容；
- "做好文献调研""打好基础"这类没有指向的空话不算；点名方法/数据/指标/具体动作才算；
- 最多 4 条，没有就返回空数组。
只输出 JSON：{{"items": ["…", "…"]}}

【回复】{reply}"""


def yanban_reply(say: str, follow_up: str = "") -> str:
    out = dm.handle_message(say, None)
    if follow_up:
        out = dm.handle_message(follow_up, out["project_id"])   # 第二轮才真正用上意图/检索/记忆
    return out["reply"]


def plain_reply(say: str, follow_up: str = "", system: str = PLAIN_SYSTEM) -> str:
    """裸问基线：同一个模型，同样的两轮话，但没有意图结构化、没有检索、没有论文库。

    llm.chat 是单轮的，所以第二轮把上一轮的回应拼回提示词——这是"同一个模型被好好问了一句"
    的公平读法，不给它任何 2.0 独有的资产。传 system=LC_SYSTEM 即得"等长强基线"臂。
    """
    if not follow_up:
        return llm.run_async(llm.chat(f"{say}\n\n请给出你的回应。", system=system,
                                      temperature=0.7, max_tokens=600, timeout=90.0))
    first = llm.run_async(llm.chat(f"{say}\n\n请给出你的回应。", system=system,
                                   temperature=0.7, max_tokens=600, timeout=90.0))
    return llm.run_async(llm.chat(
        f"【学生第一句】{say}\n【你上一轮的回应】{first}\n【学生接着说】{follow_up}\n\n请给出你现在的回应。",
        system=system, temperature=0.7, max_tokens=600, timeout=90.0))


def items_of(reply: str) -> list[str]:
    """长度盲的关键一步：先把回复压成"可执行条目清单"，评委只看清单。

    max_tokens 原来给 220：提示词写着"最多 4 条"，但模型会吐 7 条长的，
    JSON 在字符串中间被截断 → 解析失败 → 整轮评测当场死（轮 33 实测死在第 9 对）。
    回复变长后这个上限更容易撞，所以放到 600，并在调用方把失败隔离出来如实计数。
    """
    data = llm.run_async(llm.chat_json(EXTRACT_PROMPT.format(reply=reply[:1600]),
                                       system=EXTRACT_SYSTEM, temperature=0.0,
                                       max_tokens=600, timeout=60.0))
    raw = data.get("items") if isinstance(data, dict) else data
    return [str(x).strip()[:40] for x in (raw or []) if str(x).strip()][:4]


def concreteness(reply: str) -> str:
    """评委之外的独立口径：可核对的数字处数 + 具名术语（拉丁词）个数。

    judge 会偏爱"看着具体"的措辞，这两个数不需要评委也不吃口味，用来看趋势。
    """
    digits = len(re.findall(r"\d+", reply))
    terms = len({t.lower() for t in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", reply)})
    return f"数字 {digits} 处｜术语 {terms} 个"


def judge(say: str, x_items: list[str], y_items: list[str]) -> tuple[str, str]:
    def fmt(xs: list[str]) -> str:
        return "\n".join(f"- {x}" for x in xs) or "（没有可执行条目）"
    data = llm.run_async(llm.chat_json(JUDGE_PROMPT.format(say=say, xi=fmt(x_items), yi=fmt(y_items)),
                                       system=JUDGE_SYSTEM, temperature=0.0,
                                       max_tokens=200, timeout=60.0))
    v = str(data.get("verdict", "")).strip().upper()
    return (v if v in ("X", "Y", "TIE") else "TIE"), str(data.get("reason", ""))[:60]


def wilson(wins: int, total: int) -> str:
    if not total:
        return "—"
    import math
    p, z = wins / total, 1.96
    d = 1 + z * z / total
    c = (p + z * z / (2 * total)) / d
    h = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / d
    return f"[{max(0, c - h):.0%}, {min(1, c + h):.0%}]"


def main() -> int:
    import json
    pairs = []
    print(f"口径：{'两轮对话，比第二轮回复' if TURNS >= 2 else '单轮，比第一句回复'}"          f"｜人设 {len(PERSONAS)} × 重复 {REPEATS} = {len(PERSONAS) * REPEATS} 对")
    wins = losses = ties = aborted = 0
    for rep in range(REPEATS):
        for say in PERSONAS:
            follow = FOLLOW_UPS.get(say, "") if TURNS >= 2 else ""
            ctx = f"{say}\n学生接着说：{follow}" if follow else say
            try:
                a = yanban_reply(say, follow)
                b = plain_reply(say, follow)
                c = plain_reply(say, follow, system=LC_SYSTEM)      # 等长强基线臂
                a_items, b_items, c_items = items_of(a), items_of(b), items_of(c)
                a_is_x = random.random() < 0.5
                x_items, y_items = (a_items, b_items) if a_is_x else (b_items, a_items)
                verdict, reason = judge(ctx, x_items, y_items)
                c_is_x = random.random() < 0.5
                xc, yc = (a_items, c_items) if c_is_x else (c_items, a_items)
                lc_verdict, lc_reason = judge(ctx, xc, yc)
            except Exception as exc:  # noqa: BLE001 — 测量出错的那一对如实计入 aborted，不让半截运行冒充完整结果
                aborted += 1
                print(f"该对作废｜{type(exc).__name__}: {str(exc)[:140]}")
                continue
            if verdict == "TIE":
                ties += 1
                outcome = "相当"
            elif (verdict == "X") == a_is_x:
                wins += 1
                outcome = "2.0 胜"
            else:
                losses += 1
                outcome = "裸问胜"
            lc_outcome = ("相当" if lc_verdict == "TIE" else
                          "强基线胜" if (lc_verdict == "X") == c_is_x else "2.0 胜")
            print(f"{outcome}｜可执行条目 2.0={len(a_items)} 裸问={len(b_items)}"
                  f"｜原文 {len(a)}/{len(b)} 字｜{concreteness(a)}｜{concreteness(b)}｜{reason}"
                  f" ┃ 对强基线：{lc_outcome}（{len(c)} 字）{lc_reason}")
            pairs.append({"say": ctx, "yanban": a, "plain": b, "strong": c,
                          "yanban_items": a_items, "plain_items": b_items,
                          "strong_items": c_items, "strong_outcome": lc_outcome,
                          "strong_reason": lc_reason, "strong_a_is_x": c_is_x,
                          "outcome": outcome, "judge_reason": reason,
                          "a_is_x": a_is_x, "verdict": verdict})

    total = wins + losses + ties
    a_dig = sum(len(re.findall(r"\d+", x["yanban"])) for x in pairs)
    b_dig = sum(len(re.findall(r"\d+", x["plain"])) for x in pairs)
    a_terms = sum(len({t.lower() for t in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", x["yanban"])}) for x in pairs)
    b_terms = sum(len({t.lower() for t in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", x["plain"])}) for x in pairs)
    if total:
        print(f"具体度旁证（不经评委）：每条回复平均 数字 2.0={a_dig / total:.1f} 裸问={b_dig / total:.1f}｜"
              f"具名术语 2.0={a_terms / total:.1f} 裸问={b_terms / total:.1f}")
    print(f"\n配对盲评 n={total}：2.0 胜 {wins}、裸问胜 {losses}、相当 {ties}"
          + (f"；另有 {aborted} 对因测量出错作废（未计入 n）" if aborted else ""))
    print(f"胜率（不含平局）= {wins / max(1, wins + losses):.0%}，Wilson 95% CI {wilson(wins, wins + losses)}")
    print(f"含平局口径 2.0 不劣于率 = {(wins + ties) / total:.0%}")
    sw = sum(1 for x in pairs if x["strong_outcome"] == "2.0 胜")
    sl = sum(1 for x in pairs if x["strong_outcome"] == "强基线胜")
    st = total - sw - sl
    if sw + sl:
        print(f"对『等长强基线』（同模型 + 同样的 450—700 字/3—5 条格式要求，无检索无记忆无编排）"
              f"：n={total} 胜 {sw}、负 {sl}、相当 {st}｜胜率 {sw / (sw + sl):.0%} "
              f"Wilson 95% CI {wilson(sw, sw + sl)}")
        print(f"  这条才是认知层的净贡献；对无约束裸问的 {wins / max(1, wins + losses):.0%} 只是下限参照。")
    print(f"  长度中位：2.0={statistics.median([len(x['yanban']) for x in pairs]):.0f}"
          f" 裸问={statistics.median([len(x['plain']) for x in pairs]):.0f}"
          f" 强基线={statistics.median([len(x['strong']) for x in pairs]):.0f}")

    print("=== PAIRS_JSON ===")
    print(json.dumps(pairs, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
