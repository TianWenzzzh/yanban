"""B5 正式导出 API：项目边界、开放格式与报告副本。"""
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
from companion.conversation import dialogue_manager


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "exports.db")
    monkeypatch.setattr(db, "_CONN", None)
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "knowledge")
    pid = dialogue_manager.create_project(name="导出项目")
    other = dialogue_manager.create_project(name="隔离项目")
    knowledge.upsert_note(pid, "综述副本", "# 标题\n\n## 结论\n有依据的结论 [1]\n", ["report"])
    knowledge.upsert_note(other, "综述副本", "不应跨项目读取", ["report"])
    app = FastAPI()
    app.include_router(router_module.router)
    with TestClient(app) as client:
        yield client, pid, other
    if db._CONN is not None:
        db._CONN.close()


def _paper(paper_id: str, title: str) -> dict:
    return {"id": paper_id, "title": title, "year": 2026, "doi": "10.1/example", "abstract": "摘要"}


def test_literature_exports_use_current_project_and_open_formats(api):
    client, pid, _ = api
    conn = db.get_conn()
    with conn:
        conn.execute(
            "INSERT INTO papers (id,project_id,paper_json,status,created_at) VALUES (?,?,?,?,?)",
            ("paper-a", pid, json.dumps(_paper("paper-a", "论文 A"), ensure_ascii=False), "recommended", db.utcnow()),
        )
    markdown = client.get(f"/companion/exports/{pid}/literature", params={"format": "markdown"})
    assert markdown.status_code == 200
    assert markdown.headers["content-type"].startswith("text/markdown")
    assert "论文 A" in markdown.text and "10.1/example" in markdown.text

    xmind = client.get(f"/companion/exports/{pid}/literature", params={"format": "xmind"})
    assert xmind.status_code == 200
    assert xmind.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(xmind.content)) as archive:
        assert set(archive.namelist()) == {"content.json", "metadata.json", "manifest.xml"}
        content = json.loads(archive.read("content.json"))
    assert "论文 A" in json.dumps(content, ensure_ascii=False)
    assert client.get(f"/companion/exports/{pid}/literature", params={"format": "docx"}).status_code == 400


def test_route_svg_validates_input_and_report_docx_is_a_copy(api):
    client, pid, _ = api
    svg = client.post(f"/companion/exports/{pid}/route", json={
        "title": "技术路线", "steps": [{"title": "检索", "description": "开放元数据"}, "精读"],
    })
    assert svg.status_code == 200
    assert svg.headers["content-type"] == "image/svg+xml"
    assert "技术路线" in svg.text and "开放元数据" in svg.text
    assert client.post(f"/companion/exports/{pid}/route", json={"title": "空", "steps": []}).status_code == 400

    before = knowledge.get_note(pid, "综述副本")
    docx = client.get(f"/companion/exports/{pid}/report", params={"title": "综述副本"})
    assert docx.status_code == 200
    assert docx.headers["content-type"] == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    assert "attachment" in docx.headers["content-disposition"]
    with zipfile.ZipFile(io.BytesIO(docx.content)) as archive:
        assert "word/document.xml" in archive.namelist()
        assert "有依据的结论".encode() in archive.read("word/document.xml")
    assert knowledge.get_note(pid, "综述副本") == before
    assert client.get(f"/companion/exports/{pid}/report", params={"title": "不存在"}).status_code == 404


def test_exports_reject_missing_project(api):
    client, _, _ = api
    assert client.get("/companion/exports/missing/literature").status_code == 404
    assert client.get("/companion/exports/missing/report").status_code == 404


def test_report_suggestion_accept_and_rollback_preserve_history(api):
    client, pid, _ = api
    path = f"/companion/report/{pid}/suggestions"
    original = knowledge.note_body(pid, "综述副本")
    created = client.post(path, params={"title": "综述副本"}, json={
        "suggestion_id": "s1", "target": "结论", "before": original,
        "after": "## 结论\n改写后的有依据结论 [1]\n", "reason": "压缩表述",
    })
    assert created.status_code == 200
    assert created.json()["ledger"]["content"] == original
    assert knowledge.note_body(pid, "综述副本") == original

    accepted = client.post(f"{path}/s1/review", params={"title": "综述副本"},
                           json={"decision": "accept", "reviewer": "作者"})
    assert accepted.status_code == 200
    assert "改写后的有依据结论" in knowledge.note_body(pid, "综述副本")
    assert client.post(f"{path}/s1/review", params={"title": "综述副本"},
                       json={"decision": "reject"}).status_code == 400

    rolled_back = client.post(f"{path}/s1/rollback", params={"title": "综述副本"}, json={"actor": "作者"})
    assert rolled_back.status_code == 200
    assert knowledge.note_body(pid, "综述副本") == original
    history = rolled_back.json()["ledger"]["history"]
    assert [event["type"] for event in history] == ["create", "review", "rollback"]
    listed = client.get(path, params={"title": "综述副本"})
    assert listed.status_code == 200
    assert listed.json()["ledger"] == rolled_back.json()["ledger"]


