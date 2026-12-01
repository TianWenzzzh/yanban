"""B2/B3 正式 HTTP API：端点契约、错误映射与目标论文持久化。"""
from __future__ import annotations

import io
import json
import os
import zipfile

os.environ["LLM_MOCK"] = "1"

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import companion.db as db
from companion import knowledge
from companion.api import router as router_module
from companion.api import tools
from companion.conversation import dialogue_manager
from companion.paper import downloader

NOW = "2026-11-25T08:00:00+00:00"


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "library-api.db")
    monkeypatch.setattr(db, "_CONN", None)
    monkeypatch.setattr(downloader, "PDF_DIR", tmp_path / "pdf")
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "knowledge")
    project_id = dialogue_manager.create_project(name="API 项目")
    other_id = dialogue_manager.create_project(name="隔离项目")
    app = FastAPI()
    app.include_router(router_module.router)
    with TestClient(app) as client:
        yield client, project_id, other_id
    if db._CONN is not None:
        db._CONN.close()


def _insert_raw(project_id: str, *papers: dict) -> None:
    conn = db.get_conn()
    for paper in papers:
        conn.execute(
            "INSERT INTO papers (id,project_id,paper_json,status,created_at) VALUES (?,?,?,?,?)",
            (paper["id"], project_id, json.dumps(paper, ensure_ascii=False), "recommended", NOW),
        )
    conn.commit()


def _paper_json(project_id: str, paper_id: str) -> dict:
    row = db.get_conn().execute(
        "SELECT paper_json FROM papers WHERE project_id=? AND id=?", (project_id, paper_id)
    ).fetchone()
    return json.loads(row["paper_json"])


def test_terms_upsert_list_and_library_search(api):
    client, pid, _ = api
    _insert_raw(pid, {"id": "paper-a", "title": "Graph RAG source"})
    created = client.post(
        f"/companion/library/{pid}/terms",
        json={"term": "  Graph RAG  ", "translation": "图检索增强", "definition": "术语解释"},
    )
    assert created.status_code == 200
    term = created.json()
    assert term["term"] == "Graph RAG"
    assert term["translation"] == "图检索增强"
    assert term["definition"] == "术语解释"
    assert term["source"] == "user" and term["paper_id"] is None

    updated = client.post(
        f"/companion/library/{pid}/terms",
        json={"term": "Graph RAG", "translation": "图 RAG", "paper_id": "paper-a"},
    )
    assert updated.status_code == 200
    assert updated.json()["id"] != term["id"]

    listed = client.get(f"/companion/library/{pid}/terms")
    assert listed.status_code == 200
    assert [item["term"] for item in listed.json()["terms"]] == ["Graph RAG", "Graph RAG"]

    searched = client.get(f"/companion/library/{pid}/search", params={"query": "图 RAG", "limit": 1})
    assert searched.status_code == 200
    assert searched.json()["results"][0]["evidence_type"] == "term"
    assert searched.json()["results"][0]["term"]["paper_id"] == "paper-a"

    assert client.post(f"/companion/library/{pid}/terms", json={"term": "   "}).status_code == 400
    forged = client.post(f"/companion/library/{pid}/terms", json={"term": "x", "source": "wanfang"})
    assert forged.status_code == 200 and forged.json()["source"] == "user"


def test_paper_detail_annotations_and_search(api):
    client, pid, other = api
    _insert_raw(pid, {
        "id": "paper-a", "title": "Needle title", "abstract": "Needle abstract",
        "custom": {"kept": [1, "完整字段"]},
    })
    conn = db.get_conn()
    conn.execute(
        "INSERT INTO reader_annotations "
        "(project_id,filename,block_id,sentence_idx,kind,note,anchor_sha,created_at,updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (pid, "paper-a.pdf", "block", 0, "view", "Needle note", "sha", NOW, NOW),
    )
    conn.commit()

    detail = client.get(f"/companion/library/{pid}/paper/paper-a")
    assert detail.status_code == 200
    assert detail.json()["custom"] == {"kept": [1, "完整字段"]}
    assert detail.json()["annotations"][0]["note"] == "Needle note"
    assert detail.json()["translations"] == []

    annotations = client.get(f"/companion/library/{pid}/annotations", params={"paper_id": "paper-a"})
    assert annotations.status_code == 200
    assert [row["paper_id"] for row in annotations.json()["annotations"]] == ["paper-a"]
    assert client.get(f"/companion/library/{other}/annotations").json() == {"annotations": []}

    search = client.get(f"/companion/library/{pid}/search", params={"query": "needle", "limit": 10})
    assert search.status_code == 200
    assert {row["evidence_type"] for row in search.json()["results"]} == {"paper", "annotation"}
    assert client.get(f"/companion/library/{pid}/paper/missing").status_code == 404
    assert client.get(f"/companion/library/{other}/paper/paper-a").status_code == 404
    assert client.get(f"/companion/library/{pid}/search", params={"query": "x", "limit": 0}).status_code == 400


