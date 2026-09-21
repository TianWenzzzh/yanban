"""引用依据片段：把回复里的一句话回连到"我们真的拿到的文字"上。

对标 Elicit/Scite/Semantic Reader 的"角标 → 原文上下文"——这是行业标配而我们此前只做到
"角标 → 论文卡"。差别很关键：卡片证明这篇存在，片段才证明这句话有依据。

只搜我们自己持有的文本（Provider 给的摘要/TLDR，以及已缓存并解析过的 PDF 正文），
找不到就如实返回空：**"没有依据"本身就是产品该显示的信息**，不许拿模型的话补一段假依据。
"""
from __future__ import annotations

import re
from typing import Any, Iterable

MIN_TOKENS = 2          # 至少两个可核对的词面重合，避免"研究/方法"这种单字巧合


def _tokens(text: str) -> set[str]:
    out = {t.lower() for t in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", text or "")}
    out |= {t for t in re.findall(r"\d+(?:\.\d+)?%?", text or "")}
    cjk = "".join(ch if ("一" <= ch <= "鿿") else " " for ch in (text or ""))
    for seg in cjk.split():
        out |= {seg[i:i + 3] for i in range(len(seg) - 2)}
    return out


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?。！？])\s+|(?<=[。！？])|\n", text or "")
    return [p.strip() for p in parts if len(p.strip()) >= 25]


def sources(paper: dict, pdf_sections: Iterable[tuple[str, str]] = ()) -> list[tuple[str, str]]:
    """这篇论文手里有哪些文字可以用：(来源标签, 原文)。"""
    out: list[tuple[str, str]] = []
    for key, label in (("tldr", "TLDR"), ("abstract", "摘要")):
        v = str(paper.get(key) or "").strip()
        if v:
            out.append((label, v))
    for name, body in pdf_sections or []:
        if (body or "").strip():
            out.append((f"PDF·{name}"[:40], body))
    return out


def best_spans(claim: str, paper: dict, *, pdf_sections: Iterable[tuple[str, str]] = (),
               limit: int = 2) -> list[dict[str, Any]]:
    """返回最能支撑 claim 的原文片段（带来源与重合度），没有就返回空列表。"""
    want = _tokens(claim)
    if not want:
        return []
    scored: list[dict[str, Any]] = []
    for label, body in sources(paper, pdf_sections):
        for sent in _sentences(body):
            have = _tokens(sent)
            overlap = want & have
            if len(overlap) < MIN_TOKENS:
                continue
            scored.append({"text": sent[:600], "source": label,
                           "overlap": len(overlap),
                           "coverage": round(len(overlap) / max(1, len(want)), 3)})
    scored.sort(key=lambda d: (-d["coverage"], -d["overlap"]))
    picked: list[dict[str, Any]] = []
    seen: set[str] = set()
    for s in scored:
        key = s["text"][:60]
        if key in seen:
            continue
        seen.add(key)
        picked.append(s)
        if len(picked) >= limit:
            break
    return picked


def pdf_sections_for(project_id: str, filename: str) -> list[tuple[str, str]]:
    """已缓存 PDF 的章节文本；没缓存就空——不为了凑证据去下载。"""
    if not filename:
        return []
    from companion.paper.downloader import PDF_DIR
    from companion.paper.parser import parse_pdf

    path = PDF_DIR / project_id / filename
    if not path.exists():
        return []
    sections = parse_pdf(str(path)).get("sections", {}) or {}
    return [(str(k), str(v or "")) for k, v in sections.items()]
