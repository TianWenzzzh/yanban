"""B7 写作桥接与报告体检 API：项目边界、未编译交付、结构体检。"""
from __future__ import annotations

import io
import os
import zipfile

os.environ["LLM_MOCK"] = "1"

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import companion.db as db
from companion import knowledge
from companion.api import router as router_module
from companion.conversation import dialogue_manager


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "writing.db")
    monkeypatch.setattr(db, "_CONN", None)
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "knowledge")
    pid = dialogue_manager.create_project(name="写作项目")
    knowledge.upsert_note(pid, "综述副本", "# 标题\n\n## 结论\n有依据的结论 [1]\n", ["report"])
    app = FastAPI()
    app.include_router(router_module.router)
    with TestClient(app) as client:
        yield client, pid
    if db._CONN is not None:
        db._CONN.close()


def test_writing_guide_and_exports_are_project_scoped(api):
    client, pid = api
    guide = client.get(f"/companion/writing/{pid}/guide")
    assert guide.status_code == 200
    body = guide.json()
    assert body["counts"]["papers"] == 0
    assert body["steps"][-1]["status"] == "human"

    markdown = client.get(f"/companion/exports/{pid}/writing", params={"format": "markdown"})
    assert markdown.status_code == 200
    assert "人工成文" in markdown.text
    latex = client.get(f"/companion/exports/{pid}/writing", params={"format": "latex"})
    assert latex.status_code == 200
    assert r"\documentclass{ctexart}" in latex.text
    assert client.get(f"/companion/exports/{pid}/writing", params={"format": "pdf"}).status_code == 400


def test_report_latex_bundle_and_structure_lint(api):
    client, pid = api
    bundle = client.get(f"/companion/exports/{pid}/latex", params={"title": "综述副本", "template": "ieee"})
    assert bundle.status_code == 200
    with zipfile.ZipFile(io.BytesIO(bundle.content)) as archive:
        assert {"main.tex", "references.bib", "README.md", "template.json"} <= set(archive.namelist())
        assert r"\bibliographystyle{ieeetr}" in archive.read("main.tex").decode("utf-8")
    assert client.get(f"/companion/exports/{pid}/latex", params={"title": "综述副本", "template": "bad"}).status_code == 400

    lint = client.get(f"/companion/report/{pid}/lint", params={"title": "综述副本"})
    assert lint.status_code == 200
    assert any(issue["code"] == "missing_section" for issue in lint.json()["issues"])