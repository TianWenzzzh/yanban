"""闸门产出率体检：重采样之后还剩多少条"只回声+提问"的回复。

配对盲评里 2.0 输得最难看的persona（医学图像分割）拿到的是一条 46 字的回声加一个问句——
说明实质内容闸门重采样一次之后，模型又交了一条同样空的，而闸门照放。
这个探针量的就是"放过去多少"：闸门前的违规率 vs 闸门后的违规率。

容器内跑：python /tmp/probe_gate_yield.py [每档轮数]
"""
import sys

sys.path.insert(0, "/app")

import llm                                        # noqa: E402
from companion.conversation import mentor         # noqa: E402
from companion.intent.model import ResearchIntent  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 4

CASES = [
    ("我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
     ["用户背景细节", "期望投稿时间"]),
    ("我已经读了二十来篇多智能体协作的论文，想整理成综述，但不知道按什么线组织",
     ["目标期刊或会议"]),
    ("我只想把实验数据的相关性分析跑通，不确定用什么统计方法，别给我讲太多理论",
     ["样本量"]),
]

stats = {"pre": 0, "post": 0, "n": 0, "too_short": 0}
_repair = mentor.repair


def spy_repair(text, **kw):
    out = _repair(text, **kw)
    stats["n"] += 1
    stats["pre"] += bool(mentor.no_substance(text) or mentor.thin_quant(text))
    stats["post"] += bool(mentor.no_substance(out) or mentor.thin_quant(out))
    stats["too_short"] += len(out) < 150
    return out


def main() -> int:
    print(f"LLM_MOCK={llm.LLM_MOCK}")
    mentor.repair = spy_repair
    for _ in range(N):
        for say, gaps in CASES:
            intent = ResearchIntent(project_id="probe-gy", topic=say[:18], user_goal="发论文")
            reply, degraded = mentor.ask(user_text=say, intent=intent, history=[], gaps=gaps)
            v = {k: x for k, x in mentor.violations(reply, papers=[], history=[]).items() if x}
            tag = "违规" if v else "合格"
            print(f"  {tag}｜{len(reply)} 字｜降级={degraded}｜违反={list(v) or '无'}")
            if v:                       # 违规的原文整条打出来，人眼复核是不是误判
                print("      " + reply.replace("\n", " ⏎ ")[:520])
    n = stats["n"]
    print(f"\n闸门 n={n}｜违规率：闸门前 {stats['pre'] / n:.0%} → 闸门后 {stats['post'] / n:.0%}"
          f"｜<150 字占比 {stats['too_short'] / n:.0%}")
    print("判读：闸门后仍 >0 就说明「重采样一次」不够，要么加第二次重采样，要么把澄清轮"
          "改成必须先给东西再提问的结构。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
