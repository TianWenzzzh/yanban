"""B5 独立导出核心：纯函数生成文献大纲、XMind、SVG、DOCX 与建议采纳流。

本模块不读写用户文件、不访问网络或数据库；所有导出均返回 bytes。
建议流以事件历史为唯一事实源，每次操作返回新 dict，回退只追加事件。
"""
from __future__ import annotations

import copy
import io
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from typing import Any

__all__ = [
    "export_literature_outline", "export_xmind", "export_technology_route_svg",
    "export_report_docx", "export_latex_bundle", "create_suggestion", "review_suggestion", "rollback_suggestion",
]

_SVG_NS = "http://www.w3.org/2000/svg"
_W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
_CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"
_FIXED_ZIP_TIME = (1980, 1, 1, 0, 0, 0)
_BAD_XML_CHAR = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
_COPY_NOTE = "副本导出，不覆盖原稿"


def _text(value: Any, name: str, *, empty: bool = False) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{name} 必须是 str")
    if not empty and not value.strip():
        raise ValueError(f"{name} 不能为空")
    if _BAD_XML_CHAR.search(value):
        raise ValueError(f"{name} 含 XML 非法控制字符")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{name} 含无效 Unicode") from exc
    return value


def _line(value: Any, name: str, *, empty: bool = False) -> str:
    value = _text(value, name, empty=empty)
    if "\n" in value or "\r" in value:
        raise ValueError(f"{name} 不能包含换行")
    return value


def _dict(value: Any, name: str) -> dict:
    if not isinstance(value, dict):
        raise TypeError(f"{name} 必须是 dict")
    return value


def _list(value: Any, name: str) -> list:
    if not isinstance(value, list):
        raise TypeError(f"{name} 必须是 list")
    return value


def _optional_text(item: dict, key: str) -> str:
    value = item.get(key)
    return "" if value is None else _text(value, key, empty=True)


def _paper_key(paper: dict) -> str:
    return paper["id"] or paper["title"]


def _project_data(title: Any, papers: Any, matrix: Any) -> tuple[str, list[dict], list[tuple[str, str]], dict]:
    title = _line(title, "title")
    normalized: list[dict] = []
    seen: set[str] = set()
    for index, raw in enumerate(_list(papers, "papers")):
        paper = _dict(raw, f"papers[{index}]")
        item = {
            "id": _line(paper.get("id"), f"papers[{index}].id", empty=True) if paper.get("id") is not None else "",
            "title": _line(paper.get("title"), f"papers[{index}].title"),
            "year": paper.get("year"),
            "doi": _line(paper.get("doi"), f"papers[{index}].doi", empty=True) if paper.get("doi") is not None else "",
            "abstract": _optional_text(paper, "abstract"),
        }
        if item["year"] is not None and (type(item["year"]) is not int or item["year"] < 0):
            raise ValueError(f"papers[{index}].year 必须是非负整数")
        key = _paper_key(item)
        if key in seen:
            raise ValueError(f"论文标识重复：{key}")
        seen.add(key)
        normalized.append(item)
    normalized.sort(key=lambda p: (p["title"].casefold(), p["title"], p["id"], p["year"] if p["year"] is not None else -1))

    columns: list[tuple[str, str]] = []
    rows: dict[str, dict] = {}
    if matrix is None:
        return title, normalized, columns, rows
    matrix = _dict(matrix, "matrix")
    raw_columns = _list(matrix.get("columns"), "matrix.columns")
    if not raw_columns:
        raise ValueError("matrix.columns 不能为空")
    column_keys: set[str] = set()
    for index, column in enumerate(raw_columns):
        if not isinstance(column, (list, tuple)) or len(column) != 2:
            raise ValueError(f"matrix.columns[{index}] 必须是 (key, label)")
        key, label = (_line(column[0], f"matrix.columns[{index}][0]"),
                      _line(column[1], f"matrix.columns[{index}][1]"))
        if key in column_keys:
            raise ValueError(f"matrix 列标识重复：{key}")
        column_keys.add(key)
        columns.append((key, label))
    by_key = {_paper_key(paper): paper for paper in normalized}
    for index, raw in enumerate(_list(matrix.get("rows"), "matrix.rows")):
        row = _dict(raw, f"matrix.rows[{index}]")
        row_id = _line(row.get("id"), f"matrix.rows[{index}].id", empty=True) if row.get("id") is not None else ""
        row_title = _line(row.get("title"), f"matrix.rows[{index}].title")
        key = row_id or row_title
        paper = by_key.get(key)
        if paper is None or paper["title"] != row_title:
            raise ValueError(f"matrix.rows[{index}] 不在项目文献中")
        if key in rows:
            raise ValueError(f"matrix 文献行重复：{key}")
        cells = _dict(row.get("cells", {}), f"matrix.rows[{index}].cells")
        evidence = _dict(row.get("evidence", {}), f"matrix.rows[{index}].evidence")
        cells = {name: _text(value, f"matrix.rows[{index}].cells.{name}", empty=True)
                 for name, value in cells.items() if isinstance(name, str)}
        evidence = {name: _text(value, f"matrix.rows[{index}].evidence.{name}", empty=True)
                    for name, value in evidence.items() if isinstance(name, str)}
        rows[key] = {"cells": cells, "evidence": evidence}
    return title, normalized, columns, rows


