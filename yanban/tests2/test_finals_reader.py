"""B1 结构化精读：块树、锚定批注、句级译缓存（红→绿）。"""
from fastapi.testclient import TestClient
import pytest

import companion.db as db


PDF_TEXT = (
    "Abstract\n"
    "We study shared plans for research tasks. They coordinate distributed work.\n"
    "\n"
    "1. Introduction\n"
    "Agents schedule work across teams. The scheduler compares allocations.\n"
)


def _write_pdf(path, text):
    import pymupdf
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()


@pytest.fixture
def reader(tmp_path, monkeypatch):
    from companion.conversation import dialogue_manager
    from companion.paper import downloader
    from leader import app

    monkeypatch.setattr(db, "DB_PATH", tmp_path / "reader.db")
    monkeypatch.setattr(db, "_CONN", None)
    monkeypatch.setattr(downloader, "PDF_DIR", tmp_path / "pdf")
    project_id = dialogue_manager.create_project(name="精读研究")
    _write_pdf(downloader.PDF_DIR / project_id / "paper.pdf", PDF_TEXT)
    yield TestClient(app), project_id, "paper.pdf"
    if db._CONN is not None:
        db._CONN.close()


def _blocks(client, pid, filename):
    response = client.get(f"/companion/paper/{pid}/{filename}/blocks")
    assert response.status_code == 200, response.text
    return response.json()["blocks"]


def test_blocks_preserve_sections_sentences_and_fingerprint(reader):
    client, pid, filename = reader
    blocks = _blocks(client, pid, filename)
    assert blocks, "块树不得为空"
    sections = {b["section"] for b in blocks}
    assert {"abstract", "introduction"} <= sections
    abstract = next(b for b in blocks if b["section"] == "abstract")
    assert len(abstract["sentences"]) >= 2
    assert len(abstract["sha"]) == 16
    assert all(b["id"] and b["text"] for b in blocks)


def test_annotation_lifecycle_with_four_kinds(reader):
    client, pid, filename = reader
    block = _blocks(client, pid, filename)[0]
    for kind in ("view", "method", "data", "question"):
        response = client.post(
            f"/companion/paper/{pid}/{filename}/annotations",
            json={"block_id": block["id"], "sentence_idx": 0, "kind": kind,
                  "note": f"{kind} 批注", "anchor_sha": block["sha"]},
        )
        assert response.status_code == 200, response.text
    listing = client.get(f"/companion/paper/{pid}/{filename}/annotations")
    assert listing.status_code == 200
    rows = listing.json()["annotations"]
    assert {r["kind"] for r in rows} == {"view", "method", "data", "question"}
    assert all(r["stale"] is False for r in rows)
    deleted = client.delete(f"/companion/paper/{pid}/{filename}/annotations/{rows[0]['id']}")
    assert deleted.status_code == 200
    assert len(client.get(f"/companion/paper/{pid}/{filename}/annotations").json()["annotations"]) == 3


def test_annotation_rejects_bad_kind_missing_block_and_stale_anchor(reader):
    client, pid, filename = reader
    block = _blocks(client, pid, filename)[0]
    base = {"block_id": block["id"], "sentence_idx": 0, "note": "x", "anchor_sha": block["sha"]}
    assert client.post(f"/companion/paper/{pid}/{filename}/annotations",
                       json={**base, "kind": "opinion"}).status_code == 400
    assert client.post(f"/companion/paper/{pid}/{filename}/annotations",
                       json={**base, "kind": "view", "block_id": "nope"}).status_code == 404
    assert client.post(f"/companion/paper/{pid}/{filename}/annotations",
                       json={**base, "kind": "view", "anchor_sha": "0" * 16}).status_code == 409
    assert client.post(f"/companion/paper/{pid}/{filename}/annotations",
                       json={**base, "kind": "view", "note": "  "}).status_code == 400


def test_annotation_marks_stale_when_source_changes(reader, tmp_path, monkeypatch):
    from companion.paper import downloader
    client, pid, filename = reader
    block = _blocks(client, pid, filename)[0]
    created = client.post(f"/companion/paper/{pid}/{filename}/annotations",
                          json={"block_id": block["id"], "sentence_idx": 0, "kind": "view",
                                "note": "原文锚定", "anchor_sha": block["sha"]})
    assert created.status_code == 200
    _write_pdf(downloader.PDF_DIR / pid / filename, PDF_TEXT.replace("shared plans", "joint plans"))
    rows = client.get(f"/companion/paper/{pid}/{filename}/annotations").json()["annotations"]
    assert rows and rows[0]["stale"] is True


def test_translate_block_caches_per_sentence_and_refetches_on_source_change(reader, monkeypatch):
    import companion.plugins as plugins
    client, pid, filename = reader
    block = _blocks(client, pid, filename)[0]
    calls = []

    async def counting_translate(text, target="zh"):
        calls.append(text)
        return {"target": target, "translation": f"[MOCK-翻译→中文] {text[:80]}", "chars": len(text)}

    monkeypatch.setattr(plugins, "translate", counting_translate)
    endpoint = f"/companion/paper/{pid}/{filename}/translate-block"
    first = client.post(endpoint, json={"block_id": block["id"], "lang": "zh"})
    assert first.status_code == 200, first.text
    sentences = first.json()["sentences"]
    assert len(sentences) == len(block["sentences"])
    assert all(s["translation"] for s in sentences)
    assert len(calls) == len(sentences)
    second = client.post(endpoint, json={"block_id": block["id"], "lang": "zh"})
    assert second.status_code == 200
    assert len(calls) == len(sentences), "命中缓存不得重复调用模型"
    from companion.paper import downloader
    _write_pdf(downloader.PDF_DIR / pid / filename, PDF_TEXT.replace("shared plans", "joint plans"))
    third = client.post(endpoint, json={"block_id": block["id"], "lang": "zh"})
    assert third.status_code == 200
    assert len(calls) == 2 * len(sentences), "原文指纹变化必须重译"
    assert client.post(endpoint, json={"block_id": "nope", "lang": "zh"}).status_code == 404