def test_export_and_import_use_zip_bytes_and_preserve_summary(api):
    client, pid, _ = api
    _insert_raw(pid, {"id": "paper-a", "title": "Portable paper", "custom": {"kept": True}})
    client.post(f"/companion/library/{pid}/terms", json={"term": "Graph", "translation": "图"})

    exported = client.get(f"/companion/library/{pid}/export")
    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("application/zip")
    assert exported.headers["content-disposition"].startswith("attachment;")
    with zipfile.ZipFile(io.BytesIO(exported.content)) as archive:
        assert {"manifest.json", "paper.json", "terms.json"} <= set(archive.namelist())

    imported = client.post(f"/companion/library/{pid}/import", content=exported.content,
                           headers={"Content-Type": "application/zip"})
    assert imported.status_code == 200
    assert imported.json() == {
        "summary": {"papers": 1, "annotations": 0, "translations": 0, "terms": 1, "source_pdfs": 0},
    }
    assert _paper_json(pid, "paper-a")["custom"] == {"kept": True}
    assert client.post(f"/companion/library/{pid}/import", content=b"not a zip").status_code == 400


def test_import_collision_returns_400_without_changing_other_project(api):
    client, pid, other = api
    _insert_raw(pid, {"id": "paper-a", "title": "Source paper"})
    packed = client.get(f"/companion/library/{pid}/export").content
    conn = db.get_conn()
    conn.execute("DELETE FROM papers WHERE project_id=?", (pid,))
    conn.commit()
    _insert_raw(other, {"id": "paper-a", "title": "Other project paper", "custom": "untouched"})
    before = _paper_json(other, "paper-a")

    rejected = client.post(f"/companion/library/{pid}/import", content=packed)
    assert rejected.status_code == 400
    assert "重复" in rejected.json()["detail"]
    assert _paper_json(other, "paper-a") == before
    assert db.get_conn().execute("SELECT COUNT(*) FROM papers WHERE project_id=?", (pid,)).fetchone()[0] == 0


def test_metadata_enriches_only_target_and_survives_one_source_failure(api, monkeypatch):
    client, pid, _ = api
    original_a = {
        "id": "paper-a", "title": "Same title", "doi": "10.1234/a", "citation_count": 12,
        "source": ["semantic_scholar"], "custom": {"kept": [1, "完整字段"]},
    }
    original_b = {"id": "paper-b", "title": "Same title", "custom": {"other": True}}
    _insert_raw(pid, original_a, original_b)
    calls = []

    async def fake_get_json(url, **kwargs):
        calls.append(url)
        if "openalex" in url:
            raise RuntimeError("one source is offline")
        if "crossref" in url:
            return {"message": {"container-title": ["Journal of Tests"], "ISSN": ["1234-5679"]}}
        return {"oa_status": "green", "best_oa_location": {"url_for_pdf": "https://example.test/a.pdf"}}

    monkeypatch.setattr("companion.literature.providers.base.get_json", fake_get_json)
    response = client.post(
        f"/companion/library/{pid}/paper/paper-a/metadata",
        json={"user_metrics": {"journal_title": "User journal"}},
    )
    assert response.status_code == 200
    paper = response.json()["paper"]
    assert len(calls) == 3
    assert paper["citation_count"] == 12
    assert paper["metrics"]["citation_count"]["source"] == "existing"
    assert paper["metrics"]["citation_count"]["origin_sources"] == ["semantic_scholar"]
    assert paper["metrics"]["journal_title"]["value"] == "Journal of Tests"
    assert paper["metrics"]["oa_status"]["value"] == "green"
    assert paper["custom"] == {"kept": [1, "完整字段"]}
    assert paper["user_metrics"]["journal_title"] == "User journal"
    assert _paper_json(pid, "paper-a") == paper
    assert _paper_json(pid, "paper-b") == original_b


def test_metadata_merges_user_metrics_instead_of_replacing_previous_values(api):
    client, pid, _ = api
    _insert_raw(pid, {"id": "paper-a", "title": "No DOI"})
    first = client.post(
        f"/companion/library/{pid}/paper/paper-a/metadata",
        json={"user_metrics": {"journal_title": "My Journal"}},
    )
    assert first.status_code == 200
    second = client.post(
        f"/companion/library/{pid}/paper/paper-a/metadata",
        json={"user_metrics": {"impact_factor": "9.9"}},
    )
    assert second.status_code == 200
    assert second.json()["paper"]["user_metrics"] == {
        "journal_title": "My Journal", "impact_factor": "9.9",
    }
    assert second.json()["paper"]["metrics"]["journal_title"]["value"] == "My Journal"
    assert second.json()["paper"]["metrics"]["impact_factor"]["authority"] == "non_authoritative"


def test_import_rejects_oversized_body_before_full_read(api, monkeypatch):
    client, pid, _ = api
    monkeypatch.setattr("companion.library.MAX_ZIP_BYTES", 32)
    response = client.post(f"/companion/library/{pid}/import", content=b"x" * 33)
    assert response.status_code == 400
    assert "128MB" not in response.json()["detail"]
    assert "超过" in response.json()["detail"]


