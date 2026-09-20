"""迭代轮新增功能测试：工作流路由 / 关键词检索 / 翻译 / 思维导图 / 自生长知识库。"""
from __future__ import annotations

import os
import pathlib
import re
import sys

os.environ["LLM_MOCK"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest

from fastapi.testclient import TestClient

import companion.db as db_module
import companion.knowledge as knowledge
from companion.workflow_router import classify, route_plan


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    db_module._CONN = None
    from leader import app
    return TestClient(app)


# ── 自适应工作流路由 ──────────────────────────────────────────────────
def test_classify_types():
    assert classify("帮我设计一个对比实验方案") == "experiment"
    assert classify("帮我写一段相关工作") == "writing"
    assert classify("梳理一下这个领域的研究现状") == "survey"
    assert classify("帮我检索2篇钓鱼检测的论文") == "search"
    assert classify("什么是零样本学习") == "quick_answer"


def test_route_plan_interview_when_low_confidence(client):
    pid = client.post("/companion/project", json={"name": "新研究"}).json()["project_id"]
    plan = client.post("/companion/route", json={
        "message": "帮我找点论文", "project_id": pid}).json()
    assert plan["workflow"] == "interview"  # 新项目 intent 为空 → 先反问


# ── 关键词检索 ────────────────────────────────────────────────────────
def test_keyword_search_plugin(client, tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    pid = client.post("/companion/project", json={"name": "钓鱼检测"}).json()["project_id"]
    client.post("/companion/paper/feedback", json={
        "project_id": pid, "paper": {"id": "k1", "title": "Visual Phishing Detection", "year": 2025},
        "status": "favorite", "reason": ""})
    knowledge.upsert_note(pid, "研究计划", "先看综述，再跑 CLIP 基线")
    r = client.get("/companion/search/keywords", params={"project_id": pid, "q": "phishing"}).json()
    assert any("Visual Phishing" in p["title"] for p in r["papers"])
    # 收藏论文会自生长出可检索的论文笔记（本次改造把 feedback → knowledge 接上了）
    assert any("Visual Phishing" in n["note"] for n in r["notes"])
    assert all("phishing" in (n["note"] + n["context"]).lower() for n in r["notes"])


# ── 翻译 ──────────────────────────────────────────────────────────────
def test_translate_mock(client):
    r = client.post("/companion/translate", json={"text": "Phishing websites imitate legitimate sites.", "target": "zh"}).json()
    assert r["translation"].startswith("[MOCK-翻译")


# ── 思维导图 ──────────────────────────────────────────────────────────
def test_mindmap_generation(client, tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    pid = client.post("/companion/project", json={"name": "钓鱼检测"}).json()["project_id"]
    client.post("/companion/chat", json={
        "user_text": "我想研究钓鱼网站检测，做文献综述，深度学习学过一点", "project_id": pid})
    m = client.get(f"/companion/map/mindmap/{pid}").json()
    assert m["format"] == "mermaid-mindmap"
    assert m["mermaid"].startswith("mindmap")
    assert "钓鱼网站检测" in m["mermaid"]


def test_flowchart(client):
    m = client.get("/companion/map/flowchart").json()
    assert "flowchart" in m["mermaid"]


# ── 自生长知识库 ──────────────────────────────────────────────────────
def test_kb_grow_from_paper_and_backlinks(client, tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    pid = client.post("/companion/project", json={"name": "钓鱼检测"}).json()["project_id"]
    paper = {"title": "Visual Phishing Detection with CLIP", "year": 2025, "doi": "10.1/x",
             "abstract": "We use CLIP for phishing detection.", "recommendation_reason": ["有代码"]}
    g = client.post(f"/companion/knowledge/{pid}/grow", json={"paper": paper}).json()["grown"]
    assert g.startswith("论文：")
    # 研究笔记引用论文（双链）
    client.post(f"/companion/knowledge/{pid}/note", json={
        "title": "研究计划", "body": "先精读 [[论文：Visual Phishing Detection with CLIP]] 再复现"})
    bl = client.get(f"/companion/knowledge/{pid}/note", params={"title": g}).json()
    assert bl["backlinks"] == ["研究计划"]
    # 全库清单
    notes = client.get(f"/companion/knowledge/{pid}").json()["notes"]
    assert any(n["note"].startswith("论文：") for n in notes)


def test_kb_search(client, tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    pid = client.post("/companion/project", json={"name": "x"}).json()["project_id"]
    client.post(f"/companion/knowledge/{pid}/note", json={"title": "实验记录", "body": "CLIP 基线复现成功"})
    hits = client.get(f"/companion/knowledge/{pid}/search", params={"q": "CLIP"}).json()["hits"]
    assert hits and "CLIP" in hits[0]["context"]


def test_citation_export_route_is_not_shadowed(client):
    """GET /companion/paper/{pid}/export 曾被 /paper/{pid}/{filename} 抢先匹配成 404「PDF 未缓存」。"""
    pid = client.post("/companion/project", json={"name": "导出路由"}).json()["project_id"]
    r = client.get(f"/companion/paper/{pid}/export", params={"format": "ris"})
    assert r.status_code == 200, r.text
    assert r.text.strip() == ""                      # 还没有论文 → 空导出，而不是 404
    bad = client.get(f"/companion/paper/{pid}/export", params={"format": "xlsx"})
    assert bad.status_code == 400


# ── 前端主题与作用域（轮 18 根因：暗色曾只挂在 Companion 一页）────────
def _webui_src(rel: str) -> str:
    return (pathlib.Path(__file__).resolve().parent.parent / "webui" / "src" / rel).read_text(encoding="utf-8")


def test_dark_mode_is_app_scoped_not_page_scoped():
    app = _webui_src("App.tsx")
    assert 'classList.toggle("dark"' in app and 'readQuery("dark")' in app
    comp = _webui_src("pages/Companion.tsx")
    assert "classList.toggle" not in comp and "yanban-dark" not in comp


def test_page_deeplink_whitelist_covers_every_rendered_page():
    app = _webui_src("App.tsx")
    rendered = set(re.findall(r'page === "([a-z]+)"', app))
    whitelist = {k.strip() for k in re.search(r"const PAGES: PageKey\[\] = \[(.*?)\]", app, re.S)
                 .group(1).replace('"', "").split(",")}
    assert rendered and rendered <= whitelist
    assert 'readQuery("page")' in app
