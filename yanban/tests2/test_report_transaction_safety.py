"""报告正文、建议账本与提交日志的事务安全回归。"""
from __future__ import annotations

import asyncio
import json
import multiprocessing
import os
import threading

os_env = __import__("os").environ
os_env["LLM_MOCK"] = "1"

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import companion.db as db
import llm
from companion import knowledge, report_suggestions
from companion.api import router as router_module
from companion.conversation import dialogue_manager, report
from companion.memory import paper_memory


@pytest.fixture
def report_case(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "reports.db")
    monkeypatch.setattr(db, "_CONN", None)
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "knowledge")
    pid = dialogue_manager.create_project(name="事务安全")
    original = "# 标题\n\n## 结论\n原始结论 [1]\n"
    knowledge.upsert_note(pid, "综述", original, tags=["report"])
    app = FastAPI()
    app.include_router(router_module.router)
    with TestClient(app) as client:
        yield client, pid, original
    if db._CONN is not None:
        db._CONN.close()


def _create(client, pid, original):
    response = client.post(f"/companion/report/{pid}/suggestions", params={"title": "综述"}, json={
        "suggestion_id": "s1", "target": "结论", "before": original, "after": "## 结论\n建议结论 [1]\n",
    })
    assert response.status_code == 200, response.text
    return response.json()["ledger"]["history"][0]["suggestion_id"]


def test_persisted_section_rewrite_cannot_overwrite_a_concurrent_accept(report_case, monkeypatch):
    client, pid, original = report_case
    suggestion_id = _create(client, pid, original)
    started = threading.Event()
    release = threading.Event()

    async def slow_chat(*args, **kwargs):
        started.set()
        assert release.wait(5)
        return "## 结论\n慢速改写结论 [1]"

    monkeypatch.setattr(llm, "LLM_MOCK", False)
    monkeypatch.setattr(llm, "chat", slow_chat)
    result = {}

    def rewrite():
        result.update(report.rewrite_section(pid, dialogue_manager.load_intent(pid), [
            {"id": "p1", "title": "论文", "year": 2026, "abstract": "摘要"},
        ], "综述", "结论", persist=True))

    worker = threading.Thread(target=rewrite)
    worker.start()
    assert started.wait(5)
    accepted = client.post(f"/companion/report/{pid}/suggestions/{suggestion_id}/review",
                           params={"title": "综述"}, json={"decision": "accept"})
    assert accepted.status_code == 200, accepted.text
    release.set()
    worker.join(5)
    assert not worker.is_alive()
    assert result["ok"] is False
    assert "变化" in result["note"] or "冲突" in result["note"]
    assert knowledge.note_body(pid, "综述") == accepted.json()["body"]


def test_replace_interruption_recovers_previous_body_and_history(report_case, monkeypatch):
    _, pid, original = report_case
    report_suggestions.create(pid, "综述", suggestion_id="old", target="结论",
                              before=original, after="旧建议")
    real_write = report_suggestions._write_ledger

    def interrupt_after_ledger_removal(path, ledger):
        real_write(path, ledger)
        if ledger is None:
            raise KeyboardInterrupt("interrupt after ledger removal")

    monkeypatch.setattr(report_suggestions, "_write_ledger", interrupt_after_ledger_removal)
    with pytest.raises(KeyboardInterrupt):
        report_suggestions.replace(pid, "综述", "整篇新稿")
    monkeypatch.setattr(report_suggestions, "_write_ledger", real_write)

    recovered = report_suggestions.get(pid, "综述")
    assert recovered["body"] == original
    assert recovered["ledger"]["history"][0]["suggestion_id"] == "old"
    assert knowledge.note_body(pid, "综述") == original


