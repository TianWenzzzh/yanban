"""B2 开放文献库：术语、确定性 ZIP、安全恢复与纯函数工具契约。"""
from __future__ import annotations

import hashlib
import io
import json
import os
import pathlib
import sqlite3
import struct
import zipfile

os.environ["LLM_MOCK"] = "1"

import pymupdf
import pytest

import companion.db as db
from companion import knowledge
from companion.conversation import dialogue_manager
from companion.memory import paper_memory
from companion.paper import downloader, reader


PDF_TEXT = (
    "Abstract\nWe study graph scheduling for distributed research teams.\n"
    "The baseline coordinates shared plans across campuses.\n"
)


def _write_pdf(path: pathlib.Path, text: str = PDF_TEXT) -> bytes:
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()
    return path.read_bytes()


@pytest.fixture
def library(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "library.db")
    monkeypatch.setattr(db, "_CONN", None)
    monkeypatch.setattr(downloader, "PDF_DIR", tmp_path / "pdf")
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "knowledge")
    pid = dialogue_manager.create_project(name="开放文献库")
    other = dialogue_manager.create_project(name="隔离项目")
    yield pid, other
    if db._CONN is not None:
        db._CONN.close()


def _add_paper(pid: str, paper_id: str = "paper-a", title: str = "Graph scheduling"):
    paper = {
        "id": paper_id,
        "title": title,
        "abstract": "A distributed baseline with a needle abstract.",
        "authors": ["Ada", "Lin"],
        "year": 2026,
        "doi": f"10.1234/{paper_id}",
        "open_access": True,
        "custom": {"kept": [1, "完整字段"]},
    }
    paper_memory.save_many(pid, [paper])
    paper_memory.record_feedback(pid, paper, "favorite", "值得精读")
    conn = db.get_conn()
    conn.execute("UPDATE papers SET relevance=?, difficulty=? WHERE id=? AND project_id=?",
                 (0.875, 2.5, paper_id, pid))
    conn.commit()
    _write_pdf(downloader.PDF_DIR / pid / f"{paper_id}.pdf")
    blocks = reader.blocks_by_id(reader.build_blocks({"sections": {"abstract": PDF_TEXT.split("\n", 1)[1]}}))
    block = blocks["abstract:0"]
    reader.add_annotation(pid, f"{paper_id}.pdf", blocks, {
        "block_id": block["id"], "sentence_idx": 0, "kind": "view",
        "note": "needle annotation", "anchor_sha": block["sha"],
    })
    reader.put_translation(pid, f"{paper_id}.pdf", block, "zh", 0, " needle 翻译")
    return paper


def _zip_entries(data: bytes) -> dict[str, bytes]:
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        return {info.filename: zf.read(info) for info in zf.infolist()}


