"""Interview Agent：判断当前是否真正理解用户，产出反问。

不负责找论文。输入 ResearchIntent，输出 1-2 个高增益问题（或 None=信息已足够）。
"""
from __future__ import annotations

from companion.intent.clarification import next_questions, ready_for_search
from companion.intent.model import ResearchIntent


def should_interview(intent: ResearchIntent) -> bool:
    ok, _conf = ready_for_search(intent)
    return not ok


def interview_questions(intent: ResearchIntent, max_questions: int = 2) -> list[str]:
    return next_questions(intent, max_questions=max_questions)


def compose_interview_reply(intent: ResearchIntent, max_questions: int = 2) -> str | None:
    """把问题包装成自然的对话回复；信息足够时返回 None。"""
    if not should_interview(intent):
        return None
    qs = interview_questions(intent, max_questions=max_questions)
    if not qs:
        return None
    if len(qs) == 1:
        return qs[0]
    head = "先跟你对齐两件事："
    return head + "；".join(q.rstrip("？?") + "？" for q in qs)
