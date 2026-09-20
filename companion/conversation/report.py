"""综述报告：把已检索到的论文集写成结构化 markdown，落进知识库并接上 [[双链]]。

红线不变：只允许引用给过的论文。标题级幻觉由 mentor 的硬闸门剔除，越界角标由本模块剪掉，
剪掉了多少如实返回（removed_titles），不假装没发生。
"""
from __future__ import annotations

import re
from typing import Any

from companion import knowledge
from companion.conversation import mentor

SECTIONS = ["研究背景与问题", "相关工作分类", "方法对比", "研究空白与可切入方向", "下一步建议"]
MAX_PAPERS = 12

SYSTEM = """你是「研伴」的综述写手，为一位研究生写一份短而具体的中文综述。
只依据下面给到的论文标题与摘要写作：禁止编造论文、作者、DOI、年份、数值；
引用某篇时在句末加方括号角标 [n]，n 必须是给到的编号；没有依据的句子一律不写。
输出 markdown，用 ## 分成指定的小节，不要开场白、不要免责声明、不要 emoji。"""


def matrix_block(matrix: dict | None) -> str:
    if not matrix or not matrix.get("rows"):
        return ""
    cols = matrix["columns"]
    lines = [f"跨论文对比表（{'｜'.join(label for _k, label in cols)}）："]
    for row in matrix["rows"]:
        lines.append(f"- {row['title']}：" + "｜".join(row["cells"].get(k, "未知") for k, _ in cols))
    return "\n".join(lines)


def build_prompt(intent: Any, papers: list[dict], matrix: dict | None = None) -> str:
    head = (f"研究主题：{getattr(intent, 'topic', '') or '（未明确）'}\n"
            f"发表目标：{intent.publication_goal.type if getattr(intent, 'publication_goal', None) else '未明确'}"
            f"｜研究阶段：{getattr(intent, 'research_stage', 'unknown')}\n")
    tail = (f"\n\n请写一份中文综述，小节固定为 {'、'.join(SECTIONS)} 这五节。"
            "「方法对比」要落到这些论文之间的具体差异，"
            "「研究空白」必须是从上面这些摘要里读出来的缺口，不要写放之四海皆准的话。")
    block = matrix_block(matrix)
    return head + (block + "\n\n" if block else "") + mentor.papers_block(papers) + tail


def clean_report(text: str, papers: list[dict]) -> str:
    """标题级幻觉与越界角标都交给 mentor 的既有硬闸门（papers 已截到 MAX_PAPERS）。"""
    return mentor.strip_dangling_citations(mentor.clean(mentor.strip_unverified(text, papers)), papers)


def normalize_sections(body: str) -> tuple[str, list[str]]:
    """小节契约由代码兜底：模型把「相关工作分类」写成「工作分类」时改名，整节缺失时补占位并如实上报。

    线上实测过：GLM 会自己简写小节名，只靠提示词点不了名。
    """
    lines = body.splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^##\s+(.+?)\s*$", line)
        if not m:
            continue
        head = m.group(1)
        canon = next((s for s in SECTIONS if s != head and (s in head or head in s)), None)
        if canon:
            lines[i] = f"## {canon}"
    body = "\n".join(lines)
    missing = [s for s in SECTIONS if f"## {s}" not in body]
    if missing:
        body = body.rstrip() + "\n\n" + "\n\n".join(f"## {s}\n（这一节没写出来，需要补）" for s in missing) + "\n"
    return body, missing


def build_report(project_id: str, intent: Any, papers: list[dict],
                 matrix: dict | None = None) -> dict:
    from llm import LLM_MOCK, chat, run_async

    papers = [p for p in papers if p.get("title")][:MAX_PAPERS]
    if not papers:
        return {"ok": False, "note": "还没有论文，先聊到出结果再写综述"}

    topic = (getattr(intent, "topic", "") or papers[0]["title"])[:40]
    title = f"综述：{topic}"
    degraded = bool(LLM_MOCK)
    raw = ""
    missing_sections: list[str] = []
    if degraded:
        body = mentor.DEGRADE_PREFIX + "\n\n" + "\n\n".join(f"## {s}\n（降级骨架，未调用 LLM）" for s in SECTIONS)
    else:
        try:
            raw = run_async(chat(build_prompt(intent, papers, matrix), system=SYSTEM,
                                  max_tokens=2600, temperature=0.4, timeout=180.0))
        except Exception as exc:  # noqa: BLE001 — 生成失败要如实返回，不落半篇进知识库
            return {"ok": False, "note": f"综述生成暂时不可用（{str(exc)[:120]}）"}
        body, missing_sections = normalize_sections(clean_report(raw, papers))

    removed = mentor.unverified_titles(raw, papers) if raw else []
    links = "\n".join(f"- [[论文：{p['title']}]]" for p in papers)
    body = f"{body}\n\n## 引用论文\n{links}\n"
    note_name = knowledge.upsert_note(project_id, title, body, tags=["report"])
    return {"ok": True, "title": title, "body": body, "note_name": note_name,
            "words": len(body), "sections": re.findall(r"^## (.+)$", body, re.M),
            "papers": len(papers), "removed_titles": removed, "sections_missing": missing_sections,
            "degraded": degraded, "used_matrix": bool(matrix and matrix.get("rows"))}