def _repack(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, body in sorted(entries.items()):
            zf.writestr(name, body)
    return buf.getvalue()


def _refresh_checksums(entries: dict[str, bytes]) -> None:
    """独立重算包体校验和，让语义负例越过 checksum 门。"""
    manifest = json.loads(entries["manifest.json"])
    files = []
    for name, body in sorted(entries.items()):
        if name != "manifest.json":
            files.append({"path": name, "sha256": hashlib.sha256(body).hexdigest(),
                          "bytes": len(body)})
    manifest["files"] = files
    manifest["total_bytes"] = sum(item["bytes"] for item in files)
    entries["manifest.json"] = json.dumps(manifest, ensure_ascii=False).encode()


def _snapshot(pid: str) -> dict:
    conn = db.get_conn()
    return {
        "papers": paper_memory.list_papers(pid),
        "annotations": [dict(r) for r in conn.execute(
            "SELECT * FROM reader_annotations WHERE project_id=? ORDER BY id", (pid,))],
        "translations": [dict(r) for r in conn.execute(
            "SELECT * FROM reader_translations WHERE project_id=? "
            "ORDER BY filename,block_id,sentence_idx,lang", (pid,))],
        "terms": [dict(r) for r in conn.execute(
            "SELECT * FROM library_terms WHERE project_id=? ORDER BY id", (pid,))],
    }


def test_terms_upsert_list_search_and_source_boundary(library):
    from companion import library as lib

    pid, other = library
    _add_paper(pid)
    _add_paper(other, "paper-b", "Other project paper")
    first = lib.upsert_term(pid, "  Graph RAG  ", source="user")
    assert first["term"] == "Graph RAG"
    assert first["translation"] == first["definition"] == ""
    assert first["paper_id"] is None
    assert first["created_at"] and first["updated_at"]
    conn = db.get_conn()
    conn.execute("UPDATE library_terms SET updated_at='2000-01-01T00:00:00+00:00' WHERE id=?",
                 (first["id"],))
    conn.commit()
    updated = lib.upsert_term(pid, "Graph RAG", translation="图检索增强", definition="术语解释")
    assert updated["id"] == first["id"]
    assert updated["created_at"] == first["created_at"]
    assert updated["updated_at"] != "2000-01-01T00:00:00+00:00"
    lib.upsert_term(pid, "Graph RAG", paper_id="paper-a", translation="论文内义项")
    lib.upsert_term(other, "Graph RAG", translation="其他项目")
    assert len(lib.list_terms(pid)) == 2
    assert [t["translation"] for t in lib.search_terms(pid, "graph")] == ["图检索增强", "论文内义项"]
    assert len(lib.list_terms(other)) == 1
    with pytest.raises(ValueError):
        lib.upsert_term(pid, "   ")
    with pytest.raises(ValueError):
        lib.upsert_term(pid, "fake", source="wanfang")
    with pytest.raises(ValueError):
        lib.upsert_term(pid, "fake", paper_id="../paper-a")
    with pytest.raises(ValueError, match="paper_id"):
        lib.upsert_term(pid, "cross project", paper_id="paper-b")
    with pytest.raises(ValueError, match="paper_id"):
        lib.upsert_term(pid, "missing paper", paper_id="not-yet-imported")


def test_search_get_annotations_and_tool_contract(library):
    from companion import library as lib

    pid, other = library
    _add_paper(pid)
    lib.upsert_term(pid, "needle term", translation="检索词", paper_id="paper-a")
    hits = lib.library_search(pid, "NEEDLE", limit=10)
    assert {h["evidence_type"] for h in hits} == {"paper", "annotation", "term"}
    assert all(h["paper_id"] == "paper-a" for h in hits)
    assert len(lib.library_search(pid, "needle", limit=1)) == 1
    assert lib.library_search(pid, "absent") == []
    assert lib.library_search(other, "needle") == []
    paper = lib.library_get(pid, "paper-a")
    assert paper["custom"] == {"kept": [1, "完整字段"]}
    assert paper["status"] == "favorite" and paper["user_feedback"] == "值得精读"
    assert paper["relevance"] == 0.875 and paper["difficulty"] == 2.5
    assert paper["annotations"][0]["note"] == "needle annotation"
    assert paper["translations"][0]["text"] == " needle 翻译"
    assert paper["terms"][0]["term"] == "needle term"
    assert lib.library_get(pid, "missing") is None
    assert lib.library_get(other, "paper-a") is None
    assert len(lib.library_annotations(pid)) == 1
    assert len(lib.library_annotations(pid, "paper-a")) == 1
    assert lib.library_annotations(other, "paper-a") == []
    with pytest.raises(ValueError):
        lib.library_get("../project", "paper-a")
    with pytest.raises(ValueError):
        lib.library_annotations(pid, "../paper-a")
    tools = {tool["name"]: tool for tool in lib.LIBRARY_TOOLS}
    assert set(tools) == {"library.search", "library.get", "library.annotations"}
    assert tools["library.search"]["endpoint_function"] is lib.library_search
    assert tools["library.get"]["endpoint_function"] is lib.library_get
    assert tools["library.annotations"]["endpoint_function"] is lib.library_annotations
    for tool in tools.values():
        assert tool["description"] and tool["inputSchema"]["type"] == "object"
    assert tools["library.search"]["inputSchema"]["properties"]["limit"]["default"] == 10


def test_export_is_deterministic_open_and_checks_every_file(library):
    from companion import library as lib

    pid, _ = library
    _add_paper(pid, "paper-z", "Z paper")
    _add_paper(pid, "paper-a", "A paper")
    block = reader.build_blocks({"sections": {"abstract": PDF_TEXT.split("\n", 1)[1]}})[0]
    reader.put_translation(pid, "paper-z.pdf", block, "en", 0, "English translation")
    knowledge.upsert_note(pid, "研究备忘", "保留 Graph scheduling 的判断。", tags=["decision"])
    data = lib.export_library(pid)
    assert data == lib.export_library(pid)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        infos = zf.infolist()
        names = [i.filename for i in infos]
        assert names == sorted(names)
        assert all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in infos)
        assert {"manifest.json", "paper.json", "annotations.json", "translations/zh.json",
                "translations/en.json", "terms.json", "notes.md", "source/paper-a.pdf",
                "source/paper-z.pdf"} <= set(names)
        assert all(not name.startswith("/") and ".." not in name.split("/") for name in names)
        manifest = json.loads(zf.read("manifest.json"))
        assert manifest["schema_version"] == 1
        assert manifest["project_id"] == pid
        assert len(manifest["project_fingerprint"]) == 64
        expected = {i.filename: zf.read(i) for i in infos if i.filename != "manifest.json"}
        assert manifest["total_bytes"] == sum(len(body) for body in expected.values())
        assert {f["path"] for f in manifest["files"]} == set(expected)
        for item in manifest["files"]:
            body = expected[item["path"]]
            assert item["bytes"] == len(body)
            assert item["sha256"] == hashlib.sha256(body).hexdigest()
        papers = json.loads(zf.read("paper.json"))["papers"]
        assert [p["id"] for p in papers] == ["paper-z", "paper-a"]
        for paper in papers:
            assert {"status", "user_feedback", "relevance", "difficulty", "created_at"} <= paper.keys()
            assert paper["custom"] == {"kept": [1, "完整字段"]}
        assert len(json.loads(zf.read("annotations.json"))["annotations"]) == 2
        assert len(json.loads(zf.read("translations/en.json"))["translations"]) == 1
        assert "研究备忘" in zf.read("notes.md").decode()
        assert "保留 Graph scheduling 的判断" in zf.read("notes.md").decode()


