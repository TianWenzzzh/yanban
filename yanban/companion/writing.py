"""B7 证据到写作桥接：确定性六步导航、Markdown 工作稿、未编译 LaTeX 证据表。

复用 literature.matrix 的逐格摘要校验；不生成综述正文、不调用模型、不访问网络。
"""
from __future__ import annotations

import re
from typing import Any

from companion import exports
from companion.literature import matrix

__all__ = ["build_writing_guide", "export_writing_markdown", "export_latex_evidence"]

UNKNOWN = matrix.UNKNOWN


def _papers(papers: Any) -> list[dict]:
    if not isinstance(papers, list):
        raise TypeError("papers 必须是 list")
    return [paper for paper in papers if isinstance(paper, dict)]


def _columns(raw: Any) -> list[tuple[str, str]]:
    columns: list[tuple[str, str]] = []
    for column in raw or []:
        if isinstance(column, (list, tuple)) and len(column) == 2:
            columns.append((str(column[0]), str(column[1])))
    return columns


def _verified_rows(papers: list[dict], raw_matrix: dict | None) -> tuple[list[tuple[str, str]], list[dict]]:
    if not isinstance(raw_matrix, dict):
        return [], []
    columns = _columns(raw_matrix.get("columns"))
    by_id = {paper.get("id"): paper for paper in papers if paper.get("id")}
    rows: list[dict] = []
    for raw in raw_matrix.get("rows") or []:
        if not isinstance(raw, dict):
            continue
        paper = by_id.get(raw.get("id"))
        if paper is None:
            continue
        abstract = str(paper.get("abstract") or "")
        cells = []
        for key, label in columns:
            value = (raw.get("cells") or {}).get(key)
            evidence = (raw.get("evidence") or {}).get(key)
            answer, quote = matrix._cell({"a": value, "e": evidence}, abstract, strict=True)
            cells.append({"key": key, "label": label, "value": answer,
                          "quote": quote if answer != UNKNOWN else ""})
        rows.append({"paper": paper, "cells": cells})
    return columns, rows


def build_writing_guide(project: dict, papers: list[dict], raw_matrix: dict | None) -> dict:
    if not isinstance(project, dict):
        raise TypeError("project 必须是 dict")
    papers = _papers(papers)
    columns, rows = _verified_rows(papers, raw_matrix)
    abstracts = sum(bool(str(paper.get("abstract") or "").strip()) for paper in papers)
    verified = sum(cell["value"] != UNKNOWN for row in rows for cell in row["cells"])
    unknown = sum(cell["value"] == UNKNOWN for row in rows for cell in row["cells"])
    limits_ready = any(re.search(r"局限|limitation", cell["label"], re.I) and cell["value"] != UNKNOWN
                       for row in rows for cell in row["cells"])
    compared_papers = [row["paper"] for row in rows]
    citations_ready = bool(compared_papers) and all(
        str(paper.get("doi") or "").strip() or str(paper.get("url") or "").strip()
        for paper in compared_papers
    )
    query = str(project.get("query") or "").strip()
    return {
        "counts": {"papers": len(papers), "abstracts": abstracts, "compared": len(rows),
                   "verified": verified, "unknown": unknown},
        "steps": [
            {"id": "scope", "title": "定问题", "status": "ready" if query else "next",
             "detail": "已记录检索主题；请人工补全研究对象、时间范围与比较边界。" if query else "先输入一个可检索的研究主题。"},
            {"id": "sources", "title": "圈范围", "status": "ready" if abstracts >= 2 else "next",
             "detail": f"当前有 {abstracts} 篇含摘要文献；排除理由应保留。" if abstracts >= 2 else "至少保留两篇含摘要文献，再开始横向比较。"},
            {"id": "compare", "title": "建证据表", "status": "ready" if len(rows) >= 2 and verified > 0 else "next",
             "detail": f"已核验 {verified} 格，未知 {unknown} 格。" if len(rows) >= 2 and verified > 0 else "选择 2–4 篇有摘要论文进行比较；未知格不得补写。"},
            {"id": "limits", "title": "写局限", "status": "ready" if limits_ready else "next",
             "detail": "已有摘要支撑的局限信息；请区分作者自述与你的判断。" if limits_ready else "添加“局限”列并核对摘要；没有支撑就保留未知。"},
            {"id": "citations", "title": "核对引用", "status": "ready" if citations_ready else "next",
             "detail": "比较文献均有 DOI 或链接；正文引用仍需人工核对。" if citations_ready else "比较文献缺少 DOI 与链接，先补齐题录信息。"},
            {"id": "write", "title": "人工成文", "status": "human",
             "detail": "研伴只提供证据与结构，不自动生成综述正文或结论。"},
        ],
    }


def _md_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\r\n", " ").replace("\n", " ")


