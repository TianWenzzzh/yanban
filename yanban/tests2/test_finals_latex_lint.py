"""B7 LaTeX 开放交付与论文结构体检：纯函数、确定性、无网络。"""
from __future__ import annotations

import copy
import importlib.util
import io
import json
import pathlib
import sys
import zipfile

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _module(name: str, path: pathlib.Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def exports():
    return _module("b7_exports", ROOT / "companion" / "exports.py")


@pytest.fixture()
def lint():
    return _module("b7_report_lint", ROOT / "companion" / "report_lint.py")


REPORT = {
    "title": "多智能体协作综述",
    "body": "\n".join([
        "# 摘要", "本文综述多智能体协作方法 [p1]。",
        "# 引言", "研究问题来自文献缺口 [p2]。",
        "# 方法", "采用受控对比实验。",
        "# 结果", "表 1 给出主要指标。",
        "# 讨论", "结果受样本规模限制。",
        "# 结论", "未来工作将扩展真实互联取证。",
        "# 参考文献", "[p1] Alpha. [p2] Beta.",
    ]),
}
PAPERS = [
    {"id": "p2", "title": "Beta & <研究>", "year": 2025, "authors": ["李四", "王五"],
     "doi": "10.1000/beta", "url": "https://example.org/beta", "venue": "J. Test"},
    {"id": "p1", "title": "Alpha | 研究", "year": 2024, "authors": "张三",
     "venue": "Conf. Test"},
]


def _parts(data: bytes) -> tuple[dict[str, bytes], list[zipfile.ZipInfo]]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        infos = archive.infolist()
        return {info.filename: archive.read(info) for info in infos}, infos


def test_latex_bundle_is_deterministic_escaped_and_cites_known_papers(exports):
    before = copy.deepcopy((REPORT, PAPERS))
    first = exports.export_latex_bundle(REPORT, PAPERS, template="ieee")
    second = exports.export_latex_bundle(REPORT, PAPERS, template="ieee")
    assert first == second
    parts, infos = _parts(first)
    assert {"main.tex", "references.bib", "README.md", "template.json"} <= parts.keys()
    assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in infos)
    assert [info.filename for info in infos] == sorted(parts)
    tex = parts["main.tex"].decode("utf-8")
    bib = parts["references.bib"].decode("utf-8")
    assert r"\documentclass{article}" in tex
    assert r"\bibliographystyle{ieeetr}" in tex
    assert r"\cite{p1}" in tex and r"\cite{p2}" in tex
    assert r"\section{摘要}" in tex
    assert "Alpha | 研究" in bib
    assert r"Beta \& \textless{}研究\textgreater{}" in bib
    assert "10.1000/beta" in bib
    assert json.loads(parts["template.json"])["template"] == "ieee"
    assert (REPORT, PAPERS) == before


def test_latex_bundle_rejects_invalid_inputs(exports):
    with pytest.raises((TypeError, ValueError)):
        exports.export_latex_bundle({"title": "", "body": "x"}, PAPERS)
    with pytest.raises((TypeError, ValueError)):
        exports.export_latex_bundle(REPORT, [{}])
    with pytest.raises((TypeError, ValueError)):
        exports.export_latex_bundle(REPORT, PAPERS, template="unknown")
    with pytest.raises((TypeError, ValueError)):
        exports.export_latex_bundle(REPORT, [{"id": "p1", "title": "x", "year": "2024"}])


def test_lint_flags_missing_sections_unknown_citation_and_limitations(lint):
    result = lint.lint_report({"title": "短文", "body": "# 引言\n没有引用。"}, PAPERS)
    codes = {issue["code"] for issue in result["issues"]}
    assert "missing_section" in codes
    assert "no_citation" in codes
    assert "missing_limitations" in codes
    assert result["summary"]["error_count"] >= 0
    unknown = lint.lint_report({"title": "短文", "body": "# 摘要\n臆造引用 [ghost]。"}, PAPERS)
    assert any(issue["code"] == "unknown_citation" and issue["severity"] == "error"
               for issue in unknown["issues"])


def test_lint_accepts_structured_report_and_is_deterministic(lint):
    before = copy.deepcopy((REPORT, PAPERS))
    first = lint.lint_report(REPORT, PAPERS)
    second = lint.lint_report(REPORT, PAPERS)
    assert first == second
    assert not any(issue["severity"] == "error" for issue in first["issues"])
    assert {"摘要", "引言", "方法", "结果", "讨论", "结论", "参考文献"} <= set(first["sections"])
    assert first["summary"]["citation_count"] == 2
    assert (REPORT, PAPERS) == before


def test_lint_empty_report_returns_issues_not_exception(lint):
    result = lint.lint_report({"title": "空", "body": ""}, [])
    assert result["issues"]
    assert result["summary"]["section_count"] == 0