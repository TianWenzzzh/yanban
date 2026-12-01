"""B7 论文结构体检：确定性规则，不调用模型、不访问网络或数据库。"""
from __future__ import annotations

import re
from typing import Any

__all__ = ["lint_report"]

_SECTION_ALIASES: dict[str, tuple[str, ...]] = {
    "摘要": ("摘要", "abstract", "summary"),
    "引言": ("引言", "绪论", "introduction", "background"),
    "方法": ("方法", "材料与方法", "methods", "methodology", "materials and methods"),
    "结果": ("结果", "实验结果", "results", "experiments", "evaluation"),
    "讨论": ("讨论", "discussion", "analysis"),
    "结论": ("结论", "总结", "conclusion", "conclusions", "future work"),
    "参考文献": ("参考文献", "references", "bibliography"),
}
_REQUIRED = tuple(_SECTION_ALIASES)
_LIMITATION_RE = re.compile(r"局限|不足|限制|威胁|limitations?|threats?\s+to\s+validity", re.I)
_DATA_RE = re.compile(r"数据可用|数据开放|代码开源|数据与代码|data\s+availability|code\s+availability|artifact\s+availability", re.I)
_CITE_RE = re.compile(r"\[([^\]\s]+)\](?!\()")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$")


def _text(value: Any, name: str, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} 必须是 str")
    if not empty and not value.strip():
        raise ValueError(f"{name} 不能为空")
    return value


def _canonical_heading(text: str) -> str | None:
    normalized = re.sub(r"[\s:：.。、]+", " ", text.strip().casefold())
    for canonical, aliases in _SECTION_ALIASES.items():
        if any(normalized == alias.casefold() or normalized.startswith(alias.casefold() + " ")
               for alias in aliases):
            return canonical
    return None


def lint_report(report: dict, papers: list[dict]) -> dict:
    if not isinstance(report, dict):
        raise TypeError("report 必须是 dict")
    if not isinstance(papers, list):
        raise TypeError("papers 必须是 list")
    title = _text(report.get("title", ""), "report.title", empty=True)
    body = _text(report.get("body", ""), "report.body", empty=True)
    known_ids = {p.get("id") for p in papers if isinstance(p, dict) and isinstance(p.get("id"), str)}
    sections: list[str] = []
    section_chars: dict[str, int] = {}
    current: str | None = None
    for line in body.splitlines():
        heading = _HEADING_RE.match(line.strip())
        if heading:
            current = _canonical_heading(heading.group(2))
            if current and current not in sections:
                sections.append(current)
                section_chars[current] = 0
            continue
        if current and line.strip():
            section_chars[current] += len(line.strip())
    cited = sorted({token for token in _CITE_RE.findall(body) if token in known_ids})
    unknown = sorted({token for token in _CITE_RE.findall(body)
                      if token not in known_ids and re.fullmatch(r"[A-Za-z0-9_-]+", token)})
    issues: list[dict] = []
    for section in _REQUIRED:
        if section not in sections:
            issues.append({"code": "missing_section", "severity": "warning",
                           "message": f"缺少「{section}」节", "evidence": section})
    if known_ids and not cited:
        issues.append({"code": "no_citation", "severity": "warning",
                       "message": "项目已有论文，但正文没有可识别的引用标记", "evidence": ""})
    for token in unknown:
        issues.append({"code": "unknown_citation", "severity": "error",
                       "message": f"引用标记 [{token}] 不在项目论文中", "evidence": token})
    if not _LIMITATION_RE.search(body):
        issues.append({"code": "missing_limitations", "severity": "warning",
                       "message": "未检测到局限/不足/有效性威胁说明", "evidence": ""})
    if not _DATA_RE.search(body):
        issues.append({"code": "missing_data_availability", "severity": "info",
                       "message": "未检测到数据/代码可用性说明", "evidence": ""})
    if "摘要" in section_chars and not 80 <= section_chars["摘要"] <= 1200:
        issues.append({"code": "abstract_length", "severity": "info",
                       "message": "摘要字符数偏离常见区间（80–1200）", "evidence": str(section_chars["摘要"])})
    if title and len(title) > 120:
        issues.append({"code": "title_length", "severity": "info",
                       "message": "标题超过 120 字符", "evidence": str(len(title))})
    counts = {severity: sum(issue["severity"] == severity for issue in issues)
              for severity in ("error", "warning", "info")}
    return {
        "title": title,
        "sections": sections,
        "section_chars": section_chars,
        "citations": cited,
        "unknown_citations": unknown,
        "issues": issues,
        "summary": {
            "section_count": len(sections),
            "citation_count": len(cited),
            "error_count": counts["error"],
            "warning_count": counts["warning"],
            "info_count": counts["info"],
        },
    }