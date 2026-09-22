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
SECTION_WORDS = (120, 320)     # 单节重写的目标字数
LOCKED_SECTIONS = {"引用论文"}  # 这节是按论文清单自动生成的，让 LLM 重写只会编出假链接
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
            "「研究空白」必须是从上面这些摘要里读出来的缺口，不要写放之四海皆准的话。\n"
            "每节至少挂一条 [编号] 角标（编号就是上面论文列表里的序号，只能用这些）；"
            "挂不上角标的话就别写那句——宁可少一句，也不要留一句看起来对但没有出处的话。")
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


def split_sections(body: str) -> list[list[str]]:
    """[[标题, 正文], …]；标题不含 "## "。开头没有标题的部分记在标题 "" 下。"""
    chunks = re.split(r"^##\s+", body or "", flags=re.M)
    out: list[list[str]] = [["", chunks[0]]]
    for chunk in chunks[1:]:
        head, _, rest = chunk.partition("\n")
        out.append([head.strip(), rest])
    return out


def join_sections(sections: list[list[str]]) -> str:
    return "".join((f"## {head}\n" if head else "") + text for head, text in sections)


def _section_prompt(intent: Any, papers: list[dict], section: str, current: str,
                    instruction: str) -> str:
    ask = f"\n学生的额外要求：{instruction}\n" if instruction.strip() else ""
    return (f"下面这份综述只重写「{section}」这一节，其余章节一个字都不动。\n"
            f"研究主题：{getattr(intent, 'topic', '') or '（未明确）'}{ask}\n"
            f"这一节现在的样子：\n{current.strip()[:1200] or '（空的）'}\n\n"
            f"可引用的论文（编号就是角标）：\n{mentor.papers_block(papers)}\n\n"
            f"重写要求：中文，{SECTION_WORDS[0]}—{SECTION_WORDS[1]} 字，"
            f"只依据上面这些摘要，引用时在句末加 [n]，不得提到列表之外的论文，不要写 ## 标题、不要解释，"
            f"只输出这一节的正文。")


def _cite_missing_sections(intent: Any, papers: list[dict], body: str) -> tuple[str, list[str]]:
    """一条引用都没挂的节，单独重写那一节补上（最多 2 节），返回 (正文, 补上的节名)。

    为什么不是再改一句提示词：提示词已经写明「每节至少挂一条 [编号]」并发了版，
    带角标的节只从 2/12（`g65`）抬到 3/12（`g66`）——12 节里仍有 9 节一条引用都没挂。
    提示词只能提高遵守率，剩下的要靠闸门：改完必须自己通过 `grounding_report` 的判定才算数，
    模型说补了不算。
    """
    from llm import LLM_MOCK, chat, run_async

    from companion.literature import evidence
    # 池子里没有原文时对「这一节一条引用都没挂」动手，只会逼模型补出对不上原文的角标。
    # 实测线上论文库摘要长度中位为 0（`g66b`/`g66c`），所以闸门先要求至少 2 篇带摘要才开工。
    if LLM_MOCK or len([p for p in papers if len((p.get("abstract") or "").strip()) >= 80]) < 2:
        return body, []
    sections = split_sections(body)
    todo = [i for i, (h, t) in enumerate(sections)
            if h and h not in LOCKED_SECTIONS and t.strip()
            and evidence.grounding_report(t, papers)["cited_sentences"] == 0][:2]
    fixed: list[str] = []
    for i in todo:
        head = sections[i][0]
        try:
            raw = run_async(chat(_section_prompt(
                intent, papers, head, sections[i][1],
                "这一节现在一条依据都没挂：请保留能挂上 [n] 的句子，挂不上的删掉"),
                system=SYSTEM, max_tokens=900, temperature=0.5, timeout=120.0))
        except Exception:  # noqa: BLE001 — 补引用失败就保留原节，不能把整篇写坏
            continue
        new_text = chr(10) + clean_report(raw, papers) + chr(10)
        if evidence.grounding_report(new_text, papers)["cited_sentences"] >= 1:
            sections[i][1] = new_text
            fixed.append(head)
    return join_sections(sections), fixed