def test_same_body_replace_interruption_keeps_ledger_removal(report_case, monkeypatch):
    _, pid, original = report_case
    report_suggestions.create(pid, "综述", suggestion_id="old", target="结论",
                              before=original, after="旧建议")
    real_write = report_suggestions._write_ledger

    def interrupt_after_ledger_removal(path, ledger):
        real_write(path, ledger)
        if ledger is None:
            raise KeyboardInterrupt("interrupt after same-body ledger removal")

    monkeypatch.setattr(report_suggestions, "_write_ledger", interrupt_after_ledger_removal)
    with pytest.raises(KeyboardInterrupt):
        report_suggestions.replace(pid, "综述", original)
    monkeypatch.setattr(report_suggestions, "_write_ledger", real_write)

    journal_path = next((knowledge.KB_ROOT / pid).glob("*.commit.json"))
    journal = json.loads(journal_path.read_text(encoding="utf-8"))
    recovered = report_suggestions.get(pid, "综述")
    assert recovered["body"] == original
    assert recovered["ledger"] is None
    assert journal["body_write_required"] is False
    assert journal["body_write_completed"] is True
    assert knowledge.note_body(pid, "综述") == original
    assert not list((knowledge.KB_ROOT / pid).glob("*.commit.json"))


def test_replace_body_cas_failure_preserves_external_body_and_journal(report_case, monkeypatch):
    _, pid, original = report_case
    report_suggestions.create(pid, "综述", suggestion_id="old", target="结论",
                              before=original, after="旧建议")
    real_upsert = knowledge.upsert_note

    def external_write_then_conflict(project_id, title, body, tags=None, *, expected_body=knowledge._UNSET):
        if body == "整篇新稿" and expected_body is not knowledge._UNSET:
            real_upsert(project_id, title, "外部并发稿", tags=["report"])
        return real_upsert(project_id, title, body, tags, expected_body=expected_body)

    monkeypatch.setattr(knowledge, "upsert_note", external_write_then_conflict)
    with pytest.raises(knowledge.NoteConflictError):
        report_suggestions.replace(pid, "综述", "整篇新稿", expected_body=original)
    monkeypatch.setattr(knowledge, "upsert_note", real_upsert)

    assert knowledge.note_body(pid, "综述") == "外部并发稿"
    assert list((knowledge.KB_ROOT / pid).glob("*.commit.json"))
    ledger_path = knowledge.KB_ROOT / pid / ".综述.suggestions.json"
    assert json.loads(ledger_path.read_text(encoding="utf-8"))["history"][0]["suggestion_id"] == "old"
    with pytest.raises(report_suggestions.ReportConflictError):
        report_suggestions.get(pid, "综述")
    assert knowledge.note_body(pid, "综述") == "外部并发稿"
    assert list((knowledge.KB_ROOT / pid).glob("*.commit.json"))


def test_journal_recovery_refuses_to_overwrite_external_body(report_case, monkeypatch):
    client, pid, original = report_case
    suggestion_id = _create(client, pid, original)
    real_write = report_suggestions._write_ledger

    def interrupt_after_accept(path, ledger):
        real_write(path, ledger)
        if ledger and len(ledger["history"]) == 2:
            raise KeyboardInterrupt("interrupt after accepted ledger")

    monkeypatch.setattr(report_suggestions, "_write_ledger", interrupt_after_accept)
    with pytest.raises(KeyboardInterrupt):
        report_suggestions.review(pid, "综述", suggestion_id, "accept")
    monkeypatch.setattr(report_suggestions, "_write_ledger", real_write)
    replacement = "用户外部编辑的新正文"
    knowledge.upsert_note(pid, "综述", replacement, tags=["report"])

    with pytest.raises(report_suggestions.ReportConflictError):
        report_suggestions.get(pid, "综述")
    assert knowledge.note_body(pid, "综述") == replacement
    assert client.get(f"/companion/report/{pid}/latest").status_code == 409