def test_export_import_roundtrip_preserves_reader_pdf_and_unrelated_state(library):
    from companion import library as lib

    pid, other = library
    _add_paper(pid, "paper-z", "Z paper")
    _add_paper(pid, "paper-a", "A paper")
    lib.upsert_term(pid, "Graph scheduling", translation="图调度")
    lib.upsert_term(pid, "Graph scheduling", paper_id="paper-a", definition="论文义项")
    block = reader.build_blocks({"sections": {"abstract": PDF_TEXT.split("\n", 1)[1]}})[0]
    reader.put_translation(pid, "paper-a.pdf", block, "en", 0, "All languages survive")
    knowledge.upsert_note(pid, "研究备忘", "导入不得修改项目记忆。")
    conn = db.get_conn()
    dialogue_manager.add_message(pid, "user", "保留对话")
    conn = db.get_conn()
    cid = conn.execute("SELECT id FROM conversations WHERE project_id=? ORDER BY created_at DESC LIMIT 1",
                       (pid,)).fetchone()[0]
    event_id = db.write_event(conn, pid, "user_note", "保留事件")
    conn.execute("INSERT INTO subscriptions (project_id,query,created_at) VALUES (?,?,?)",
                 (pid, "Graph", "2026-01-01"))
    conn.commit()
    before = _snapshot(pid)
    pdfs = {p.name: p.read_bytes() for p in (downloader.PDF_DIR / pid).glob("*.pdf")}
    packed = lib.export_library(pid)
    unrelated = _snapshot(other)

    conn.execute("DELETE FROM papers WHERE project_id=?", (pid,))
    conn.execute("DELETE FROM reader_annotations WHERE project_id=?", (pid,))
    conn.execute("DELETE FROM reader_translations WHERE project_id=?", (pid,))
    conn.execute("DELETE FROM library_terms WHERE project_id=?", (pid,))
    conn.commit()
    for path in (downloader.PDF_DIR / pid).glob("*.pdf"):
        path.unlink()
    result = lib.import_library(pid, packed)
    assert result["papers"] == 2 and result["source_pdfs"] == 2
    assert _snapshot(pid) == before
    assert _snapshot(other) == unrelated
    assert {p.name: p.read_bytes() for p in (downloader.PDF_DIR / pid).glob("*.pdf")} == pdfs
    assert lib.export_library(pid) == packed
    blocks = reader.blocks_by_id(reader.build_blocks({"sections": {"abstract": PDF_TEXT.split("\n", 1)[1]}}))
    annotations = reader.list_annotations(pid, "paper-a.pdf", blocks)
    assert len(annotations) == 1 and annotations[0]["stale"] is False
    translated = reader.cached_translations(pid, "paper-a.pdf", blocks["abstract:0"], "zh")
    assert translated[0]["cached"] is True and translated[0]["translation"] == " needle 翻译"
    assert conn.execute("SELECT COUNT(*) FROM messages WHERE conversation_id=?", (cid,)).fetchone()[0] == 1
    assert conn.execute("SELECT 1 FROM events WHERE id=?", (event_id,)).fetchone()
    assert conn.execute("SELECT COUNT(*) FROM subscriptions WHERE project_id=?", (pid,)).fetchone()[0] == 1
    assert dialogue_manager.load_intent(pid) is not None


