"""B2 开放文献库：项目术语、确定性 ZIP 与纯函数 MCP/A2A 契约。

ZIP 是项目文献快照，不是数据库备份：只恢复 papers、reader 行、术语和 PDF，
项目、对话、事件、订阅与知识库笔记均保留。导入先完整校验，最后才事务写入。
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import os
import re
import stat
import tempfile
import zipfile
import zlib
from pathlib import Path
from typing import Any

from companion import db, knowledge
from companion.memory import project_memory
from companion.paper import downloader

SCHEMA_VERSION = 1
MAX_ZIP_BYTES = 128 * 1024 * 1024
MAX_UNCOMPRESSED_BYTES = 512 * 1024 * 1024
_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_RESERVED_IDS = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}
_PAPER_COLUMNS = ("id", "project_id", "status", "user_feedback", "relevance", "difficulty", "created_at")
_REQUIRED_FILES = {
    "manifest.json", "paper.json", "annotations.json", "translations/zh.json",
    "terms.json", "notes.md",
}


def _id(value: Any, label: str = "id") -> str:
    if (not isinstance(value, str) or not _ID.fullmatch(value)
            or value.casefold() in _RESERVED_IDS):
        raise ValueError(f"危险的 {label}: {value!r}")
    return value


def _project(project_id: str) -> None:
    _id(project_id, "project_id")
    if project_memory.get_project(project_id) is None:
        raise ValueError(f"项目不存在: {project_id}")


def _text(value: Any, label: str, *, empty: bool = True) -> str:
    if not isinstance(value, str) or (not empty and not value.strip()):
        raise ValueError(f"{label} 必须是{'非空' if not empty else ''}字符串")
    return value


def _integer(value: Any, label: str, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{label} 必须是 >= {minimum} 的整数")
    return value


def _number(value: Any, label: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{label} 必须是有限数字或 null")
    return value


def _json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def _json_object(body: bytes, label: str) -> dict:
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError(f"{label} 含重复 JSON 字段 {key!r}")
            out[key] = value
        return out

    def constant(value):
        raise ValueError(f"{label} 含非法 JSON 数值 {value}")

    try:
        value = json.loads(body.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise ValueError(f"{label} 不是合法 JSON") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{label} 必须是 JSON object")
    return value


def _term(row) -> dict:
    item = dict(row)
    item["paper_id"] = item["paper_id"] or None
    return item


def upsert_term(project_id: str, term: str, translation: str = "", definition: str = "",
                source: str = "user", paper_id: str | None = None) -> dict:
    """新增/更新术语。公开写入只接受用户来源，杜绝伪造万方/知网等出处。"""
    _project(project_id)
    term = _text(term, "term").strip()
    if not term:
        raise ValueError("term 必填")
    if source != "user":
        raise ValueError("来源不可伪造，仅支持 source='user'")
    pid = "" if paper_id is None else _id(paper_id, "paper_id")
    if pid and _paper_row(project_id, pid) is None:
        raise ValueError(f"术语 paper_id 不在当前项目: {pid}")
    values = ("" if translation is None else _text(translation, "translation"),
              "" if definition is None else _text(definition, "definition"))
    conn = db.get_conn()
    now = db.utcnow()
    with conn:
        conn.execute(
            "INSERT INTO library_terms (project_id,term,translation,definition,source,paper_id,created_at,updated_at) "
            "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(project_id,term,paper_id) DO UPDATE SET "
            "translation=excluded.translation,definition=excluded.definition,source=excluded.source,"
            "updated_at=excluded.updated_at WHERE library_terms.translation!=excluded.translation "
            "OR library_terms.definition!=excluded.definition OR library_terms.source!=excluded.source",
            (project_id, term, *values, source, pid, now, now),
        )
        row = conn.execute(
            "SELECT * FROM library_terms WHERE project_id=? AND term=? AND paper_id=?",
            (project_id, term, pid),
        ).fetchone()
    return _term(row)


def list_terms(project_id: str) -> list[dict]:
    _project(project_id)
    return [_term(r) for r in db.get_conn().execute(
        "SELECT * FROM library_terms WHERE project_id=? ORDER BY id", (project_id,))]


def search_terms(project_id: str, query: str, limit: int = 10) -> list[dict]:
    _project(project_id)
    needle = _text(query, "query").strip().casefold()
    if not needle:
        return []
    limit = max(1, min(_integer(limit, "limit", 1), 100))
    fields = ("term", "translation", "definition")
    hits = [t for t in list_terms(project_id)
            if any(needle in str(t[field]).casefold() for field in fields)]
    return hits[:limit]


def _paper(row) -> dict:
    paper = json.loads(row["paper_json"])
    if not isinstance(paper, dict):
        raise ValueError("paper_json 必须是 object")
    paper.update({key: row[key] for key in _PAPER_COLUMNS})
    return paper


def _paper_row(project_id: str, paper_id: str):
    _id(paper_id, "paper_id")
    return db.get_conn().execute(
        "SELECT * FROM papers WHERE project_id=? AND id=?", (project_id, paper_id)).fetchone()


def library_annotations(project_id: str, paper_id: str | None = None) -> list[dict]:
    _project(project_id)
    sql = "SELECT * FROM reader_annotations WHERE project_id=?"
    args: list[Any] = [project_id]
    if paper_id is not None:
        sql += " AND filename=?"
        args.append(f"{_id(paper_id, 'paper_id')}.pdf")
    rows = db.get_conn().execute(sql + " ORDER BY id", args).fetchall()
    out = []
    for row in rows:
        item = dict(row)
        item["paper_id"] = item["filename"].removesuffix(".pdf")
        out.append(item)
    return out


def _translations(project_id: str, paper_id: str | None = None) -> list[dict]:
    sql = "SELECT * FROM reader_translations WHERE project_id=?"
    args: list[Any] = [project_id]
    if paper_id is not None:
        sql += " AND filename=?"
        args.append(f"{paper_id}.pdf")
    return [dict(r) for r in db.get_conn().execute(
        sql + " ORDER BY filename,block_id,sentence_idx,lang", args)]


def library_get(project_id: str, paper_id: str) -> dict | None:
    _project(project_id)
    row = _paper_row(project_id, paper_id)
    if row is None:
        return None
    paper = _paper(row)
    paper["annotations"] = library_annotations(project_id, paper_id)
    paper["translations"] = _translations(project_id, paper_id)
    paper["terms"] = [t for t in list_terms(project_id) if t["paper_id"] in (None, paper_id)]
    return paper


def _snippet(text: str, needle: str) -> str:
    pos = text.casefold().find(needle)
    start = max(0, pos - 60)
    end = min(len(text), pos + len(needle) + 100)
    return ("…" if start else "") + text[start:end] + ("…" if end < len(text) else "")


def library_search(project_id: str, query: str, limit: int = 10) -> list[dict]:
    """离线子串检索；每项明确标注 paper / annotation / term 证据类型。"""
    _project(project_id)
    needle = _text(query, "query").strip().casefold()
    if not needle:
        return []
    limit = max(1, min(_integer(limit, "limit", 1), 100))
    hits: list[tuple[tuple, dict]] = []
    for row in db.get_conn().execute("SELECT * FROM papers WHERE project_id=? ORDER BY rowid", (project_id,)):
        paper = _paper(row)
        pid = _id(paper["id"], "paper_id")
        for field in ("title", "abstract"):
            text = str(paper.get(field) or "")
            if needle in text.casefold():
                hits.append(((0, pid, field), {
                    "paper_id": pid, "evidence_type": "paper", "field": field,
                    "evidence": _snippet(text, needle), "title": paper.get("title", ""),
                }))
                break
    for ann in library_annotations(project_id):
        if needle in ann["note"].casefold():
            hits.append(((1, ann["paper_id"], ann["id"]), {
                "paper_id": ann["paper_id"], "evidence_type": "annotation",
                "annotation_id": ann["id"], "evidence": _snippet(ann["note"], needle),
            }))
    for term in list_terms(project_id):
        text = " ".join(str(term[k] or "") for k in ("term", "translation", "definition"))
        if needle in text.casefold():
            hits.append(((2, term["paper_id"] or "", term["id"]), {
                "paper_id": term["paper_id"], "evidence_type": "term", "term": term,
                "evidence": _snippet(text, needle),
            }))
    return [hit for _, hit in sorted(hits, key=lambda item: item[0])[:limit]]


LIBRARY_TOOLS: list[dict[str, Any]] = [
    {
        "name": "library.search",
        "description": "检索项目论文标题/摘要、批注和术语，返回带证据类型的离线结果。",
        "inputSchema": {
            "type": "object", "additionalProperties": False,
            "properties": {"project_id": {"type": "string"}, "query": {"type": "string"},
                           "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10}},
            "required": ["project_id", "query"],
        },
        "endpoint_function": library_search,
    },
    {
        "name": "library.get",
        "description": "读取项目内单篇论文及关联批注、翻译和术语。",
        "inputSchema": {
            "type": "object", "additionalProperties": False,
            "properties": {"project_id": {"type": "string"}, "paper_id": {"type": "string"}},
            "required": ["project_id", "paper_id"],
        },
        "endpoint_function": library_get,
    },
    {
        "name": "library.annotations",
        "description": "读取项目全部或单篇论文的结构化批注。",
        "inputSchema": {
            "type": "object", "additionalProperties": False,
            "properties": {"project_id": {"type": "string"}, "paper_id": {"type": "string"}},
            "required": ["project_id"],
        },
        "endpoint_function": library_annotations,
    },
]


def _notes(project_id: str) -> bytes:
    vault = knowledge.KB_ROOT / project_id
    sections = []
    for path in sorted(vault.glob("*.md")) if vault.exists() else []:
        body = knowledge.strip_front(path.read_text(encoding="utf-8"))[0]
        sections.append(f"## {path.stem}\n\n{body.rstrip()}\n")
    return ("# Project memories\n\n" + "\n".join(sections)).encode("utf-8")


def _fingerprint(project_id: str, files: list[dict]) -> str:
    payload = {"project_id": project_id, "files": [
        {"path": f["path"], "sha256": f["sha256"], "bytes": f["bytes"]} for f in files]}
    return hashlib.sha256(_json_bytes(payload)).hexdigest()


def _pdf(body: bytes, label: str) -> None:
    if not body.startswith(b"%PDF-"):
        raise ValueError(f"{label} 不是 PDF")
    import pymupdf
    try:
        doc = pymupdf.open(stream=body, filetype="pdf")
        try:
            if doc.needs_pass or doc.page_count < 1:
                raise ValueError(f"{label} 不是可读取 PDF")
        finally:
            doc.close()
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"{label} 不是可读取 PDF") from exc


def export_library(project_id: str) -> bytes:
    """导出确定性开放格式 ZIP；已缓存全文随包带走，未缓存论文保留元数据。"""
    _project(project_id)
    conn = db.get_conn()
    files: dict[str, bytes] = {}
    papers = []
    paper_ids = set()
    seen_ids = set()
    for row in conn.execute("SELECT * FROM papers WHERE project_id=? ORDER BY rowid", (project_id,)):
        pid = _id(row["id"], "paper id")
        if pid.casefold() in seen_ids:
            raise ValueError(f"重复 paper id: {pid}")
        seen_ids.add(pid.casefold())
        paper_ids.add(pid)
        paper = _paper(row)
        blob = json.loads(row["paper_json"])
        if blob.get("id", pid) != pid or blob.get("project_id", project_id) != project_id:
            raise ValueError("论文 paper_json 的 id/project_id 不一致")
        if paper.get("project_id") != project_id:
            raise ValueError("论文 project_id 与项目不一致")
        blob = json.loads(row["paper_json"])
        paper["paper_json"] = blob
        path = downloader.PDF_DIR / project_id / f"{pid}.pdf"
        if path.is_file():
            body = path.read_bytes()
            _pdf(body, f"source/{pid}.pdf")
            files[f"source/{pid}.pdf"] = body
            paper["source_pdf_sha256"] = hashlib.sha256(body).hexdigest()
        else:
            paper["source_pdf_sha256"] = None
        papers.append(paper)
    annotations = [dict(r) for r in conn.execute(
        "SELECT * FROM reader_annotations WHERE project_id=? ORDER BY id", (project_id,))]
    translations = _translations(project_id)
    filenames = {f"{pid}.pdf" for pid in paper_ids}
    if any(row["filename"] not in filenames for row in annotations + translations):
        raise ValueError("reader 行 filename 不对应包内论文")
    terms = list_terms(project_id)
    if any(term["paper_id"] and _id(term["paper_id"], "paper_id") not in paper_ids for term in terms):
        raise ValueError("术语 paper_id 不在包内")
    files["paper.json"] = _json_bytes({"project_id": project_id, "papers": papers})
    files["annotations.json"] = _json_bytes({"project_id": project_id, "annotations": annotations})
    languages = {"zh"} | {row["lang"] for row in translations}
    for lang in sorted(languages):
        _id(lang, "language")
        files[f"translations/{lang}.json"] = _json_bytes({
            "project_id": project_id, "lang": lang,
            "translations": [row for row in translations if row["lang"] == lang],
        })
    files["terms.json"] = _json_bytes({"project_id": project_id, "terms": terms})
    files["notes.md"] = _notes(project_id)
    metadata = [{"path": name, "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
                for name, body in sorted(files.items())]
    files["manifest.json"] = _json_bytes({
        "schema_version": SCHEMA_VERSION, "project_id": project_id,
        "project_fingerprint": _fingerprint(project_id, metadata),
        "total_bytes": sum(item["bytes"] for item in metadata), "files": metadata,
    })
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for name, body in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            zf.writestr(info, body, compresslevel=9)
    return buf.getvalue()


def _zip_name(name: str) -> None:
    if (not isinstance(name, str) or not name or name.startswith("/") or "\\" in name or ":" in name
            or "\x00" in name or any(part in {"", ".", ".."} for part in name.split("/"))):
        raise ValueError(f"危险的 ZIP 路径: {name!r}")


def _read_zip(data: bytes) -> dict[str, bytes]:
    if len(data) > MAX_ZIP_BYTES:
        raise ValueError("ZIP 包体超过 128MB 上限")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
            names = set()
            total = 0
            for info in infos:
                _zip_name(info.filename)
                key = info.filename.casefold()
                if key in names:
                    raise ValueError(f"ZIP 含重复路径: {info.filename}")
                names.add(key)
                if info.is_dir() or info.flag_bits & 1:
                    raise ValueError(f"ZIP 含目录或加密项: {info.filename}")
                mode = info.external_attr >> 16
                if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in (0, stat.S_IFREG)):
                    raise ValueError(f"ZIP 含非普通文件: {info.filename}")
                total += info.file_size
                if total > MAX_UNCOMPRESSED_BYTES:
                    raise ValueError("ZIP 解压体积超过 512MB 上限")
            out = {}
            read_total = 0
            for info in infos:
                with zf.open(info) as stream:
                    chunks = []
                    while chunk := stream.read(1024 * 1024):
                        read_total += len(chunk)
                        if read_total > MAX_UNCOMPRESSED_BYTES:
                            raise ValueError("ZIP 解压体积超过 512MB 上限")
                        chunks.append(chunk)
                out[info.filename] = b"".join(chunks)
            return out
    except ValueError:
        raise
    except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError, EOFError) as exc:
        raise ValueError("损坏或不支持的 ZIP") from exc


def _root_project(root: dict, project_id: str, label: str) -> None:
    if root.get("project_id") != project_id:
        raise ValueError(f"{label} 跨项目 project_id")


def _rows(root: dict, key: str, label: str) -> list[dict]:
    rows = root.get(key)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"{label}.{key} 必须是 object 数组")
    return rows


def _validate_papers(root: dict, project_id: str, source_hashes: dict[str, str]) -> list[tuple]:
    _root_project(root, project_id, "paper.json")
    out = []
    seen = set()
    seen_folded = set()
    for item in _rows(root, "papers", "paper.json"):
        pid = _id(item.get("id"), "paper id")
        if pid.casefold() in seen_folded:
            raise ValueError(f"重复 paper id: {pid}")
        seen.add(pid)
        seen_folded.add(pid.casefold())
        if item.get("project_id") != project_id:
            raise ValueError(f"论文项目不符: {pid}")
        expected_hash = source_hashes.get(pid)
        if item.get("source_pdf_sha256") != expected_hash:
            raise ValueError(f"论文 source PDF 指纹不符: {pid}")
        blob = item.get("paper_json")
        if not isinstance(blob, dict):
            raise ValueError("论文缺少完整 paper_json")
        if blob.get("id", pid) != pid or blob.get("project_id", project_id) != project_id:
            raise ValueError("论文 paper_json 的 id/project_id 不一致")
        for key, value in blob.items():
            if key not in _PAPER_COLUMNS and item.get(key) != value:
                raise ValueError(f"论文展开字段与 paper_json 不一致: {key}")
        status = _text(item.get("status"), "status", empty=False)
        feedback = _text(item.get("user_feedback"), "user_feedback")
        created = _text(item.get("created_at"), "created_at", empty=False)
        relevance = _number(item.get("relevance"), "relevance")
        difficulty = _number(item.get("difficulty"), "difficulty")
        out.append((pid, project_id, _json_bytes(blob), status, feedback, relevance, difficulty, created))
    source_ids = set(source_hashes)
    if not source_ids <= seen:
        raise ValueError(f"source PDF 列表含 paper.json 之外的论文: {sorted(source_ids - seen)!r}")
    return out


def _validate_annotations(root: dict, project_id: str, paper_ids: set[str]) -> list[tuple]:
    _root_project(root, project_id, "annotations.json")
    out, seen = [], set()
    filenames = {f"{pid}.pdf" for pid in paper_ids}
    for item in _rows(root, "annotations", "annotations.json"):
        aid = _integer(item.get("id"), "annotation id", 1)
        if aid in seen:
            raise ValueError(f"重复批注 id: {aid}")
        seen.add(aid)
        if item.get("project_id") != project_id or item.get("filename") not in filenames:
            raise ValueError("批注跨项目或 filename 不符")
        out.append((aid, project_id, item["filename"], _text(item.get("block_id"), "block_id", empty=False),
                    _integer(item.get("sentence_idx"), "sentence_idx", -1),
                    _text(item.get("kind"), "kind", empty=False), _text(item.get("note"), "note"),
                    _text(item.get("anchor_sha"), "anchor_sha"),
                    _text(item.get("created_at"), "created_at", empty=False),
                    _text(item.get("updated_at"), "updated_at", empty=False)))
    return out


def _validate_translations(root: dict, project_id: str, lang: str, paper_ids: set[str]) -> list[tuple]:
    _root_project(root, project_id, f"translations/{lang}.json")
    if root.get("lang") != lang:
        raise ValueError("翻译文件 lang 不符")
    out, seen = [], set()
    filenames = {f"{pid}.pdf" for pid in paper_ids}
    for item in _rows(root, "translations", f"translations/{lang}.json"):
        filename = item.get("filename")
        block_id = _text(item.get("block_id"), "block_id", empty=False)
        sentence_idx = _integer(item.get("sentence_idx"), "sentence_idx")
        if item.get("project_id") != project_id or item.get("lang") != lang or filename not in filenames:
            raise ValueError("翻译跨项目、语言或 filename 不符")
        key = (filename, block_id, sentence_idx, lang)
        if key in seen:
            raise ValueError(f"重复翻译主键: {key}")
        seen.add(key)
        out.append((project_id, filename, block_id, sentence_idx, lang,
                    _text(item.get("source_sha"), "source_sha"), _text(item.get("text"), "translation text"),
                    _text(item.get("created_at"), "created_at", empty=False)))
    return out


def _validate_terms(root: dict, project_id: str, paper_ids: set[str]) -> list[tuple]:
    _root_project(root, project_id, "terms.json")
    out, ids, keys = [], set(), set()
    for item in _rows(root, "terms", "terms.json"):
        tid = _integer(item.get("id"), "term id", 1)
        if tid in ids:
            raise ValueError(f"重复术语 id: {tid}")
        ids.add(tid)
        if item.get("project_id") != project_id or item.get("source") != "user":
            raise ValueError("术语跨项目或来源不可信")
        term = _text(item.get("term"), "term").strip()
        if not term:
            raise ValueError("term 必填")
        pid = item.get("paper_id") or ""
        if pid:
            _id(pid, "paper_id")
            if pid not in paper_ids:
                raise ValueError("术语 paper_id 不在包内")
        key = (term, pid)
        if key in keys:
            raise ValueError(f"重复术语: {key}")
        keys.add(key)
        out.append((tid, project_id, term, _text(item.get("translation"), "translation"),
                    _text(item.get("definition"), "definition"), "user", pid,
                    _text(item.get("created_at"), "created_at", empty=False),
                    _text(item.get("updated_at"), "updated_at", empty=False)))
    return out


def _validate(files: dict[str, bytes], project_id: str) -> dict:
    missing = _REQUIRED_FILES - files.keys()
    if missing:
        raise ValueError(f"ZIP 缺少必要文件: {', '.join(sorted(missing))}")
    for name in files:
        parts = name.split("/")
        valid = name in _REQUIRED_FILES or (
            len(parts) == 2 and parts[0] == "translations" and parts[1].endswith(".json")
            and _ID.fullmatch(parts[1][:-5]) is not None) or (
            len(parts) == 2 and parts[0] == "source" and parts[1].endswith(".pdf")
            and _ID.fullmatch(parts[1][:-4]) is not None)
        if not valid:
            raise ValueError(f"ZIP 含不允许的路径: {name}")
    manifest = _json_object(files["manifest.json"], "manifest.json")
    if type(manifest.get("schema_version")) is not int or manifest["schema_version"] != SCHEMA_VERSION:
        raise ValueError("不支持的 schema_version")
    if manifest.get("project_id") != project_id:
        raise ValueError("ZIP 跨项目 project_id")
    entries = manifest.get("files")
    if not isinstance(entries, list):
        raise ValueError("manifest.files 必须是数组")
    declared = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("manifest.files 项必须是 object")
        name = entry.get("path")
        _zip_name(name)
        if name == "manifest.json" or name in declared:
            raise ValueError("manifest 含重复或非法路径")
        digest = entry.get("sha256")
        if not isinstance(digest, str) or re.fullmatch(r"[0-9a-f]{64}", digest) is None:
            raise ValueError("manifest checksum 格式错误")
        size = _integer(entry.get("bytes"), "manifest bytes")
        declared[name] = (digest, size)
    payload_names = set(files) - {"manifest.json"}
    if set(declared) != payload_names:
        raise ValueError("manifest 文件清单与 ZIP 不一致")
    total = 0
    for name, body in files.items():
        if name == "manifest.json":
            continue
        digest, size = declared[name]
        if size != len(body) or hashlib.sha256(body).hexdigest() != digest:
            raise ValueError(f"checksum 不符: {name}")
        total += len(body)
    if manifest.get("total_bytes") != total:
        raise ValueError("manifest total_bytes 不符")
    source_names = {name for name in files if name.startswith("source/")}
    for name in source_names:
        _pdf(files[name], name)
    source_hashes = {
        name[len("source/"):-len(".pdf")]: hashlib.sha256(files[name]).hexdigest()
        for name in source_names
    }
    papers = _validate_papers(_json_object(files["paper.json"], "paper.json"),
                              project_id, source_hashes)
    paper_ids = {row[0] for row in papers}
    annotations = _validate_annotations(_json_object(files["annotations.json"], "annotations.json"),
                                        project_id, paper_ids)
    translations = []
    for name in sorted(n for n in files if n.startswith("translations/")):
        lang = name.split("/")[1][:-5]
        translations.extend(_validate_translations(_json_object(files[name], name), project_id, lang, paper_ids))
    terms = _validate_terms(_json_object(files["terms.json"], "terms.json"), project_id, paper_ids)
    try:
        files["notes.md"].decode("utf-8")
    except UnicodeError as exc:
        raise ValueError("notes.md 不是 UTF-8") from exc
    expected_fingerprint = _fingerprint(project_id, [
        {"path": name, "sha256": declared[name][0], "bytes": declared[name][1]}
        for name in sorted(payload_names)])
    if manifest.get("project_fingerprint") != expected_fingerprint:
        raise ValueError("project_fingerprint 不符")
    return {"papers": papers, "annotations": annotations, "translations": translations,
            "terms": terms, "pdfs": {name[7:-4]: files[name] for name in source_names}}


def _check_collisions(conn, project_id: str, package: dict) -> None:
    for table, key, rows in (("papers", "id", package["papers"]),
                             ("reader_annotations", "id", package["annotations"]),
                             ("library_terms", "id", package["terms"])):
        values = [row[0] for row in rows]
        for start in range(0, len(values), 400):
            chunk = values[start:start + 400]
            marks = ",".join("?" for _ in chunk)
            if conn.execute(f"SELECT 1 FROM {table} WHERE {key} IN ({marks}) AND project_id!=? LIMIT 1",
                            (*chunk, project_id)).fetchone():
                raise ValueError(f"{table} 含跨项目重复 id")


def _restore(project_id: str, package: dict) -> None:
    conn = db.get_conn()
    downloader.PDF_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".library-import-", dir=downloader.PDF_DIR) as temp:
        root = Path(temp)
        staged = root / "new"
        backup = root / "old"
        staged.mkdir()
        for pid, body in package["pdfs"].items():
            (staged / f"{pid}.pdf").write_bytes(body)
        target_dir = downloader.PDF_DIR / project_id
        swapped = False
        had_old = target_dir.exists()
        try:
            with conn:
                if had_old:
                    os.replace(target_dir, backup)
                os.replace(staged, target_dir)
                swapped = True
                for table in ("papers", "reader_annotations", "reader_translations", "library_terms"):
                    conn.execute(f"DELETE FROM {table} WHERE project_id=?", (project_id,))
                conn.executemany(
                    "INSERT INTO papers (id,project_id,paper_json,status,user_feedback,relevance,difficulty,created_at) "
                    "VALUES (?,?,?,?,?,?,?,?)", package["papers"])
                conn.executemany(
                    "INSERT INTO reader_annotations (id,project_id,filename,block_id,sentence_idx,kind,note,anchor_sha,created_at,updated_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?)", package["annotations"])
                conn.executemany(
                    "INSERT INTO reader_translations (project_id,filename,block_id,sentence_idx,lang,source_sha,text,created_at) "
                    "VALUES (?,?,?,?,?,?,?,?)", package["translations"])
                conn.executemany(
                    "INSERT INTO library_terms (id,project_id,term,translation,definition,source,paper_id,created_at,updated_at) "
                    "VALUES (?,?,?,?,?,?,?,?,?)", package["terms"])
        except Exception:
            if swapped:
                os.replace(target_dir, staged)
            if had_old:
                os.replace(backup, target_dir)
            raise


def import_library(project_id: str, data: bytes) -> dict:
    """完整验证后恢复包内文献数据；不删除项目、对话、事件、订阅或笔记。"""
    _project(project_id)
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise ValueError("导入内容必须是 ZIP bytes")
    files = _read_zip(bytes(data))
    package = _validate(files, project_id)
    _check_collisions(db.get_conn(), project_id, package)
    _restore(project_id, package)
    summary = {key: len(package[key]) for key in ("papers", "annotations", "translations", "terms", "pdfs")}
    summary["source_pdfs"] = summary.pop("pdfs")
    return summary