def test_latest_and_docx_recover_a_pending_commit_before_reading(report_case, monkeypatch):
    client, pid, original = report_case
    suggestion_id = _create(client, pid, original)
    real_write = report_suggestions._write_ledger

    def interrupt_after_accept(path, ledger):
        real_write(path, ledger)
        if ledger and len(ledger["history"]) == 2:
            raise KeyboardInterrupt("interrupt before body write")

    monkeypatch.setattr(report_suggestions, "_write_ledger", interrupt_after_accept)
    with pytest.raises(KeyboardInterrupt):
        report_suggestions.review(pid, "综述", suggestion_id, "accept")
    monkeypatch.setattr(report_suggestions, "_write_ledger", real_write)

    latest = client.get(f"/companion/report/{pid}/latest")
    assert latest.status_code == 200, latest.text
    assert latest.json()["body"] == "## 结论\n建议结论 [1]\n"
    exported = client.get(f"/companion/exports/{pid}/report", params={"title": "综述"})
    assert exported.status_code == 200, exported.text
    assert knowledge.note_body(pid, "综述") == latest.json()["body"]


@pytest.mark.parametrize("pending_titles", [("综述：A",), ("综述：A", "综述：B")])
def test_latest_recovers_all_pending_reports_before_selection(report_case, monkeypatch, pending_titles):
    client, pid, original = report_case
    base_path = knowledge.KB_ROOT / pid / "综述.md"
    base_lines = ["updated: 1999-01-01" if line.startswith("updated:") else line
                  for line in base_path.read_text(encoding="utf-8").splitlines()]
    base_path.write_text("\n".join(base_lines) + "\n", encoding="utf-8")
    bodies = {"综述：A": original, "综述：B": "较新的 B 报告\n"}
    for title, body in bodies.items():
        knowledge.upsert_note(pid, title, body, tags=["report"])
        path = knowledge.KB_ROOT / pid / f"{title}.md"
        updated = "2000-01-01" if title == "综述：A" else "2001-01-01"
        lines = [f"updated: {updated}" if line.startswith("updated:") else line
                 for line in path.read_text(encoding="utf-8").splitlines()]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        report_suggestions.create(pid, title, suggestion_id="pending", target="结论",
                                  before=body, after=f"{title} 已采纳")

    real_write = report_suggestions._write_ledger

    def interrupt_after_accept(path, ledger):
        real_write(path, ledger)
        if ledger and len(ledger["history"]) == 2:
            raise KeyboardInterrupt("interrupt after accepted ledger")

    monkeypatch.setattr(report_suggestions, "_write_ledger", interrupt_after_accept)
    for title in pending_titles:
        with pytest.raises(KeyboardInterrupt):
            report_suggestions.review(pid, title, "pending", "accept")
    monkeypatch.setattr(report_suggestions, "_write_ledger", real_write)

    latest = client.get(f"/companion/report/{pid}/latest")
    assert latest.status_code == 200, latest.text
    expected_title = pending_titles[-1]
    assert latest.json()["title"] == expected_title
    assert latest.json()["body"] == f"{expected_title} 已采纳"
    for title in pending_titles:
        assert knowledge.note_body(pid, title) == f"{title} 已采纳"
    assert not list((knowledge.KB_ROOT / pid).glob("*.commit.json"))


def test_full_report_generation_conflicts_instead_of_erasing_concurrent_review(report_case, monkeypatch):
    _, pid, original = report_case
    knowledge.upsert_note(pid, "综述：测试", original, tags=["report"])
    report_suggestions.create(pid, "综述：测试", suggestion_id="full-old", target="结论",
                              before=original, after="旧建议")
    continue_stream = asyncio.Event()

    async def slow_stream(*args, **kwargs):
        yield "新报告"
        await continue_stream.wait()
        yield "正文"

    monkeypatch.setattr(llm, "LLM_MOCK", False)
    monkeypatch.setattr(llm, "chat_stream", slow_stream)
    monkeypatch.setattr(report, "_cite_missing_sections", lambda intent, papers, body: (body, []))
    monkeypatch.setattr(report, "_counter_evidence", lambda intent, papers, body: (body, [], []))

    async def scenario():
        stream = report.stream_report(pid, type("Intent", (), {"topic": "测试"})(), [
            {"id": "p1", "title": "论文", "year": 2026, "abstract": "摘要"},
        ])
        event, _ = await anext(stream)
        assert event == "delta"
        report_suggestions.review(pid, "综述：测试", "full-old", "accept")
        continue_stream.set()
        return [item async for item in stream]

    events = asyncio.run(scenario())
    assert events[-1][0] == "error"
    assert "变化" in events[-1][1]["note"] or "冲突" in events[-1][1]["note"]
    assert knowledge.note_body(pid, "综述：测试") == "旧建议"