def test_report_suggestion_rejects_stale_original_and_unknown_report(api):
    client, pid, other = api
    path = f"/companion/report/{pid}/suggestions"
    stale = client.post(path, params={"title": "综述副本"}, json={
        "suggestion_id": "s1", "target": "结论", "before": "臆造原稿", "after": "新稿",
    })
    assert stale.status_code == 400
    assert client.post(f"/companion/report/{other}/suggestions", params={"title": "综述副本"}, json={
        "suggestion_id": "other", "target": "结论", "before": "不应跨项目读取", "after": "新稿",
    }).status_code == 200
    assert client.get(path, params={"title": "不存在"}).status_code == 404


def test_report_suggestion_refuses_to_overwrite_externally_rewritten_report(api):
    client, pid, _ = api
    path = f"/companion/report/{pid}/suggestions"
    original = knowledge.note_body(pid, "综述副本")
    created = client.post(path, params={"title": "综述副本"}, json={
        "suggestion_id": "s1", "target": "结论", "before": original, "after": "建议新稿",
    }).json()
    suggestion_id = created["ledger"]["history"][0]["suggestion_id"]
    accepted = client.post(f"{path}/{suggestion_id}/review", params={"title": "综述副本"},
                           json={"decision": "accept"}).json()
    replacement = "## 结论\n\n整篇报告已由用户重新生成，不能被旧建议覆盖。\n"
    knowledge.upsert_note(pid, "综述副本", replacement, tags=["report"])

    conflict = client.post(f"{path}/{suggestion_id}/rollback", params={"title": "综述副本"}, json={})
    assert conflict.status_code == 409
    assert knowledge.note_body(pid, "综述副本") == replacement
    assert client.get(path, params={"title": "综述副本"}).status_code == 409


def test_report_suggestion_recovers_commit_journal_after_hard_interruption(api, monkeypatch):
    from companion import report_suggestions

    client, pid, _ = api
    path = f"/companion/report/{pid}/suggestions"
    original = knowledge.note_body(pid, "综述副本")
    created = client.post(path, params={"title": "综述副本"}, json={
        "suggestion_id": "s1", "target": "结论", "before": original, "after": "建议新稿",
    }).json()
    suggestion_id = created["ledger"]["history"][0]["suggestion_id"]
    real_write = report_suggestions._write_ledger

    def write_then_interrupt(target, ledger):
        real_write(target, ledger)
        if ledger and len(ledger["history"]) == 2:
            raise KeyboardInterrupt("simulated process interruption after ledger replacement")

    monkeypatch.setattr(report_suggestions, "_write_ledger", write_then_interrupt)
    with pytest.raises(KeyboardInterrupt):
        report_suggestions.review(pid, "综述副本", suggestion_id, "accept")
    monkeypatch.setattr(report_suggestions, "_write_ledger", real_write)

    recovered = report_suggestions.get(pid, "综述副本")
    assert recovered["body"] == "建议新稿"
    assert knowledge.note_body(pid, "综述副本") == "建议新稿"
    assert recovered["ledger"]["content"] == "建议新稿"


def test_report_suggestion_serializes_concurrent_create_and_review(api):
    from concurrent.futures import ThreadPoolExecutor
    from companion import exports, report_suggestions

    _, pid, _ = api
    original = knowledge.note_body(pid, "综述副本")
    report_suggestions.create(pid, "综述副本", suggestion_id="s0", target="结论",
                              before=original, after="建议新稿")

    def operation(kind):
        try:
            if kind == "create":
                return report_suggestions.create(pid, "综述副本", suggestion_id="s1",
                                                 target="结论", before=original,
                                                 after="第二条建议")
            return report_suggestions.review(pid, "综述副本", "s0", "accept")
        except ValueError as exc:
            return str(exc)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(operation, ("create", "review")))
    listed = report_suggestions.get(pid, "综述副本")
    events = listed["ledger"]["history"]
    assert len(events) in (2, 3)
    assert [event["seq"] for event in events] == list(range(1, len(events) + 1))
    assert exports._replay(listed["ledger"])[2] == listed["body"]
    assert knowledge.note_body(pid, "综述副本") == listed["body"]
    assert sum(isinstance(result, dict) for result in results) == len(events) - 1

