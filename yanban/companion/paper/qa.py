"""论文上下文问答（§20）：PDF 打开时基于解析文本 + Memory 上下文回答。"""
from __future__ import annotations

from companion.memory import retriever
from companion.paper.parser import parse_pdf


def answer_with_paper(question: str, pdf_path: str, project_id: str | None = None) -> dict:
    """结合论文分节内容回答问题；LLM_MOCK 下返回结构化 mock。"""
    parsed = parse_pdf(pdf_path)
    sections = parsed.get("sections", {})

    # 简易相关节选择：问题中的关键词命中的节优先
    q_low = question.lower()
    ranked = sorted(
        sections.items(),
        key=lambda kv: sum(1 for w in re_split(q_low) if w in kv[1].lower()),
        reverse=True,
    )
    context = "\n\n".join(f"[{name}]\n{text[:1500]}" for name, text in ranked[:3])
    memory_ctx = retriever.summarize_context(project_id, question, k=3) if project_id else ""

    from llm import LLM_MOCK, chat, run_async

    prompt = (
        f"你是科研助手「研伴」。以下是一篇论文的部分内容（已按相关性选节）：\n\n{context}\n\n"
        f"{'用户相关记忆：\n' + memory_ctx if memory_ctx else ''}\n"
        f"用户问题：{question}\n"
        "请基于论文内容回答；论文中没有的信息要明确说明「论文未提及」。"
    )
    if LLM_MOCK:
        answer = (f"[MOCK] 基于论文相关章节（{', '.join(n for n, _ in ranked[:3]) or '无匹配节'}）"
                  f"对问题「{question[:50]}」的回答。")
    else:
        answer = run_async(chat(prompt, max_tokens=1024, timeout=45.0))
    return {"question": question, "answer": answer, "sections_used": [n for n, _ in ranked[:3]]}


def re_split(text: str) -> list[str]:
    import re
    return [w for w in re.findall(r"[a-zA-Z]{3,}|[\u4e00-\u9fff]{2}", text.lower())]