def test_import_rejects_bad_zip_missing_schema_checksum_and_limits(library, monkeypatch):
    from companion import library as lib

    pid, _ = library
    _add_paper(pid)
    packed = lib.export_library(pid)
    before = _snapshot(pid)
    with pytest.raises(ValueError, match="ZIP"):
        lib.import_library(pid, b"not a zip")
    corrupted = bytearray(packed)
    with zipfile.ZipFile(io.BytesIO(packed)) as zf:
        info = zf.infolist()[0]
    name_len, extra_len = struct.unpack_from("<HH", corrupted, info.header_offset + 26)
    data_at = info.header_offset + 30 + name_len + extra_len
    corrupted[data_at] ^= 0xFF
    with pytest.raises(ValueError, match="ZIP"):
        lib.import_library(pid, bytes(corrupted))
    entries = _zip_entries(packed)
    missing = dict(entries)
    del missing["annotations.json"]
    with pytest.raises(ValueError, match="缺少"):
        lib.import_library(pid, _repack(missing))
    bad_schema = json.loads(entries["manifest.json"])
    bad_schema["schema_version"] = 2
    changed = dict(entries, **{"manifest.json": json.dumps(bad_schema).encode()})
    with pytest.raises(ValueError, match="schema"):
        lib.import_library(pid, _repack(changed))
    bad_hash = json.loads(entries["manifest.json"])
    bad_hash["files"][0]["sha256"] = "0" * 64
    changed = dict(entries, **{"manifest.json": json.dumps(bad_hash).encode()})
    with pytest.raises(ValueError, match="checksum"):
        lib.import_library(pid, _repack(changed))
    bad_path = json.loads(entries["manifest.json"])
    bad_path["files"][0]["path"] = 123
    changed = dict(entries, **{"manifest.json": json.dumps(bad_path).encode()})
    with pytest.raises(ValueError, match="路径"):
        lib.import_library(pid, _repack(changed))
    bad_fingerprint = json.loads(entries["manifest.json"])
    bad_fingerprint["project_fingerprint"] = "0" * 64
    changed = dict(entries, **{"manifest.json": json.dumps(bad_fingerprint).encode()})
    with pytest.raises(ValueError, match="fingerprint"):
        lib.import_library(pid, _repack(changed))
    malformed_translation = dict(entries)
    root = json.loads(malformed_translation["translations/zh.json"])
    root["translations"][0]["block_id"] = []
    malformed_translation["translations/zh.json"] = json.dumps(root).encode()
    _refresh_checksums(malformed_translation)
    with pytest.raises(ValueError, match="block_id"):
        lib.import_library(pid, _repack(malformed_translation))
    monkeypatch.setattr(lib, "MAX_ZIP_BYTES", len(packed) - 1)
    with pytest.raises(ValueError, match="包体"):
        lib.import_library(pid, packed)
    monkeypatch.setattr(lib, "MAX_ZIP_BYTES", 128 * 1024 * 1024)
    monkeypatch.setattr(lib, "MAX_UNCOMPRESSED_BYTES", json.loads(entries["manifest.json"])["total_bytes"] - 1)
    with pytest.raises(ValueError, match="解压"):
        lib.import_library(pid, packed)
    assert _snapshot(pid) == before
    assert (downloader.PDF_DIR / pid / "paper-a.pdf").exists()


