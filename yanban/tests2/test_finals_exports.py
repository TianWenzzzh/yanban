"""B5 独立导出核心：真实归档结构、确定性与 append-only 采纳流。"""
from __future__ import annotations

import copy
import io
import json
import zipfile
import xml.etree.ElementTree as ET

import pytest


def _core():
    from companion import exports
    return exports


PAPERS = [
    {"id": "p2", "title": "Zeta <&> 研究", "year": 2025, "abstract": "第二个摘要"},
    {"id": "p1", "title": "Alpha | 研究", "year": 2024, "doi": "10.1/example",
     "abstract": "第一个摘要"},
]
MATRIX = {
    "columns": [("method", "方法"), ("metric", "指标")],
    "rows": [
        {"id": "p2", "title": "Zeta <&> 研究", "cells": {"method": "模型 B", "metric": "91%"}},
        {"id": "p1", "title": "Alpha | 研究",
         "cells": {"method": "模型 A | 对照", "metric": "未知"},
         "evidence": {"method": "原文：模型 A | 对照"}},
    ],
}


def _zip_parts(data: bytes) -> tuple[dict[str, bytes], list[zipfile.ZipInfo]]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        infos = archive.infolist()
        return {info.filename: archive.read(info) for info in infos}, infos


def test_outline_contains_sorted_literature_matrix_and_escaped_cells():
    exports = _core()
    before = copy.deepcopy((PAPERS, MATRIX))
    data = exports.export_literature_outline("项目 <&>", PAPERS, matrix=MATRIX)
    assert isinstance(data, bytes)
    text = data.decode("utf-8")
    assert text.startswith("# 项目 <&>\n")
    assert "Alpha | 研究" in text and "Zeta <&> 研究" in text
    assert text.index("Alpha \\| 研究") < text.index("Zeta <&> 研究")
    assert "模型 A \\| 对照" in text
    assert "原文：模型 A \\| 对照" in text
    assert (PAPERS, MATRIX) == before


@pytest.mark.parametrize("title,papers,matrix", [
    ("", [], None),
    (None, [], None),
    ("项目", {}, None),
    ("项目", [{}], None),
    ("项目", [{"title": 3}], None),
    ("项目", [{"title": "论文", "year": "2024"}], None),
    ("项目", [], {"columns": [], "rows": []}),
    ("项目", [], {"columns": [("method",)], "rows": []}),
    ("项目", [], {"columns": [("method", "方法")], "rows": "bad"}),
])
def test_outline_rejects_invalid_input_boundaries(title, papers, matrix):
    with pytest.raises((TypeError, ValueError)):
        _core().export_literature_outline(title, papers, matrix=matrix)


def test_xmind_zip_has_valid_topics_fixed_metadata_and_deterministic_order():
    exports = _core()
    first = exports.export_xmind("项目 <&>", PAPERS, matrix=MATRIX)
    second = exports.export_xmind("项目 <&>", PAPERS, matrix=MATRIX)
    assert first == second
    parts, infos = _zip_parts(first)
    assert {"content.json", "metadata.json", "manifest.xml"} <= parts.keys()
    assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in infos)
    assert [info.filename for info in infos] == sorted(parts)
    ET.fromstring(parts["manifest.xml"])
    content = json.loads(parts["content.json"])
    assert isinstance(content, list) and len(content) == 1
    sheet = content[0]
    assert sheet["class"] == "sheet" and sheet["title"] == "项目 <&>"
    root = sheet["rootTopic"]
    assert root["class"] == "topic" and root["title"] == "项目 <&>"
    papers = root["children"]["attached"][0]["children"]["attached"]
    assert [topic["title"] for topic in papers] == ["Alpha | 研究", "Zeta <&> 研究"]
    assert all(topic["class"] == "topic" for topic in papers)
    fields = papers[0]["children"]["attached"]
    assert fields[0]["title"] == "方法：模型 A | 对照"
    assert fields[0]["children"]["attached"][0]["title"] == "证据：原文：模型 A | 对照"


def test_xmind_rejects_unknown_matrix_row_without_inventing_a_paper():
    matrix = copy.deepcopy(MATRIX)
    matrix["rows"].append({"id": "missing", "title": "臆造论文", "cells": {}})
    with pytest.raises(ValueError, match="文献"):
        _core().export_xmind("项目", PAPERS, matrix=matrix)