def export_writing_markdown(project: dict, papers: list[dict], raw_matrix: dict | None) -> bytes:
    guide = build_writing_guide(project, papers, raw_matrix)
    papers = _papers(papers)
    columns, rows = _verified_rows(papers, raw_matrix)
    name = str(project.get("name") or project.get("id") or "研究项目")
    lines = [
        f"# {name} · 写作工作稿",
        "",
        "> 摘要级证据工作稿；不自动生成综述正文，不承诺全文、页码或引用语境。",
        "> 本工作稿不编译 LaTeX；证据表需在本地编译并人工核对目标 venue 要求。",
        f"- 已核验证据：{guide['counts']['verified']} 格",
        f"- 未知：{guide['counts']['unknown']} 格",
        "",
        "## 写作导航",
        "",
    ]
    for step in guide["steps"]:
        mark = "x" if step["status"] == "ready" else " "
        lines.append(f"- [{mark}] {step['title']}：{step['detail']}")
    lines.extend(["", "## 比较证据", ""])
    if rows:
        lines.append("| 文献 | 维度 | 值 | 摘要引句 |")
        lines.append("|---|---|---|---|")
        for row in rows:
            paper = row["paper"]
            for cell in row["cells"]:
                quote = cell["quote"] or UNKNOWN
                lines.append(f"| {_md_cell(str(paper.get('title') or paper.get('id')))} | {_md_cell(cell['label'])} | {_md_cell(cell['value'])} | {_md_cell(quote)} |")
    else:
        lines.append("当前没有可导出的比较行。")
    lines.extend([
        "", "## 待你撰写", "",
        "### 研究问题与范围", "",
        "> 用一句话写清研究对象、时间范围、纳入标准与排除标准。", "",
        "### 共识与分歧", "",
        "> 按比较维度分别整理一致结论、冲突结论与未知；每条事实句附文献 ID。", "",
        "### 局限与未来方向", "",
        "> 区分摘要中作者自述的局限与你的方法学判断；不要把未知写成负面结论。", "",
        "## 可复现记录（待你填写）", "",
        "- 数据来源：", "- 参数／随机种子：", "- 代码／环境描述：", "- 版本日期：", "",
        "> 本工作稿不执行代码，也不验证上述记录。", "",
        "## 提交前检查", "",
        "- [ ] 每个事实句都能回到摘要引句或完整题录",
        "- [ ] 数字、因果词和评价词没有被摘要支撑时已删除或改为未知",
        "- [ ] 同名文献按 ID 区分，没有把标题当作摘要证据",
        "- [ ] 最终引用已打开原文核对；本工作稿不替代全文阅读",
        "- [ ] 已按目标 venue 检查结构、格式与 AI 使用披露要求",
        "",
    ])
    return "\n".join(lines).encode("utf-8")


def _tex(value: str) -> str:
    return exports._latex_escape(re.sub(r"[\r\n]+", " ", value))


def export_latex_evidence(project: dict, papers: list[dict], raw_matrix: dict | None) -> bytes:
    if not isinstance(project, dict):
        raise TypeError("project 必须是 dict")
    papers = _papers(papers)
    columns, rows = _verified_rows(papers, raw_matrix)
    lines = [
        "% 由研伴导出：摘要级证据表；不是综述正文；本文件未编译。",
        "% 需在本地使用 ctexart、longtable、booktabs；提交前请人工核对原文与目标期刊要求。",
        r"\documentclass{ctexart}",
        r"\usepackage{longtable,booktabs}",
        r"\title{研伴摘要级证据表}",
        r"\author{}",
        r"\date{}",
        r"\begin{document}",
        r"\maketitle",
        r"\section*{摘要级比较证据}",
        "本文件由研伴导出，未编译。每个非未知值均重新核对了摘要连续原文；字符串核验不证明语义蕴含、因果强度或引用恰当。",
    ]
    if not rows:
        lines.extend(["", "当前没有可导出的比较行。"])
    for row in rows:
        paper = row["paper"]
        lines.extend(["", r"\subsection*{" + _tex(str(paper.get("title") or paper.get("id"))) + "}"])
        lines.append("来源：" + _tex(str(paper.get("source") or UNKNOWN)) + "；文献 ID：" + _tex(str(paper.get("id"))))
        if paper.get("doi"):
            lines.append("DOI：" + _tex(str(paper["doi"])))
        if paper.get("url"):
            lines.append("链接：" + _tex(str(paper["url"])))
        lines.extend([
            "", r"\begin{longtable}{@{}p{0.18\linewidth}p{0.76\linewidth}@{}}",
            r"\toprule", "维度 & 摘要中的证据 " + r"\\", r"\midrule", r"\endfirsthead",
            r"\toprule", "维度 & 摘要中的证据 " + r"\\", r"\midrule", r"\endhead",
        ])
        for cell in row["cells"]:
            value = UNKNOWN if cell["value"] == UNKNOWN else f"{_tex(cell['value'])}；摘要引句：{_tex(cell['quote'])}"
            lines.append(f"{_tex(cell['label'])} & {value} " + r"\\")
        lines.extend([r"\bottomrule", r"\end{longtable}"])
    lines.extend([
        "", r"\section*{使用边界}",
        "本表只覆盖摘要。未知格不得补写成负面结论；正文引用前必须打开原文核对题录、语境与结论强度。",
        "研伴不生成综述正文、不执行 LaTeX 编译，也不对期刊录用或格式合规作保证。",
        "", r"\end{document}",
    ])
    return "\n".join(lines).encode("utf-8")