def test_import_rejects_traversal_duplicate_dangerous_ids_non_pdf_and_cross_project(library):
    from companion import library as lib

    pid, other = library
    _add_paper(pid)
    packed = lib.export_library(pid)
    before = _snapshot(pid)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../escape.pdf", b"escape")
    with pytest.raises(ValueError, match="路径"):
        lib.import_library(pid, buf.getvalue())

    duplicate_names = io.BytesIO()
    with pytest.warns(UserWarning, match="Duplicate name"), zipfile.ZipFile(duplicate_names, "w") as zf:
        zf.writestr("manifest.json", b"{}")
        zf.writestr("manifest.json", b"{}")
    with pytest.raises(ValueError, match="重复"):
        lib.import_library(pid, duplicate_names.getvalue())

    original = _zip_entries(packed)
    paper_root = json.loads(original["paper.json"])
    papers = paper_root["papers"]
    duplicate = dict(original)
    duplicate["paper.json"] = json.dumps({**paper_root, "papers": papers + [papers[0]]}).encode()
    _refresh_checksums(duplicate)
    with pytest.raises(ValueError, match="重复"):
        lib.import_library(pid, _repack(duplicate))

    dangerous = dict(original)
    papers[0]["id"] = "../paper-a"
    dangerous["paper.json"] = json.dumps(paper_root).encode()
    _refresh_checksums(dangerous)
    with pytest.raises(ValueError, match="paper id"):
        lib.import_library(pid, _repack(dangerous))

    non_pdf = dict(original)
    non_pdf["source/paper-a.pdf"] = b"<html>not a pdf</html>"
    _refresh_checksums(non_pdf)
    with pytest.raises(ValueError, match="PDF"):
        lib.import_library(pid, _repack(non_pdf))

    cross = dict(original)
    manifest = json.loads(cross["manifest.json"])
    manifest["project_id"] = other
    cross["manifest.json"] = json.dumps(manifest).encode()
    with pytest.raises(ValueError, match="项目"):
        lib.import_library(pid, _repack(cross))

    cross_row = dict(original)
    paper_root = json.loads(cross_row["paper.json"])
    paper_root["papers"][0]["project_id"] = other
    cross_row["paper.json"] = json.dumps(paper_root).encode()
    _refresh_checksums(cross_row)
    with pytest.raises(ValueError, match="项目"):
        lib.import_library(pid, _repack(cross_row))
    assert _snapshot(pid) == before


def test_import_rejects_global_paper_id_collision_without_partial_write(library):
    from companion import library as lib

    pid, other = library
    _add_paper(pid)
    packed = lib.export_library(pid)
    conn = db.get_conn()
    conn.execute("DELETE FROM papers WHERE project_id=?", (pid,))
    conn.commit()
    blob = {"id": "paper-a", "title": "另一个项目的同 ID 论文", "abstract": "isolated"}
    conn.execute("INSERT INTO papers (id,project_id,paper_json,status,created_at) VALUES (?,?,?,?,?)",
                 ("paper-a", other, json.dumps(blob), "recommended", "2026-01-01"))
    conn.commit()
    before = _snapshot(pid)
    with pytest.raises(ValueError, match="重复"):
        lib.import_library(pid, packed)
    assert _snapshot(pid) == before
    assert paper_memory.list_papers(other)[0]["title"] == "另一个项目的同 ID 论文"