def test_svg_is_parseable_escaped_self_contained_and_theme_aware():
    exports = _core()
    injected = '<script id="bad"> & "标题"'
    light = exports.export_technology_route_svg(
        injected, ["问题 <&>", {"title": "方法", "description": "实现 & 验证"}],
        width=1200, height=800,
    )
    dark = exports.export_technology_route_svg(
        injected, ["问题 <&>", {"title": "方法", "description": "实现 & 验证"}],
        width=1200, height=800, dark=True,
    )
    root = ET.fromstring(light)
    ns = {"s": "http://www.w3.org/2000/svg"}
    assert root.tag == "{http://www.w3.org/2000/svg}svg"
    assert root.attrib["viewBox"] == "0 0 1200 800"
    assert (root.attrib["width"], root.attrib["height"]) == ("1200", "800")
    assert injected in "".join(root.itertext())
    assert b"<script" not in light
    assert not root.findall(".//s:script", ns)
    assert not [node for node in root.iter() if any(key.endswith("href") for key in node.attrib)]
    style = root.find("s:style", ns).text
    assert "#111827" in style
    dark_root = ET.fromstring(dark)
    assert "#ffffff" in dark_root.find("s:style", ns).text
    assert light != dark


@pytest.mark.parametrize("kwargs", [
    {"title": ""}, {"title": "路线", "steps": []},
    {"title": "路线", "steps": ["ok", 3]},
    {"title": "路线", "steps": ["bad\x00text"]},
    {"title": "路线", "steps": ["ok"], "width": True},
    {"title": "路线", "steps": ["ok"], "width": 100},
    {"title": "路线", "steps": ["ok"], "height": 0},
])
def test_svg_rejects_invalid_input_boundaries(kwargs):
    with pytest.raises((TypeError, ValueError)):
        _core().export_technology_route_svg(**kwargs)


def test_docx_structured_report_opens_as_ooxml_with_title_paragraph_and_table():
    exports = _core()
    injected = '<w:r><w:t>注入</w:t></w:r> & 标题'
    report = {
        "title": injected,
        "blocks": [
            {"type": "heading", "text": "研究问题", "level": 1},
            {"type": "paragraph", "text": "第一段 & 第二行\n下一行"},
            {"type": "table", "headers": ["方法", "结果"], "rows": [["A & B", "91%"]]},
        ],
    }
    before = copy.deepcopy(report)
    data = exports.export_report_docx(report)
    assert isinstance(data, bytes)
    parts, _ = _zip_parts(data)
    assert {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} <= parts.keys()
    for name, raw in parts.items():
        if name.endswith((".xml", ".rels")):
            ET.fromstring(raw)
    types = ET.fromstring(parts["[Content_Types].xml"])
    overrides = {node.attrib["PartName"] for node in types if node.tag.endswith("Override")}
    assert "/word/document.xml" in overrides
    rels = ET.fromstring(parts["_rels/.rels"])
    assert any(node.attrib.get("Type", "").endswith("/officeDocument")
               and node.attrib.get("Target") == "word/document.xml" for node in rels)
    doc = ET.fromstring(parts["word/document.xml"])
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    text = "".join(node.text or "" for node in doc.findall(".//w:t", ns))
    assert injected in text
    assert "副本导出，不覆盖原稿" in text
    assert "研究问题" in text and "第一段 & 第二行" in text and "A & B" in text
    assert len(doc.findall(".//w:tbl", ns)) == 1
    assert len(doc.findall(".//w:tr", ns)) == 2
    assert len(doc.findall(".//w:pStyle[@w:val='Heading1']", ns)) == 1
    assert report == before


def test_docx_stdlib_fallback_is_deterministic_and_parses_markdown_tables(monkeypatch):
    exports = _core()
    real_import = __import__

    def without_docx(name, *args, **kwargs):
        if name == "docx":
            raise ModuleNotFoundError(f"No module named '{name}'", name=name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr("builtins.__import__", without_docx)
    report = {"title": "综述副本", "body": (
        "## 结论\n这是正文段落。\n\n"
        "| 方法 | 指标 |\n| --- | --- |\n| RAG | 90% |\n"
    )}
    first = exports.export_report_docx(report)
    second = exports.export_report_docx(report)
    assert first == second
    parts, infos = _zip_parts(first)
    assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in infos)
    doc = ET.fromstring(parts["word/document.xml"])
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    assert doc.find(".//w:pStyle[@w:val='Heading2']", ns) is not None
    assert len(doc.findall(".//w:tbl", ns)) == 1
    assert "RAG" in "".join(node.text or "" for node in doc.findall(".//w:t", ns))