def test_note_replacement_is_atomic_when_process_is_interrupted(report_case, monkeypatch):
    _, pid, original = report_case
    path = knowledge.KB_ROOT / pid / "综述.md"
    before = path.read_bytes()

    def interrupt_replace(*args, **kwargs):
        raise KeyboardInterrupt("interrupt during atomic replace")

    monkeypatch.setattr(os, "replace", interrupt_replace)
    with pytest.raises(KeyboardInterrupt):
        knowledge.upsert_note(pid, "综述", "不能留下半篇", tags=["report"])
    assert path.read_bytes() == before
    assert not [item for item in path.parent.glob(".综述.md.*") if item.name != ".综述.md.lock"]


def _cross_process_lock_worker(root, attempted, entered):
    from pathlib import Path
    from companion import knowledge

    knowledge.KB_ROOT = Path(root)
    attempted.set()
    with knowledge.note_lock("cross-process", "综述"):
        entered.set()


def test_note_lock_excludes_another_process(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "knowledge")
    attempted = multiprocessing.Event()
    entered = multiprocessing.Event()
    process = multiprocessing.get_context("spawn").Process(
        target=_cross_process_lock_worker,
        args=(str(tmp_path / "knowledge"), attempted, entered),
    )
    with knowledge.note_lock("cross-process", "综述"):
        process.start()
        try:
            assert attempted.wait(5)
            assert not entered.wait(0.4)
        finally:
            if process.is_alive() and not attempted.is_set():
                process.terminate()
    try:
        assert entered.wait(5)
    finally:
        process.join(5)
        if process.is_alive():
            process.terminate()
            process.join(5)
    assert process.exitcode == 0


@pytest.mark.parametrize("tags", [["report"], None], ids=["report-tag", "omitted-tags"])
def test_knowledge_report_write_uses_report_transaction(report_case, tags):
    client, pid, original = report_case
    report_suggestions.create(pid, "综述", suggestion_id="old", target="结论",
                              before=original, after="旧建议")
    payload = {"title": "综述", "body": "普通笔记接口写入的新稿"}
    if tags is not None:
        payload["tags"] = tags

    response = client.post(f"/companion/knowledge/{pid}/note", json=payload)

    assert response.status_code == 200, response.text
    assert response.json()["note"] == "综述"
    assert knowledge.note_body(pid, "综述") == "普通笔记接口写入的新稿"
    note = client.get(f"/companion/knowledge/{pid}/note", params={"title": "综述"})
    assert note.status_code == 200
    assert "report" in note.json()["tags"]
    listed = client.get(f"/companion/knowledge/{pid}").json()["notes"]
    assert "report" in next(item for item in listed if item["note"] == "综述")["tags"]
    suggestions = client.get(f"/companion/report/{pid}/suggestions", params={"title": "综述"})
    assert suggestions.status_code == 200, suggestions.text
    assert suggestions.json()["ledger"] is None
    assert suggestions.json()["body"] == "普通笔记接口写入的新稿"
    latest = client.get(f"/companion/report/{pid}/latest")
    assert latest.status_code == 200, latest.text
    assert latest.json()["body"] == "普通笔记接口写入的新稿"


def test_knowledge_non_report_write_keeps_upsert_tag_semantics(report_case):
    client, pid, _ = report_case
    path = f"/companion/knowledge/{pid}/note"
    created = client.post(path, json={"title": "实验记录", "body": "第一版", "tags": ["memo", "keep"]})
    assert created.status_code == 200
    updated = client.post(path, json={"title": "实验记录", "body": "第二版"})
    assert updated.status_code == 200
    note = client.get(path, params={"title": "实验记录"})
    assert note.status_code == 200
    assert note.json()["body"] == "第二版"
    assert note.json()["tags"] == []