def test_export_allows_missing_pdf_and_import_removes_stale_source(library):
    from companion import library as lib

    pid, _ = library
    paper = {"id": "paper-a", "title": "No PDF", "abstract": ""}
    paper_memory.save_many(pid, [paper])
    packed = lib.export_library(pid)
    entries = _zip_entries(packed)
    assert "source/paper-a.pdf" not in entries
    assert json.loads(entries["paper.json"])["papers"][0]["source_pdf_sha256"] is None

    stale = downloader.PDF_DIR / pid / "paper-a.pdf"
    _write_pdf(stale)
    extra = downloader.PDF_DIR / pid / "stale-extra.pdf"
    _write_pdf(extra)
    lib.import_library(pid, packed)
    assert not stale.exists() and not extra.exists()
    assert lib.export_library(pid) == packed


def test_export_requires_existing_project_and_safe_ids(library):
    from companion import library as lib

    pid, _ = library
    with pytest.raises(ValueError, match="项目"):
        lib.export_library("missing")
    with pytest.raises(ValueError):
        lib.export_library("../pid")
    paper = {"id": "paper-a", "title": "No PDF", "abstract": ""}
    paper_memory.save_many(pid, [paper])
    conn = db.get_conn()
    conn.execute("UPDATE papers SET id='../paper-a' WHERE id='paper-a'")
    conn.commit()
    with pytest.raises(ValueError, match="paper id"):
        lib.export_library(pid)


def test_export_rejects_reader_rows_and_terms_for_unknown_paper(library):
    from companion import library as lib

    pid, _ = library
    _add_paper(pid)
    blocks = reader.blocks_by_id(reader.build_blocks({"sections": {"abstract": PDF_TEXT.split("\n", 1)[1]}}))
    reader.add_annotation(pid, "orphan.pdf", blocks, {
        "block_id": "abstract:0", "sentence_idx": 0, "kind": "view",
        "note": "orphan", "anchor_sha": blocks["abstract:0"]["sha"],
    })
    with pytest.raises(ValueError, match="filename"):
        lib.export_library(pid)
    conn = db.get_conn()
    conn.execute("DELETE FROM reader_annotations WHERE filename='orphan.pdf'")
    conn.commit()
    conn.execute(
        "INSERT INTO library_terms (project_id,term,translation,definition,source,paper_id,created_at,updated_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (pid, "future term", "", "", "user", "not-yet-imported", db.utcnow(), db.utcnow()),
    )
    conn.commit()
    with pytest.raises(ValueError, match="paper_id"):
        lib.export_library(pid)


def test_import_database_failure_rolls_back_rows_and_pdf(library):
    from companion import library as lib

    pid, _ = library
    _add_paper(pid)
    packed = lib.export_library(pid)
    conn = db.get_conn()
    conn.execute("UPDATE papers SET status='rejected' WHERE project_id=?", (pid,))
    conn.execute("UPDATE reader_annotations SET note='changed' WHERE project_id=?", (pid,))
    conn.commit()
    pdf = downloader.PDF_DIR / pid / "paper-a.pdf"
    pdf.write_bytes(b"old cached bytes")
    before = _snapshot(pid)
    conn.execute(
        "CREATE TRIGGER reject_library_paper BEFORE INSERT ON papers WHEN NEW.id='paper-a' "
        "BEGIN SELECT RAISE(ABORT, 'blocked by test'); END")
    conn.commit()
    with pytest.raises(sqlite3.IntegrityError, match="blocked by test"):
        lib.import_library(pid, packed)
    assert _snapshot(pid) == before
    assert pdf.read_bytes() == b"old cached bytes"
