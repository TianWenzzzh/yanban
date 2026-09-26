"""在云端真链路上量六维评分卡（带真 papers，所以 evidence 那一维才有意义）。

跑法（轮 52 系列部署之后）：
    uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py \\
        输出/scripts/probe_rubric_live.py 6
本地自检（LLM_MOCK，只为确认不崩）：python 输出/scripts/probe_rubric_live.py 1

与历史重放（probe_rubric_history.py）的差别：这里拿得到当轮真实检索出的论文记录，
evidence 维度不再因"记录里没摘要"而恒为 0。两边的其他五维应当可比。
"""
from __future__ import annotations

import collections
import sys

sys.path.insert(0, "/app")
sys.path.insert(0, "/tmp")
sys.path.insert(0, ".")

import llm  # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.conversation import mentor             # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 2

SAYS = [
    "我第一次做科研，想做多模态钓鱼网站检测，深度学习只学过一点，老师要求三个月内出一篇 SCI",
    "我只想把实验数据的相关性分析跑通，不确定该用什么统计方法，别给我讲太多理论",
    "我手头有 60 篇论文，想找出还没被人做过的空白点，但完全没头绪",
    "我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
    "我已经读了二十来篇多智能体协作的论文，想把它整理成一篇综述，但不知道该按什么线组织",
    "我是跨专业过来的，本科学的是管理，现在要做推荐系统，怕自己基础太差跟不上",
][:N]
FOLLOW = "补充：时间其实有一年；机器只有轻薄本；数据我可以自己爬；请直接给能做的步骤。"


def main() -> int:
    tot = collections.Counter()
    lens = []
    n_papers = []
    cited = grounded = 0            # 机械核验的接地率：不依赖任何模型评委
    print(f"LLM_MOCK={getattr(llm, 'LLM_MOCK', None)}  样本 {len(SAYS)} 条（两轮对话，量第二轮回复）")
    for say in SAYS:
        turn = dm.handle_message(say, None)
        turn = dm.handle_message(FOLLOW, turn["project_id"])
        text = turn["reply"]
        papers = turn.get("papers") or []
        rb = mentor.reply_rubric(text, user_text=say + FOLLOW, papers=papers)
        for k, ok in rb.items():
            tot[k] += ok
        from companion.literature import evidence
        g = evidence.grounding_report(text, papers)
        cited += g["cited_sentences"]
        grounded += g["grounded"]
        lens.append(len(text))
        n_papers.append(len(papers))
        print("  " + " ".join(f"{k}={'Y' if v else 'n'}" for k, v in rb.items())
              + f"｜{len(text)} 字｜候选 {len(papers)} 篇")
    n = len(SAYS)
    print("检出率：" + "｜".join(f"{k} {100 * tot[k] / n:.0f}%" for k in mentor.RUBRIC_KEYS))
    print(f"回复长度中位 {sorted(lens)[n // 2]} 字｜平均候选论文 {sum(n_papers) / n:.1f} 篇")
    print(f"引用接地率（机械核验，不经评委）：{grounded}/{cited} = "
          f"{100 * grounded / max(1, cited):.0f}% 的句子能在被引论文原文里找到依据")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