def _write_null_history_ledger(pid):
    ledger = knowledge.KB_ROOT / pid / ".综述.suggestions.json"
    ledger.write_text(json.dumps({"version": 1, "history": [None], "content": ""}), encoding="utf-8")


def test_null_history_ledger_is_server_error_on_read(report_case):
    client, pid, _ = report_case
    _write_null_history_ledger(pid)
    assert client.get(f"/companion/report/{pid}/suggestions", params={"title": "综述"}).status_code == 500


def test_null_history_ledger_is_server_error_on_write(report_case):
    client, pid, original = report_case
    _write_null_history_ledger(pid)
    response = client.post(f"/companion/report/{pid}/suggestions", params={"title": "综述"}, json={
        "suggestion_id": "new", "target": "结论", "before": original, "after": "新建议",
    })
    assert response.status_code == 500


def test_null_history_ledger_is_server_error_on_section_write(report_case):
    client, pid, _ = report_case
    _write_null_history_ledger(pid)
    response = client.post(f"/companion/report/{pid}/section", json={
        "title": "综述", "section": "结论", "persist": True,
    })
    assert response.status_code == 500


@pytest.mark.parametrize("conflict_kind", ["body", "ledger"])
def test_section_endpoint_maps_real_cas_conflicts_to_conflict(report_case, monkeypatch, conflict_kind):
    client, pid, original = report_case
    paper_memory.save_many(pid, [{"id": "p1", "title": "论文", "year": 2026, "abstract": "摘要"}])
    if conflict_kind == "body":
        _create(client, pid, original)
    started = threading.Event()
    release = threading.Event()

    async def slow_chat(*args, **kwargs):
        started.set()
        assert release.wait(5)
        return "## 结论\n慢速改写结论 [1]"

    monkeypatch.setattr(llm, "LLM_MOCK", False)
    monkeypatch.setattr(llm, "chat", slow_chat)
    result = {}

    def rewrite():
        result["response"] = client.post(f"/companion/report/{pid}/section", json={
            "title": "综述", "section": "结论", "persist": True,
        })

    worker = threading.Thread(target=rewrite)
    worker.start()
    assert started.wait(5)
    if conflict_kind == "body":
        knowledge.upsert_note(pid, "综述", "外部并发正文", tags=["report"])
        expected_body = "外部并发正文"
    else:
        concurrent = client.post(f"/companion/report/{pid}/suggestions", params={"title": "综述"}, json={
            "suggestion_id": "concurrent", "target": "结论", "before": original, "after": "并发建议",
        })
        assert concurrent.status_code == 200, concurrent.text
        expected_body = original
    release.set()
    worker.join(5)
    assert not worker.is_alive()
    assert result["response"].status_code == 409, result["response"].text
    assert knowledge.note_body(pid, "综述") == expected_body
    suggestions = client.get(f"/companion/report/{pid}/suggestions", params={"title": "综述"})
    assert suggestions.status_code == (409 if conflict_kind == "body" else 200)
    if conflict_kind == "ledger":
        assert suggestions.json()["ledger"]["history"][0]["suggestion_id"] == "concurrent"


def test_corrupt_report_storage_is_server_error_not_client_error(report_case):
    client, pid, _ = report_case
    ledger = knowledge.KB_ROOT / pid / ".综述.suggestions.json"
    ledger.write_text("{broken", encoding="utf-8")
    assert client.get(f"/companion/report/{pid}/suggestions", params={"title": "综述"}).status_code == 500
    assert client.get(f"/companion/report/{pid}/latest").status_code == 500
    assert client.get(f"/companion/exports/{pid}/report", params={"title": "综述"}).status_code == 500


def test_unknown_suggestion_is_not_found(report_case):
    client, pid, _ = report_case
    response = client.post(f"/companion/report/{pid}/suggestions/missing/review",
                           params={"title": "综述"}, json={"decision": "accept"})
    assert response.status_code == 404
