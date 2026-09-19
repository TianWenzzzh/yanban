"""PDF 解析：PyMuPDF 页文本 + 章节结构启发式（2.0 任务书 §16/§21）。"""
from __future__ import annotations

import re

import pymupdf

SECTION_PATTERNS = [
    ("abstract", r"^\s*abstract\b"),
    ("introduction", r"^\s*(1\.?\s+)?introduction\b"),
    ("related_work", r"^\s*(2\.?\s+)?related\s+work\b"),
    ("method", r"^\s*(3\.?\s+)?(method|methodology|approach|model|proposed)\b"),
    ("experiments", r"^\s*(4\.?\s+)?(experiments?|evaluation|results?)\b"),
    ("discussion", r"^\s*\d?\.?\s*discussion\b"),
    ("conclusion", r"^\s*\d?\.?\s*(conclusion|summary)\b"),
    ("references", r"^\s*references\b"),
]


def parse_pdf(path: str) -> dict:
    """返回 {"pages": [{"page": n, "text": ...}], "sections": {name: text}, "meta": {...}}。"""
    doc = pymupdf.open(path)
    pages = []
    full_lines: list[tuple[int, str]] = []
    for i, page in enumerate(doc, start=1):
        text = page.get_text("text") or ""
        pages.append({"page": i, "text": text})
        for line in text.splitlines():
            full_lines.append((i, line.strip()))
    meta = {}
    if doc.metadata:
        meta = {k: v for k, v in doc.metadata.items() if v}
    doc.close()

    # 章节启发式：扫描标题行 → 收集到下一标题前的文本
    sections: dict[str, str] = {}
    current = None
    buf: dict[str, list[str]] = {}
    for page_no, line in full_lines:
        matched = None
        low = line.lower()
        if 3 < len(line) < 80:  # 标题行长度启发
            for name, pat in SECTION_PATTERNS:
                if re.match(pat, low):
                    matched = name
                    break
        if matched:
            current = matched
            buf.setdefault(current, [])
            continue
        if current:
            buf[current].append(line)
    for name, lines in buf.items():
        sections[name] = "\n".join(lines)[:6000]
    return {"pages": pages, "sections": sections, "meta": meta}


def section_text(parsed: dict, name: str) -> str:
    return parsed.get("sections", {}).get(name, "")