def _markdown_cell(text: str) -> str:
    return (text.replace("\\", "\\\\").replace("|", "\\|")
            .replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>"))


def export_literature_outline(title: str, papers: list[dict], *, matrix: dict | None = None) -> bytes:
    """按稳定文献顺序生成 Markdown 大纲，保留对比值与逐字证据。"""
    title, papers, columns, rows = _project_data(title, papers, matrix)
    lines = [f"# {title}", "", "> 文献大纲副本；仅依据所给文献与对比表。", "", "## 文献清单", ""]
    if not papers:
        lines.append("（暂无文献）")
    for index, paper in enumerate(papers, 1):
        metadata = f"（{paper['year']}）" if paper["year"] is not None else ""
        lines.append(f"{index}. **{_markdown_cell(paper['title'])}** {metadata}".rstrip())
        if paper["doi"]:
            lines.append(f"   - DOI：{_markdown_cell(paper['doi'])}")
        if paper["abstract"]:
            lines.append(f"   - 摘要：{_markdown_cell(paper['abstract'])}")
    if columns:
        labels = ["论文", *(label for _key, label in columns)]
        lines.extend(["", "## 跨论文对比", "", "| " + " | ".join(labels) + " |",
                      "| " + " | ".join("---" for _ in labels) + " |"])
        for paper in papers:
            row = rows.get(_paper_key(paper), {"cells": {}})
            values = [paper["title"], *(row["cells"].get(key, "未知") for key, _label in columns)]
            lines.append("| " + " | ".join(_markdown_cell(value) for value in values) + " |")
        lines.extend(["", "## 证据出处", ""])
        for paper in papers:
            row = rows.get(_paper_key(paper), {"evidence": {}})
            quotes = [(label, row["evidence"][key]) for key, label in columns if row["evidence"].get(key)]
            if quotes:
                lines.append(f"### {paper['title']}")
                lines.extend(f"- {label}：{_markdown_cell(quote)}" for label, quote in quotes)
                lines.append("")
    return ("\n".join(lines).rstrip() + "\n").encode("utf-8")


def _json_bytes(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def _xml_bytes(root: ET.Element) -> bytes:
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _zip_bytes(parts: dict[str, bytes]) -> bytes:
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(parts):
            info = zipfile.ZipInfo(name, _FIXED_ZIP_TIME)
            info.create_system = 3
            info.external_attr = 0o600 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, parts[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return stream.getvalue()


def _topic(topic_id: str, title: str, children: list[dict] | None = None) -> dict:
    topic = {"id": topic_id, "class": "topic", "title": title}
    if children:
        topic["children"] = {"attached": children}
    return topic


def export_xmind(title: str, papers: list[dict], *, matrix: dict | None = None) -> bytes:
    """生成 XMind 兼容 ZIP；固定归档时间、键顺序和文献排序。"""
    title, papers, columns, rows = _project_data(title, papers, matrix)
    paper_topics = []
    for index, paper in enumerate(papers, 1):
        fields = []
        row = rows.get(_paper_key(paper), {"cells": {}, "evidence": {}})
        if columns:
            for field_index, (key, label) in enumerate(columns, 1):
                quote = row["evidence"].get(key, "")
                children = [_topic(f"evidence-{index:03d}-{field_index:03d}", f"证据：{quote}")] if quote else None
                fields.append(_topic(
                    f"field-{index:03d}-{field_index:03d}",
                    f"{label}：{row['cells'].get(key, '未知')}", children,
                ))
        else:
            if paper["year"] is not None:
                fields.append(_topic(f"year-{index:03d}", f"年份：{paper['year']}"))
            if paper["doi"]:
                fields.append(_topic(f"doi-{index:03d}", f"DOI：{paper['doi']}"))
            if paper["abstract"]:
                fields.append(_topic(f"abstract-{index:03d}", f"摘要：{paper['abstract']}"))
        paper_topics.append(_topic(f"paper-{index:03d}", paper["title"], fields))
    root = _topic("root", title, [_topic("papers", "项目文献", paper_topics)])
    content = [{"id": "sheet-1", "class": "sheet", "title": title,
                "rootTopic": dict(root, structureClass="org.xmind.ui.map.unbalanced")}]
    metadata = {"creator": {"name": "研伴", "version": "1.0"}, "activeSheetId": "sheet-1"}
    manifest = ET.Element("manifest", {"xmlns": "urn:xmind:xmap:xmlns:manifest:1.0"})
    for name, media_type in (("content.json", "application/json"), ("metadata.json", "application/json")):
        ET.SubElement(manifest, "file-entry", {"full-path": name, "media-type": media_type})
    return _zip_bytes({"content.json": _json_bytes(content), "metadata.json": _json_bytes(metadata),
                       "manifest.xml": _xml_bytes(manifest)})


def _svg_lines(parent: ET.Element, text: str, *, x: int, y: int, line_height: int = 20) -> None:
    node = ET.SubElement(parent, "text", {"x": str(x), "y": str(y), "class": "step-detail"})
    for index, line in enumerate(text.splitlines() or [text]):
        child = ET.SubElement(node, "tspan", {"x": str(x), "dy": "0" if index == 0 else str(line_height)})
        child.text = line


def export_technology_route_svg(title: str, steps: list[str | dict], *, dark: bool = False,
                                width: int = 1200, height: int = 800) -> bytes:
    """生成无外部资源的技术路线 SVG，文字颜色由内联主题样式决定。"""
    title = _line(title, "title")
    steps = _list(steps, "steps")
    if not steps:
        raise ValueError("steps 不能为空")
    if type(width) is not int or not 320 <= width <= 4096:
        raise ValueError("width 必须是 320..4096 的整数")
    if type(height) is not int or not 240 <= height <= 4096:
        raise ValueError("height 必须是 240..4096 的整数")
    if type(dark) is not bool:
        raise TypeError("dark 必须是 bool")
    normalized = []
    for index, step in enumerate(steps):
        if isinstance(step, str):
            normalized.append((_line(step, f"steps[{index}]"), ""))
        elif isinstance(step, dict):
            label = _line(step.get("title"), f"steps[{index}].title")
            detail = _line(step.get("description"), f"steps[{index}].description", empty=True) if step.get("description") is not None else ""
            normalized.append((label, detail))
        else:
            raise TypeError(f"steps[{index}] 必须是 str 或 dict")
    margin, header, footer, gap = 40, 88, 32, 18
    box_height = (height - header - footer - gap * (len(normalized) - 1)) / len(normalized)
    if box_height < 44:
        raise ValueError("视图高度不足以容纳全部技术路线步骤")

    foreground = "#ffffff" if dark else "#111827"
    secondary = "#d1d5db" if dark else "#4b5563"
    background = "#111827" if dark else "#ffffff"
    stroke = "#4b5563" if dark else "#d1d5db"
    root = ET.Element("svg", {"xmlns": _SVG_NS, "width": str(width), "height": str(height),
                              "viewBox": f"0 0 {width} {height}", "role": "img",
                              "aria-labelledby": "route-title route-description"})
    ET.SubElement(root, "title", {"id": "route-title"}).text = title
    ET.SubElement(root, "desc", {"id": "route-description"}).text = "技术路线图"
    style = ET.SubElement(root, "style")
    style.text = (
        f".route-title{{font:700 26px system-ui,sans-serif;fill:{foreground}}}"
        f".step-title{{font:600 18px system-ui,sans-serif;fill:{foreground}}}"
        f".step-detail{{font:14px system-ui,sans-serif;fill:{secondary}}}"
        ".step-number{font:700 15px system-ui,sans-serif;fill:#ffffff;text-anchor:middle}"
        ".connector{stroke:#6b7280;stroke-width:2;fill:none;marker-end:url(#arrow)}"
    )
    defs = ET.SubElement(root, "defs")
    marker = ET.SubElement(defs, "marker", {"id": "arrow", "markerWidth": "8", "markerHeight": "8",
                                            "refX": "7", "refY": "4", "orient": "auto"})
    ET.SubElement(marker, "path", {"d": "M0,0 L8,4 L0,8 Z", "fill": "#6b7280"})
    ET.SubElement(root, "rect", {"width": str(width), "height": str(height), "fill": background})
    ET.SubElement(root, "text", {"x": str(margin), "y": "45", "class": "route-title"}).text = title
    left, box_width = 72, width - 144
    for index, (label, detail) in enumerate(normalized, 1):
        top = header + (index - 1) * (box_height + gap)
        if index > 1:
            previous_bottom = top - gap
            ET.SubElement(root, "path", {"d": f"M{width / 2},{previous_bottom} L{width / 2},{top}",
                                          "class": "connector"})
        ET.SubElement(root, "rect", {"x": str(left), "y": str(top), "width": str(box_width),
                                      "height": str(box_height), "rx": "10", "fill": background,
                                      "stroke": stroke, "stroke-width": "1.5"})
        ET.SubElement(root, "circle", {"cx": str(left + 28), "cy": str(top + 27), "r": "16", "fill": "#2563eb"})
        ET.SubElement(root, "text", {"x": str(left + 28), "y": str(top + 32), "class": "step-number"}).text = str(index)
        ET.SubElement(root, "text", {"x": str(left + 58), "y": str(top + 33), "class": "step-title"}).text = label
        if detail:
            _svg_lines(root, detail, x=left + 58, y=top + 57)
    return _xml_bytes(root)


def _split_table_row(line: str) -> list[str]:
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


def _is_table_separator(line: str) -> bool:
    cells = _split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def _markdown_blocks(body: str) -> list[dict]:
    lines = body.splitlines()
    blocks: list[dict] = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        heading = re.fullmatch(r"(#{1,6})\s+(.+?)\s*", line)
        if heading:
            blocks.append({"type": "heading", "level": len(heading.group(1)), "text": heading.group(2)})
            index += 1
            continue
        if "|" in line and index + 1 < len(lines) and _is_table_separator(lines[index + 1]):
            headers = _split_table_row(line)
            rows = []
            index += 2
            while index < len(lines) and lines[index].strip() and "|" in lines[index]:
                rows.append(_split_table_row(lines[index]))
                index += 1
            blocks.append({"type": "table", "headers": headers, "rows": rows})
            continue
        bullet = re.fullmatch(r"[-*+]\s+(.+)", line)
        paragraph = []
        while index < len(lines) and lines[index].strip():
            current = lines[index].strip()
            if paragraph and (re.match(r"#{1,6}\s+", current) or re.match(r"[-*+]\s+", current)):
                break
            paragraph.append(bullet.group(1) if bullet and not paragraph else current)
            index += 1
        blocks.append({"type": "paragraph", "text": " ".join(paragraph)})
    return blocks


def _report_blocks(report: Any) -> tuple[str, list[dict]]:
    report = _dict(report, "report")
    title = _line(report.get("title"), "report.title")
    if "blocks" in report:
        raw_blocks = _list(report["blocks"], "report.blocks")
        if not raw_blocks:
            raise ValueError("report.blocks 不能为空")
    else:
        body = _text(report.get("body"), "report.body")
        raw_blocks = _markdown_blocks(body)
        if not raw_blocks:
            raise ValueError("report.body 没有可导出内容")
    blocks = []
    for index, raw in enumerate(raw_blocks):
        block = _dict(raw, f"report.blocks[{index}]")
        kind = block.get("type")
        if kind == "heading":
            level = block.get("level", 1)
            if type(level) is not int or not 1 <= level <= 6:
                raise ValueError(f"report.blocks[{index}].level 必须是 1..6")
            blocks.append({"type": kind, "level": level, "text": _line(block.get("text"), f"report.blocks[{index}].text")})
        elif kind == "paragraph":
            blocks.append({"type": kind, "text": _text(block.get("text"), f"report.blocks[{index}].text")})
        elif kind == "table":
            headers = _list(block.get("headers"), f"report.blocks[{index}].headers")
            if not headers:
                raise ValueError(f"report.blocks[{index}].headers 不能为空")
            headers = [_line(value, f"report.blocks[{index}].headers") for value in headers]
            raw_rows = _list(block.get("rows"), f"report.blocks[{index}].rows")
            rows = []
            for row_index, raw_row in enumerate(raw_rows):
                row = _list(raw_row, f"report.blocks[{index}].rows[{row_index}]")
                if len(row) != len(headers):
                    raise ValueError(f"report.blocks[{index}].rows[{row_index}] 列数与表头不一致")
                rows.append([_text(value, f"report.blocks[{index}].rows[{row_index}]", empty=True) for value in row])
            blocks.append({"type": kind, "headers": headers, "rows": rows})
        else:
            raise ValueError(f"report.blocks[{index}].type 不支持 {kind!r}")
    return title, blocks


def _python_docx(title: str, blocks: list[dict], copy_note: str) -> bytes:
    from datetime import datetime, timezone
    from docx import Document

    document = Document()
    props = document.core_properties
    props.title = title
    props.subject = _COPY_NOTE
    props.author = "研伴"
    props.created = props.modified = datetime(1980, 1, 1, tzinfo=timezone.utc)
    document.add_paragraph(title, style="Title")
    document.add_paragraph(copy_note, style="Subtitle")
    for block in blocks:
        if block["type"] == "heading":
            document.add_heading(block["text"], level=block["level"])
        elif block["type"] == "paragraph":
            document.add_paragraph(block["text"])
        else:
            table = document.add_table(rows=1, cols=len(block["headers"]))
            table.style = "Table Grid"
            for cell, value in zip(table.rows[0].cells, block["headers"]):
                cell.text = value
            for values in block["rows"]:
                for cell, value in zip(table.add_row().cells, values):
                    cell.text = value
    stream = io.BytesIO()
    document.save(stream)
    return stream.getvalue()


def _w_paragraph(text: str, style: str | None = None) -> ET.Element:
    paragraph = ET.Element("w:p")
    if style:
        properties = ET.SubElement(paragraph, "w:pPr")
        ET.SubElement(properties, "w:pStyle", {"w:val": style})
    for index, line in enumerate(text.splitlines() or [text]):
        if index:
            ET.SubElement(ET.SubElement(paragraph, "w:r"), "w:br")
        run = ET.SubElement(paragraph, "w:r")
        node = ET.SubElement(run, "w:t", {"{http://www.w3.org/XML/1998/namespace}space": "preserve"})
        node.text = line
    return paragraph


def _w_table(headers: list[str], rows: list[list[str]]) -> ET.Element:
    table = ET.Element("w:tbl")
    properties = ET.SubElement(table, "w:tblPr")
    ET.SubElement(properties, "w:tblStyle", {"w:val": "TableGrid"})
    grid = ET.SubElement(table, "w:tblGrid")
    cell_width = 8640 // len(headers)
    for _ in headers:
        ET.SubElement(grid, "w:gridCol", {"w:w": str(cell_width)})
    for row_index, values in enumerate([headers, *rows]):
        row = ET.SubElement(table, "w:tr")
        if row_index == 0:
            row_properties = ET.SubElement(row, "w:trPr")
            ET.SubElement(row_properties, "w:tblHeader")
        for value in values:
            cell = ET.SubElement(row, "w:tc")
            cell_properties = ET.SubElement(cell, "w:tcPr")
            ET.SubElement(cell_properties, "w:tcW", {"w:w": str(cell_width), "w:type": "dxa"})
            cell.append(_w_paragraph(value))
    return table


def _stdlib_docx(title: str, blocks: list[dict], copy_note: str) -> bytes:
    content_types = ET.Element("Types", {"xmlns": _CT_NS})
    ET.SubElement(content_types, "Default", {"Extension": "rels", "ContentType": "application/vnd.openxmlformats-package.relationships+xml"})
    ET.SubElement(content_types, "Default", {"Extension": "xml", "ContentType": "application/xml"})
    for part, content_type in (
        ("/word/document.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"),
        ("/word/styles.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"),
        ("/docProps/core.xml", "application/vnd.openxmlformats-package.core-properties+xml"),
        ("/docProps/app.xml", "application/vnd.openxmlformats-officedocument.extended-properties+xml"),
    ):
        ET.SubElement(content_types, "Override", {"PartName": part, "ContentType": content_type})
    root_rels = ET.Element("Relationships", {"xmlns": _REL_NS})
    for rel_id, rel_type, target in (
        ("rId1", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument", "word/document.xml"),
        ("rId2", "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml"),
        ("rId3", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties", "docProps/app.xml"),
    ):
        ET.SubElement(root_rels, "Relationship", {"Id": rel_id, "Type": rel_type, "Target": target})
    document_rels = ET.Element("Relationships", {"xmlns": _REL_NS})
    ET.SubElement(document_rels, "Relationship", {"Id": "rId1",
                "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles",
                "Target": "styles.xml"})
    document = ET.Element("w:document", {"xmlns:w": _W_NS})
    body = ET.SubElement(document, "w:body")
    body.append(_w_paragraph(title, "Title"))
    body.append(_w_paragraph(copy_note, "Subtitle"))
    for block in blocks:
        if block["type"] == "heading":
            body.append(_w_paragraph(block["text"], f"Heading{block['level']}"))
        elif block["type"] == "paragraph":
            body.append(_w_paragraph(block["text"]))
        else:
            body.append(_w_table(block["headers"], block["rows"]))
    section = ET.SubElement(body, "w:sectPr")
    ET.SubElement(section, "w:pgSz", {"w:w": "12240", "w:h": "15840"})
    ET.SubElement(section, "w:pgMar", {"w:top": "1440", "w:right": "1440", "w:bottom": "1440", "w:left": "1440"})

    styles = ET.Element("w:styles", {"xmlns:w": _W_NS})
    defaults = ET.SubElement(styles, "w:docDefaults")
    run_defaults = ET.SubElement(ET.SubElement(defaults, "w:rPrDefault"), "w:rPr")
    ET.SubElement(run_defaults, "w:rFonts", {"w:ascii": "Calibri", "w:hAnsi": "Calibri", "w:eastAsia": "等线"})
    ET.SubElement(run_defaults, "w:sz", {"w:val": "22"})
    normal = ET.SubElement(styles, "w:style", {"w:type": "paragraph", "w:default": "1", "w:styleId": "Normal"})
    ET.SubElement(normal, "w:name", {"w:val": "Normal"})
    style_specs = [("Title", "Title", 36, "111827"), ("Subtitle", "Subtitle", 24, "4B5563")]
    style_specs += [(f"Heading{level}", f"heading {level}", max(22, 32 - level * 2), "2563EB")
                    for level in range(1, 7)]
    for style_id, name, size, color in style_specs:
        style = ET.SubElement(styles, "w:style", {"w:type": "paragraph", "w:styleId": style_id})
        ET.SubElement(style, "w:name", {"w:val": name})
        ET.SubElement(style, "w:basedOn", {"w:val": "Normal"})
        properties = ET.SubElement(style, "w:pPr")
        ET.SubElement(properties, "w:keepNext")
        if style_id.startswith("Heading"):
            ET.SubElement(properties, "w:outlineLvl", {"w:val": str(int(style_id[-1]) - 1)})
        run = ET.SubElement(style, "w:rPr")
        if style_id != "Subtitle":
            ET.SubElement(run, "w:b")
        ET.SubElement(run, "w:color", {"w:val": color})
        ET.SubElement(run, "w:sz", {"w:val": str(size)})
    table_style = ET.SubElement(styles, "w:style", {"w:type": "table", "w:styleId": "TableGrid"})
    ET.SubElement(table_style, "w:name", {"w:val": "Table Grid"})
    borders = ET.SubElement(ET.SubElement(table_style, "w:tblPr"), "w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        ET.SubElement(borders, f"w:{edge}", {"w:val": "single", "w:sz": "4", "w:color": "D1D5DB"})

    core = ET.Element("cp:coreProperties", {
        "xmlns:cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
        "xmlns:dc": "http://purl.org/dc/elements/1.1/",
        "xmlns:dcterms": "http://purl.org/dc/terms/", "xmlns:xsi": "http://www.w3.org/2001/XMLSchema-instance",
    })
    ET.SubElement(core, "dc:title").text = title
    ET.SubElement(core, "dc:creator").text = "研伴"
    ET.SubElement(core, "dc:subject").text = _COPY_NOTE
    ET.SubElement(core, "dcterms:created", {"xsi:type": "dcterms:W3CDTF"}).text = "1980-01-01T00:00:00Z"
    ET.SubElement(core, "dcterms:modified", {"xsi:type": "dcterms:W3CDTF"}).text = "1980-01-01T00:00:00Z"
    app = ET.Element("Properties", {"xmlns": "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"})
    ET.SubElement(app, "Application").text = "研伴导出核心"
    return _zip_bytes({
        "[Content_Types].xml": _xml_bytes(content_types), "_rels/.rels": _xml_bytes(root_rels),
        "word/document.xml": _xml_bytes(document), "word/_rels/document.xml.rels": _xml_bytes(document_rels),
        "word/styles.xml": _xml_bytes(styles), "docProps/core.xml": _xml_bytes(core), "docProps/app.xml": _xml_bytes(app),
    })


def export_report_docx(report: dict, *, copy_note: str = _COPY_NOTE) -> bytes:
    """导出报告副本；优先 python-docx，未安装时生成最小合法 OOXML。"""
    title, blocks = _report_blocks(report)
    copy_note = _line(copy_note, "copy_note")
    try:
        return _python_docx(title, blocks, copy_note)
    except ModuleNotFoundError as exc:
        if exc.name != "docx":
            raise
        return _stdlib_docx(title, blocks, copy_note)


def _replay(ledger: dict | None) -> tuple[list[dict], dict, str, str | None]:
    if ledger is None:
        return [], {}, "", None
    ledger = _dict(ledger, "ledger")
    if type(ledger.get("version")) is not int or ledger["version"] != 1:
        raise ValueError("ledger.version 必须是 1")
    history = _list(ledger.get("history"), "ledger.history")
    recorded_content = _text(ledger.get("content"), "ledger.content", empty=True)
    states: dict[str, dict] = {}
    content = ""
    active: str | None = None
    for index, raw in enumerate(history):
        event = _dict(raw, f"ledger.history[{index}]")
        if type(event.get("seq")) is not int or event["seq"] != index + 1:
            raise ValueError("ledger.history 的 seq 必须从 1 连续递增")
        kind = _line(event.get("type"), f"ledger.history[{index}].type")
        suggestion_id = _line(event.get("suggestion_id"), f"ledger.history[{index}].suggestion_id")
        if kind == "create":
            if suggestion_id in states:
                raise ValueError(f"建议已存在：{suggestion_id}")
            if active is not None:
                raise ValueError("已有 accepted 建议，不能创建重叠修改")
            target = _line(event.get("target"), "event.target")
            before = _text(event.get("before"), "event.before", empty=True)
            after = _text(event.get("after"), "event.after")
            _line(event.get("reason", ""), "event.reason", empty=True)
            _line(event.get("actor", ""), "event.actor", empty=True)
            if states and before != content:
                raise ValueError("建议原稿与当前内容不一致")
            if not states:
                content = before
            if before == after:
                raise ValueError("建议前后内容不能相同")
            states[suggestion_id] = {"status": "pending", "before": before, "after": after}
        elif kind in ("review", "rollback"):
            state = states.get(suggestion_id)
            if state is None:
                raise ValueError(f"建议不存在：{suggestion_id}")
            if kind == "review":
                if state["status"] != "pending":
                    raise ValueError("建议不是 pending 状态")
                decision = event.get("decision")
                if decision not in ("accept", "reject"):
                    raise ValueError("decision 只支持 accept / reject")
                _line(event.get("reviewer", ""), "event.reviewer", empty=True)
                _text(event.get("comment", ""), "event.comment", empty=True)
                if decision == "accept":
                    if active is not None:
                        raise ValueError("已有 accepted 建议，不能重叠采纳")
                    content = state["after"]
                    active = suggestion_id
                    state["status"] = "accepted"
                else:
                    state["status"] = "rejected"
            else:
                if state["status"] != "accepted":
                    raise ValueError(f"只能回退 accepted 建议（当前 {state['status']}）")
                if active != suggestion_id or content != state["after"]:
                    raise ValueError("回退与当前采纳状态不一致")
                content = state["before"]
                active = None
                state["status"] = "rolled_back"
                _line(event.get("actor", ""), "event.actor", empty=True)
        else:
            raise ValueError(f"未知历史事件：{kind}")
    if recorded_content != content:
        raise ValueError("ledger.content 与历史重放结果不一致")
    return copy.deepcopy(history), states, content, active


def _state(history: list[dict], event: dict, content: str) -> dict:
    return {"version": 1, "history": [*history, event], "content": content}


def create_suggestion(ledger: dict | None = None, *, suggestion_id: str, target: str,
                      before: str, after: str, reason: str = "", actor: str = "") -> dict:
    """创建建议；已有账本时 before 必须逐字等于当前内容。"""
    history, states, content, active = _replay(ledger)
    suggestion_id = _line(suggestion_id, "suggestion_id")
    target = _line(target, "target")
    before = _text(before, "before", empty=True)
    after = _text(after, "after")
    reason = _line(reason, "reason", empty=True)
    actor = _line(actor, "actor", empty=True)
    if suggestion_id in states:
        raise ValueError(f"建议已存在：{suggestion_id}")
    if active is not None:
        raise ValueError("已有 accepted 建议，不能创建重叠修改")
    if history and before != content:
        raise ValueError("建议原稿与当前内容不一致")
    if before == after:
        raise ValueError("建议前后内容不能相同")
    event = {"seq": len(history) + 1, "type": "create", "suggestion_id": suggestion_id,
             "target": target, "before": before, "after": after, "reason": reason, "actor": actor}
    return _state(history, event, before)


def review_suggestion(ledger: dict, suggestion_id: str, decision: str, *,
                      reviewer: str = "", comment: str = "") -> dict:
    """审核 pending 建议；accept 应用 after，reject 保持当前内容。"""
    history, states, content, active = _replay(ledger)
    suggestion_id = _line(suggestion_id, "suggestion_id")
    if decision not in ("accept", "reject"):
        raise ValueError("decision 只支持 accept / reject")
    reviewer = _line(reviewer, "reviewer", empty=True)
    comment = _text(comment, "comment", empty=True)
    state = states.get(suggestion_id)
    if state is None:
        raise ValueError(f"建议不存在：{suggestion_id}")
    if state["status"] != "pending":
        raise ValueError("建议不是 pending 状态")
    if decision == "accept":
        if active is not None:
            raise ValueError("已有 accepted 建议，不能重叠采纳")
        content = state["after"]
    event = {"seq": len(history) + 1, "type": "review", "suggestion_id": suggestion_id,
             "decision": decision, "reviewer": reviewer, "comment": comment}
    return _state(history, event, content)


def rollback_suggestion(ledger: dict, suggestion_id: str, *, actor: str = "") -> dict:
    """回退已采纳建议，恢复 before；只追加事件，不删除审核历史。"""
    history, states, content, active = _replay(ledger)
    suggestion_id = _line(suggestion_id, "suggestion_id")
    actor = _line(actor, "actor", empty=True)
    state = states.get(suggestion_id)
    if state is None:
        raise ValueError(f"建议不存在：{suggestion_id}")
    if state["status"] != "accepted":
        raise ValueError(f"只能回退 accepted 建议（当前 {state['status']}）")
    if active != suggestion_id or content != state["after"]:
        raise ValueError("回退与当前采纳状态不一致")
    event = {"seq": len(history) + 1, "type": "rollback", "suggestion_id": suggestion_id, "actor": actor}
    return _state(history, event, state["before"])


_LATEX_TEMPLATES = {
    "article": {"bibliographystyle": "plain", "label": "通用 article"},
    "ieee": {"bibliographystyle": "ieeetr", "label": "IEEE 引用样式"},
    "acm": {"bibliographystyle": "abbrv", "label": "ACM 引用样式"},
    "elsevier": {"bibliographystyle": "unsrt", "label": "Elsevier 引用样式"},
}
_LATEX_MAP = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}", "<": r"\textless{}", ">": r"\textgreater{}",
}
_LATEX_RE = re.compile("|".join(re.escape(key) for key in sorted(_LATEX_MAP, key=len, reverse=True)))
_CITE_TOKEN_RE = re.compile(r"\[([A-Za-z0-9_-]+)\](?!\()")


def _latex_escape(text: str) -> str:
    return _LATEX_RE.sub(lambda match: _LATEX_MAP[match.group(0)], text)


def _latex_text(text: str, keys: set[str]) -> str:
    parts: list[str] = []
    last = 0
    for match in _CITE_TOKEN_RE.finditer(text):
        parts.append(_latex_escape(text[last:match.start()]))
        token = match.group(1)
        parts.append(r"\cite{" + token + "}" if token in keys else _latex_escape(match.group(0)))
        last = match.end()
    parts.append(_latex_escape(text[last:]))
    return "".join(parts)


def _latex_papers(papers: Any) -> list[dict]:
    normalized: list[dict] = []
    seen: set[str] = set()
    for index, raw in enumerate(_list(papers, "papers")):
        paper = _dict(raw, f"papers[{index}]")
        pid = _line(paper.get("id"), f"papers[{index}].id")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", pid):
            raise ValueError(f"papers[{index}].id 只能包含字母、数字、下划线或连字符")
        if pid in seen:
            raise ValueError(f"论文标识重复：{pid}")
        seen.add(pid)
        title = _line(paper.get("title"), f"papers[{index}].title")
        year = paper.get("year")
        if year is not None and (type(year) is not int or year < 0):
            raise ValueError(f"papers[{index}].year 必须是非负整数")
        raw_authors = paper.get("authors")
        if raw_authors is None:
            authors = ""
        elif isinstance(raw_authors, str):
            authors = _line(raw_authors, f"papers[{index}].authors", empty=True)
        elif isinstance(raw_authors, list):
            authors = " and ".join(_line(author, f"papers[{index}].authors") for author in raw_authors)
        else:
            raise TypeError(f"papers[{index}].authors 必须是 str 或 list[str]")
        normalized.append({
            "id": pid, "title": title, "year": year, "authors": authors,
            "venue": _line(paper.get("venue"), f"papers[{index}].venue", empty=True) if paper.get("venue") is not None else "",
            "doi": _line(paper.get("doi"), f"papers[{index}].doi", empty=True) if paper.get("doi") is not None else "",
            "url": _line(paper.get("url"), f"papers[{index}].url", empty=True) if paper.get("url") is not None else "",
        })
    normalized.sort(key=lambda item: item["id"])
    return normalized


def _bib_entry(paper: dict) -> str:
    fields = [("title", paper["title"])]
    if paper["authors"]:
        fields.append(("author", paper["authors"]))
    if paper["year"] is not None:
        fields.append(("year", str(paper["year"])))
    if paper["venue"]:
        fields.append(("journal", paper["venue"]))
    if paper["doi"]:
        fields.append(("doi", paper["doi"]))
    if paper["url"]:
        fields.append(("url", paper["url"]))
    body = ",\n".join(f"  {name} = {{{_latex_escape(value)}}}" for name, value in fields)
    return f"@article{{{paper['id']},\n{body}\n}}"


def export_latex_bundle(report: dict, papers: list[dict], *, template: str = "article") -> bytes:
    """导出确定性 LaTeX+BibTeX 源码包；不包含编译 PDF，不访问网络。"""
    title, blocks = _report_blocks(report)
    if template not in _LATEX_TEMPLATES:
        raise ValueError(f"template 只支持 {', '.join(sorted(_LATEX_TEMPLATES))}")
    normalized = _latex_papers(papers)
    keys = {paper["id"] for paper in normalized}
    preset = _LATEX_TEMPLATES[template]
    tex = [
        r"\documentclass{article}",
        r"\usepackage{ctex}",
        r"\usepackage{hyperref}",
        r"\usepackage{booktabs}",
        r"\begin{document}",
        r"\title{" + _latex_escape(title) + "}",
        r"\author{研伴}",
        r"\date{}",
        r"\maketitle",
    ]
    for block in blocks:
        if block["type"] == "heading":
            command = {1: "section", 2: "subsection", 3: "subsubsection"}.get(block["level"], "paragraph")
            tex.append(f"\\{command}{{{_latex_escape(block['text'])}}}")
        elif block["type"] == "paragraph":
            tex.append(_latex_text(block["text"], keys))
            tex.append("")
        else:
            columns = len(block["headers"])
            tex.append(r"\begin{tabular}{" + "l" * columns + "}")
            tex.append(r"\hline")
            tex.append(" & ".join(_latex_escape(cell) for cell in block["headers"]) + r" \\")
            tex.append(r"\hline")
            for row in block["rows"]:
                tex.append(" & ".join(_latex_escape(cell) for cell in row) + r" \\")
            tex.append(r"\hline")
            tex.append(r"\end{tabular}")
            tex.append("")
    tex.extend([
        r"\bibliographystyle{" + preset["bibliographystyle"] + "}",
        r"\bibliography{references}",
        r"\end{document}",
    ])
    readme = "\n".join([
        f"# {title}",
        "",
        "这是研伴导出的 LaTeX 源码包，不是已编译 PDF。",
        f"模板预设：{preset['label']}（documentclass=article，bibliographystyle={preset['bibliographystyle']}）。",
        "编译示例：`xelatex main && bibtex main && xelatex main && xelatex main`。",
        "中文依赖 ctex；若期刊要求专用 documentclass，请在安装对应模板后自行替换。",
        "引用键来自项目论文 id；未匹配到项目论文的方括号标记会按原文保留。",
        "",
    ])
    parts = {
        "main.tex": ("\n".join(tex) + "\n").encode("utf-8"),
        "references.bib": ("\n\n".join(_bib_entry(paper) for paper in normalized) + "\n").encode("utf-8"),
        "README.md": readme.encode("utf-8"),
        "template.json": (json.dumps({
            "template": template, "label": preset["label"], "documentclass": "article",
            "bibliographystyle": preset["bibliographystyle"], "compiler": "xelatex",
            "compiled_pdf_included": False,
        }, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"),
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(parts):
            info = zipfile.ZipInfo(name, date_time=_FIXED_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, parts[name])
    return buffer.getvalue()