def rewrite_section(project_id: str, intent: Any, papers: list[dict], title: str,
                    section: str, instruction: str = "") -> dict:
    """只重写综述里的某一节，其余节逐字保留——改完仍过同一套落地闸门。"""
    from llm import LLM_MOCK, chat, run_async

    section = (section or "").strip()
    if section in LOCKED_SECTIONS:
        return {"ok": False, "note": f"「{section}」是按论文清单自动生成的，改它得回论文卡那边操作"}

    raw_note = knowledge.get_note(project_id, title)
    if raw_note is None:
        return {"ok": False, "note": f"没有找到笔记《{title}》，请先生成综述"}
    papers = [p for p in papers if p.get("title")][:MAX_PAPERS]
    if not papers:
        return {"ok": False, "note": "本项目还没有论文，无法重写"}

    body, _tags = knowledge.strip_front(raw_note)
    sections = split_sections(body)
    idx = next((i for i, (h, _t) in enumerate(sections) if h == section), None)
    if idx is None:
        return {"ok": False, "note": f"综述里没有「{section}」这一节"}

    degraded = bool(LLM_MOCK)
    raw = ""
    if degraded:
        new_text = f"\n{mentor.DEGRADE_PREFIX}（降级：未调用 LLM，这一节保持原样）\n"
    else:
        try:
            raw = run_async(chat(_section_prompt(intent, papers, section, sections[idx][1], instruction),
                                  system=SYSTEM, max_tokens=900, temperature=0.5, timeout=120.0))
        except Exception as exc:  # noqa: BLE001 — 重写失败就保留原节，不能把整篇写坏
            return {"ok": False, "note": f"这一节重写暂时不可用（{str(exc)[:120]}）"}
        new_text = "\n" + clean_report(raw, papers) + "\n"

    removed = mentor.unverified_titles(raw, papers) if raw else []
    sections[idx][1] = new_text
    merged = join_sections(sections)
    knowledge.upsert_note(project_id, title, merged, tags=["report"])
    return {"ok": True, "title": title, "section": section, "text": new_text.strip(),
            "body": merged, "words": len(merged), "removed_titles": removed,
            "degraded": degraded, "untouched": [h for i, (h, _t) in enumerate(sections)
                                                if h and i != idx]}


def _finalize(project_id: str, intent: Any, title: str, papers: list[dict], raw: str,
              degraded: bool, used_matrix: bool) -> dict:
    """过闸门 → 补小节 → 拼双链 → 落知识库。生成路径只有一条，流式与非流式共用。"""
    missing: list[str] = []
    cited_fixed: list[str] = []
    if degraded:
        body = mentor.DEGRADE_PREFIX + "\n\n" + "\n\n".join(
            f"## {s}\n（降级骨架，未调用 LLM）" for s in SECTIONS)
    else:
        body, missing = normalize_sections(clean_report(raw, papers))
        body, cited_fixed = _cite_missing_sections(intent, papers, body)
    removed = mentor.unverified_titles(raw, papers) if (raw and not degraded) else []
    links = "\n".join(f"- [[论文：{p['title']}]]" for p in papers)
    body = f"{body}\n\n## 引用论文\n{links}\n"
    note_name = knowledge.upsert_note(project_id, title, body, tags=["report"])
    return {"ok": True, "title": title, "body": body, "note_name": note_name,
            "words": len(body), "sections": re.findall(r"^## (.+)$", body, re.M),
            "papers": len(papers), "removed_titles": removed, "sections_missing": missing,
            "degraded": degraded, "used_matrix": used_matrix,
            "sections_cited": cited_fixed}


async def stream_report(project_id: str, intent: Any, papers: list[dict],
                        matrix: dict | None = None):
    """逐段吐字写综述：产出 (event, payload)，event ∈ delta / done / error。

    整篇一次性生成时，前端会在几十秒里毫无反馈——线上真的出现过"看起来卡死"的超时。
    """
    from llm import LLM_MOCK, chat_stream

    papers = [p for p in papers if p.get("title")][:MAX_PAPERS]
    if not papers:
        yield ("error", {"ok": False, "note": "还没有论文，先聊到出结果再写综述"})
        return
    title = f"综述：{(getattr(intent, 'topic', '') or papers[0]['title'])[:40]}"
    raw = ""
    try:
        async for piece in chat_stream(build_prompt(intent, papers, matrix), system=SYSTEM,
                                       max_tokens=2600, temperature=0.4, timeout=180.0):
            raw += piece
            yield ("delta", {"text": piece})
    except Exception as exc:  # noqa: BLE001 — 生成失败要如实报，不落半篇进知识库
        yield ("error", {"ok": False, "note": f"综述生成暂时不可用（{str(exc)[:120]}）"})
        return
    yield ("done", _finalize(project_id, intent, title, papers, raw, bool(LLM_MOCK),
                             bool(matrix and matrix.get("rows"))))


def build_report(project_id: str, intent: Any, papers: list[dict],
                 matrix: dict | None = None) -> dict:
    """非流式入口：内部走同一条生成路径，只是把增量攒起来。"""
    from llm import run_async

    async def _collect() -> dict:
        last: dict = {"ok": False, "note": "没有产出"}
        async for event, payload in stream_report(project_id, intent, papers, matrix):
            if event in ("done", "error"):
                last = payload
        return last

    return run_async(_collect())
