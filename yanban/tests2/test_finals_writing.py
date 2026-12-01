"""B7 写作桥接：六步导航、Markdown 工作稿、未编译 LaTeX 证据表。"""
from __future__ import annotations

import copy
import importlib.util
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def writing():
    return _module("b7_writing", ROOT / "companion" / "writing.py")


PROJECT = {"id": "proj1", "name": "多智能体协作", "query": "多智能体协作综述"}
PAPERS = [
    {"id": "p1", "title": "Alpha & <研究>", "abstract": "We propose CLIP. Accuracy 91%. Limitations: small sample.",
     "doi": "10.1000/alpha", "url": "", "source": "openalex"},
    {"id": "p2", "title": "Beta | 研究", "abstract": "We use CNN. F1 0.8. However limited data.",
     "doi": "", "url": "https://example.org/beta", "source": "crossref"},
]
MATRIX = {
    "columns": [("method", "方法"), ("metric", "指标"), ("limitation", "局限")],
    "rows": [
        {"id": "p1", "title": "Alpha & <研究>",
         "cells": {"method": "CLIP", "metric": "91%", "limitation": "small sample"},
         "evidence": {"method": "We propose CLIP", "metric": "Accuracy 91%", "limitation": "Limitations: small sample"}},
        {"id": "p2", "title": "Beta | 研究",
         "cells": {"method": "CNN", "metric": "0.8", "limitation": "limited data"},
         "evidence": {"method": "We use CNN", "metric": "F1 0.8", "limitation": "However limited data"}},
    ],
}


def test_guide_counts_revalidated_cells_and_keeps_human_write(writing):
    before = copy.deepcopy((PROJECT, PAPERS, MATRIX))
    guide = writing.build_writing_guide(PROJECT, PAPERS, MATRIX)
    assert guide["counts"] == {"papers": 2, "abstracts": 2, "compared": 2, "verified": 6, "unknown": 0}
    assert guide["steps"][-1]["id"] == "write"
    assert guide["steps"][-1]["status"] == "human"
    assert (PROJECT, PAPERS, MATRIX) == before


def test_missing_or_fabricated_evidence_becomes_unknown(writing):
    matrix = copy.deepcopy(MATRIX)
    matrix["rows"][0]["evidence"]["method"] = "not in abstract"
    matrix["rows"][1]["evidence"]["metric"] = ""
    guide = writing.build_writing_guide(PROJECT, PAPERS, matrix)
    assert guide["counts"]["verified"] == 4
    assert guide["counts"]["unknown"] == 2
    tex = writing.export_latex_evidence(PROJECT, PAPERS, matrix).decode("utf-8")
    assert tex.count("未知") >= 2


def test_markdown_workdraft_is_human_boundary_and_reproducibility_template(writing):
    data = writing.export_writing_markdown(PROJECT, PAPERS, MATRIX)
    text = data.decode("utf-8")
    assert "人工成文" in text
    assert "不自动生成综述正文" in text
    assert "可复现记录" in text
    assert "数据来源：" in text and "参数／随机种子：" in text
    assert "提交前检查" in text
    assert "已核验证据：6 格" in text


def test_latex_evidence_is_uncompiled_escaped_and_structured(writing):
    data = writing.export_latex_evidence(PROJECT, PAPERS, MATRIX)
    text = data.decode("utf-8")
    assert r"\documentclass{ctexart}" in text
    assert r"\usepackage{longtable,booktabs}" in text
    assert "未编译" in text
    assert r"\&" in text and r"\textless{}" in text
    assert text.count(r"\end{document}") == 1
    injected = copy.deepcopy(PAPERS)
    injected[0]["title"] = r"\end{document}恶意"
    injected_tex = writing.export_latex_evidence(PROJECT, injected, MATRIX).decode("utf-8")
    assert injected_tex.count(r"\end{document}") == 1
    assert r"\textbackslash{}end\{document\}" in injected_tex


def test_empty_project_does_not_invent_evidence(writing):
    guide = writing.build_writing_guide({"id": "empty", "name": "空", "query": ""}, [], None)
    assert guide["counts"] == {"papers": 0, "abstracts": 0, "compared": 0, "verified": 0, "unknown": 0}
    assert guide["steps"][0]["status"] == "next"
    tex = writing.export_latex_evidence({"id": "empty", "name": "空", "query": ""}, [], None).decode("utf-8")
    assert "当前没有可导出的比较行" in tex