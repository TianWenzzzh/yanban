"""两个人设的两轮对话全文对比：评委只给结论，我要自己看差在哪。

容器内跑：python /tmp/probe_two_turn.py
左边 2.0（带意图/检索/记忆），右边同一个模型裸问两轮；把两边的第二轮回复整段打出来。
"""
import sys

sys.path.insert(0, "/app")

import llm                                                  # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402

CASES = [
    ("我在准备毕业论文，题目是医学图像分割，实验室只有两块 3080，怕算力不够",
     "数据是公开的 BraTS 脑肿瘤 MRI，导师要求今年底前给出实验结果；我不太会调参。"),
    ("我已经读了二十来篇多智能体协作的论文，想把它整理成一篇综述，但不知道该按什么线组织",
     "我读的多是 MARL 协作算法，导师想让我投一个 CCF-B 的会议；我不确定该按算法还是按任务分。"),
]
PLAIN_SYSTEM = "你是一个 AI 助手。用户在向你描述他的科研处境并提出请求，请给出有帮助的回答。"


def plain_two_turn(say: str, follow: str) -> str:
    first = llm.run_async(llm.chat(f"{say}\n\n请给出你的回应。", system=PLAIN_SYSTEM,
                                   temperature=0.7, max_tokens=600, timeout=90.0))
    return llm.run_async(llm.chat(
        f"【学生第一句】{say}\n【你上一轮的回应】{first}\n【学生接着说】{follow}\n\n请给出你现在的回应。",
        system=PLAIN_SYSTEM, temperature=0.7, max_tokens=600, timeout=90.0))


def main() -> int:
    print(f"LLM_MOCK={llm.LLM_MOCK}")
    for say, follow in CASES:
        out = dm.handle_message(say, None)
        pid = out["project_id"]
        ours = dm.handle_message(follow, pid)["reply"]
        theirs = plain_two_turn(say, follow)
        print(f"\n########## 学生：{say}\n########## 第二轮补充：{follow}")
        print(f"\n----- 2.0（{len(ours)} 字）-----\n{ours}")
        print(f"\n----- 裸问（{len(theirs)} 字）-----\n{theirs}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