def test_metadata_validates_body_and_missing_papers(api):
    client, pid, _ = api
    _insert_raw(pid, {"id": "paper-a", "title": "No DOI"})
    invalid = client.post(f"/companion/library/{pid}/paper/paper-a/metadata",
                          json={"user_metrics": []})
    assert invalid.status_code == 400
    assert client.post(f"/companion/library/{pid}/paper/missing/metadata", json={}).status_code == 404


def test_classify_persists_only_target_classification(api):
    client, pid, _ = api
    original_a = {"id": "paper-a", "title": "Deep learning model", "custom": {"kept": True}}
    original_b = {"id": "paper-b", "title": "Deep learning model", "custom": {"other": True}}
    _insert_raw(pid, original_a, original_b)

    response = client.post(f"/companion/library/{pid}/paper/paper-a/classify")
    assert response.status_code == 200
    classification = response.json()["classification"]
    assert classification["label"] == "人工智能"
    assert classification["source"] == "keyword"
    stored = _paper_json(pid, "paper-a")
    assert stored == {**original_a, "classification": classification}
    assert _paper_json(pid, "paper-b") == original_b

    explicit = client.post(f"/companion/library/{pid}/paper/paper-a/classify", json={"use_llm": True})
    assert explicit.status_code == 200
    assert explicit.json()["classification"]["source"] == "keyword"
    assert client.post(f"/companion/library/{pid}/paper/paper-a/classify",
                       json={"use_llm": "yes"}).status_code == 400
    assert client.post(f"/companion/library/{pid}/paper/missing/classify", json={}).status_code == 404


def test_fulltext_and_duplicates_return_contract_shapes(api):
    client, pid, _ = api
    _insert_raw(pid, {"id": "a", "title": "Needle A"}, {"id": "b", "title": "Needle B"})

    fulltext = client.get(f"/companion/library/{pid}/fulltext", params={"query": "needle", "limit": 1})
    assert fulltext.status_code == 200
    assert [row["paper_id"] for row in fulltext.json()["results"]] == ["a"]
    assert client.get(f"/companion/library/{pid}/fulltext", params={"query": " "}).status_code == 400
    assert client.get(f"/companion/library/{pid}/fulltext",
                      params={"query": "needle", "limit": 0}).status_code == 400

    duplicates = client.get(f"/companion/library/{pid}/duplicates", params={"threshold": 0.82})
    assert duplicates.status_code == 200
    assert duplicates.json() == {"pairs": []}
    assert client.get(f"/companion/library/{pid}/duplicates", params={"threshold": 1.01}).status_code == 400


def test_duplicates_returns_stable_pairs(api):
    client, pid, _ = api
    _insert_raw(pid, {"id": "c", "title": "Same Title"},
                {"id": "a", "title": "same title"}, {"id": "b", "title": "SAME   TITLE"})
    response = client.get(f"/companion/library/{pid}/duplicates", params={"threshold": 0.82})
    assert response.status_code == 200
    assert response.json() == {"pairs": [
        {"a_paper_id": "a", "b_paper_id": "b", "score": 1.0, "basis": "title"},
        {"a_paper_id": "a", "b_paper_id": "c", "score": 1.0, "basis": "title"},
        {"a_paper_id": "b", "b_paper_id": "c", "score": 1.0, "basis": "title"},
    ]}


@pytest.mark.parametrize(("method", "suffix", "kwargs"), [
    ("GET", "/terms", {}),
    ("POST", "/terms", {"json": {"term": "x"}}),
    ("GET", "/search", {"params": {"query": "x"}}),
    ("GET", "/paper/paper-a", {}),
    ("GET", "/annotations", {}),
    ("GET", "/export", {}),
    ("POST", "/import", {"content": b"not a zip"}),
    ("POST", "/paper/paper-a/metadata", {"json": {}}),
    ("POST", "/paper/paper-a/classify", {"json": {}}),
    ("GET", "/fulltext", {"params": {"query": "x"}}),
    ("GET", "/duplicates", {"params": {"threshold": 0.82}}),
])
def test_every_library_route_maps_missing_project_to_404(api, method, suffix, kwargs):
    client, _, _ = api
    response = client.request(method, f"/companion/library/missing{suffix}", **kwargs)
    assert response.status_code == 404
    assert "项目不存在" in response.json()["detail"]


def test_library_tools_are_registered_and_export_is_not_dispatchable():
    routes = [route for route in router_module.router.routes if hasattr(route, "methods")]
    table = {tool["name"]: tool for tool in tools.build(routes)}
    expected = {
        "library_terms", "library_term_upsert", "library_search", "library_paper_get",
        "library_annotations", "library_export", "library_import", "library_metadata",
        "library_classify", "library_fulltext", "library_duplicates",
    }
    assert expected <= table.keys()
    assert table["library_export"]["method"] == "GET"
    assert table["library_export"]["path"] == "/companion/library/{project_id}/export"
    dispatchable = tools.dispatchable(routes)
    assert "library_export" not in dispatchable
    assert {"library_terms", "library_search", "library_paper_get", "library_annotations",
            "library_fulltext", "library_duplicates"} <= dispatchable.keys()