@pytest.mark.parametrize("report", [
    {}, {"title": ""}, {"title": "报告", "blocks": "bad"},
    {"title": "报告", "blocks": [{"type": "unknown", "text": "x"}]},
    {"title": "报告", "blocks": [{"type": "paragraph", "text": ""}]},
    {"title": "报告", "blocks": [{"type": "table", "headers": [], "rows": []}]},
    {"title": "报告", "blocks": [{"type": "table", "headers": ["A"], "rows": [["x", "y"]]}]},
    {"title": "报告", "body": "没有结构化内容\x01"},
])
def test_docx_rejects_invalid_report_boundaries(report):
    with pytest.raises((TypeError, ValueError)):
        _core().export_report_docx(report)


def _create(exports, *, sid="s1", before="旧稿", after="新稿"):
    return exports.create_suggestion(
        None, suggestion_id=sid, target="结论", before=before, after=after,
        reason="补强论证", actor="作者",
    )


def test_suggestion_accept_rollback_preserves_every_prior_history_event():
    exports = _core()
    created = _create(exports)
    accepted = exports.review_suggestion(created, "s1", "accept", reviewer="导师")
    rolled_back = exports.rollback_suggestion(accepted, "s1", actor="作者")
    assert created["history"] == accepted["history"][:1]
    assert accepted["history"] == rolled_back["history"][:2]
    assert [event["type"] for event in rolled_back["history"]] == ["create", "review", "rollback"]
    assert [event["seq"] for event in rolled_back["history"]] == [1, 2, 3]
    assert (created["content"], accepted["content"], rolled_back["content"]) == ("旧稿", "新稿", "旧稿")
    assert accepted["content"] == "新稿", "回退不得修改调用方持有的旧状态"


def test_suggestion_reject_keeps_original_content_and_cannot_rollback():
    exports = _core()
    created = _create(exports)
    rejected = exports.review_suggestion(created, "s1", "reject", reviewer="导师", comment="证据不足")
    assert rejected["content"] == "旧稿"
    assert rejected["history"][:1] == created["history"]
    assert rejected["history"][-1]["decision"] == "reject"
    assert rejected["history"][-1]["comment"] == "证据不足"
    with pytest.raises(ValueError, match="rejected"):
        exports.rollback_suggestion(rejected, "s1")


@pytest.mark.parametrize("operation", [
    lambda e, s: e.review_suggestion(s, "missing", "accept"),
    lambda e, s: e.review_suggestion(s, "s1", "maybe"),
    lambda e, s: e.rollback_suggestion(s, "s1"),
    lambda e, s: e.create_suggestion(s, suggestion_id="s1", target="结论", before="旧稿", after="另一稿"),
    lambda e, s: e.create_suggestion(s, suggestion_id="s2", target="结论", before="臆造原稿", after="新稿"),
])
def test_suggestion_rejects_unknown_invalid_or_forged_operations(operation):
    exports = _core()
    with pytest.raises((TypeError, ValueError)):
        operation(exports, _create(exports))


def test_suggestion_rejects_second_review_double_rollback_and_overlapping_accept():
    exports = _core()
    pending = _create(exports)
    with pytest.raises(ValueError, match="pending"):
        exports.review_suggestion(exports.review_suggestion(pending, "s1", "accept"), "s1", "reject")
    accepted = exports.review_suggestion(pending, "s1", "accept")
    with pytest.raises(ValueError, match="rolled_back"):
        exports.rollback_suggestion(exports.rollback_suggestion(accepted, "s1"), "s1")
    with pytest.raises(ValueError, match="accepted"):
        exports.create_suggestion(
            accepted, suggestion_id="s2", target="结论", before="新稿", after="第三稿")


def test_suggestion_rejects_corrupt_or_forged_append_only_history():
    exports = _core()
    accepted = exports.review_suggestion(_create(exports), "s1", "accept")
    missing_event = copy.deepcopy(accepted)
    missing_event["history"].pop(0)
    bad_sequence = copy.deepcopy(accepted)
    bad_sequence["history"][1]["seq"] = 99
    forged_rollback = copy.deepcopy(accepted)
    forged_rollback["history"].append({
        "seq": 3, "type": "rollback", "suggestion_id": "s1", "actor": "臆造",
    })
    forged_rollback["content"] = "旧稿"
    wrong_content = copy.deepcopy(accepted)
    wrong_content["content"] = "臆造内容"
    for ledger in (missing_event, bad_sequence, forged_rollback, wrong_content):
        with pytest.raises(ValueError):
            exports.review_suggestion(ledger, "s1", "reject")


def test_suggestion_rejects_empty_ids_and_noop_edits():
    exports = _core()
    with pytest.raises(ValueError):
        exports.create_suggestion(None, suggestion_id="", target="结论", before="旧稿", after="新稿")
    with pytest.raises(ValueError):
        exports.create_suggestion(None, suggestion_id="s1", target="结论", before="旧稿", after="旧稿")
