"""报告建议账本：持久化、可重放，采纳与回退只追加事件。"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from companion import db, exports, knowledge

_UNSET = object()


class ReportConflictError(ValueError):
    pass


class ReportStorageError(ValueError):
    pass


def _report_lock(project_id: str, title: str):
    return knowledge.note_lock(project_id, title)


def _report_paths(project_id: str, title: str, *, allow_missing: bool = False,
                  require_project: bool = True) -> tuple[Path, Path]:
    if require_project and db.get_conn().execute("SELECT 1 FROM projects WHERE id=?", (project_id,)).fetchone() is None:
        raise ValueError("项目不存在")
    notes = [note for note in knowledge.list_notes(project_id) if "report" in note["tags"]]
    selected = next((note for note in notes if note["note"] == title), None)
    name = selected["note"] if selected is not None else title
    if selected is None and not allow_missing:
        raise ValueError("报告不存在")
    note = knowledge.note_path(project_id, name)
    return note, note.with_name(f".{name}.suggestions.json")


def _journal_path(path: Path) -> Path:
    return path.with_name(f".{path.name}.commit.json")


def _read_ledger(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("建议账本格式错误")
        exports._replay(value)
        return value
    except (OSError, TypeError, ValueError) as exc:
        raise ReportStorageError(f"建议账本损坏: {exc}") from exc


def _write_json(path: Path, value: dict) -> None:
    payload = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    temp_name = ""
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f"{path.name}.", delete=False) as temp:
            temp_name = temp.name
            temp.write(payload)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, path)
    finally:
        if temp_name:
            Path(temp_name).unlink(missing_ok=True)


def _write_ledger(path: Path, ledger: dict | None) -> None:
    if ledger is None:
        path.unlink(missing_ok=True)
        return
    _write_json(path, ledger)


def _validate_ledger(ledger: dict | None) -> None:
    if ledger is not None:
        try:
            exports._replay(ledger)
        except (TypeError, ValueError) as exc:
            raise ReportStorageError(f"建议账本损坏: {exc}") from exc


def _recover(project_id: str, title: str, ledger_path: Path) -> None:
    journal_path = _journal_path(ledger_path)
    try:
        journal = json.loads(journal_path.read_text(encoding="utf-8"))
        ledger = journal["ledger"]
        body = journal["body"]
        old_body = journal["old_body"]
        old_ledger = journal["old_ledger"]
        rollback_if_unwritten = journal.get("rollback_if_unwritten") is True
        if not isinstance(body, str) or (old_body is not None and not isinstance(old_body, str)):
            raise ValueError("提交日志正文格式错误")
        body_write_required = journal.get("body_write_required", body != old_body)
        body_write_completed = journal.get("body_write_completed", False)
        if type(body_write_required) is not bool or type(body_write_completed) is not bool:
            raise ValueError("提交日志正文写入状态格式错误")
        _validate_ledger(ledger)
        _validate_ledger(old_ledger)
    except (OSError, KeyError, TypeError, ValueError, ReportStorageError) as exc:
        raise ReportStorageError(f"建议提交日志损坏，未自动覆盖报告: {exc}") from exc

    current = knowledge.note_body(project_id, title)
    if current not in (old_body, body):
        raise ReportConflictError("未完成提交期间报告正文被外部改写，已保留日志且未覆盖新稿")
    if rollback_if_unwritten and body_write_required and not body_write_completed and current == old_body:
        ledger, body = old_ledger, old_body
    _write_ledger(ledger_path, ledger)
    if current != body:
        knowledge.upsert_note(project_id, title, body, tags=["report"], expected_body=current)
    journal_path.unlink(missing_ok=True)


def _commit(project_id: str, title: str, ledger: dict | None, body: str, *,
            expected_body: str | None | object = _UNSET,
            expected_ledger: dict | None | object = _UNSET,
            rollback_if_unwritten: bool = False,
            require_project: bool = True) -> None:
    _, ledger_path = _report_paths(project_id, title, allow_missing=True,
                                   require_project=require_project)
    if _journal_path(ledger_path).exists():
        _recover(project_id, title, ledger_path)
    old_ledger = _read_ledger(ledger_path)
    old_body = knowledge.note_body(project_id, title)
    if expected_ledger is not _UNSET and old_ledger != expected_ledger:
        raise ReportConflictError("建议历史已在编辑期间变化，请刷新后重试")
    if expected_body is not _UNSET and old_body != expected_body:
        raise ReportConflictError("报告正文已在编辑期间变化，请刷新后重试")
    journal_path = _journal_path(ledger_path)
    body_write_required = body != old_body
    journal = {"ledger": ledger, "body": body,
               "old_ledger": old_ledger, "old_body": old_body,
               "rollback_if_unwritten": rollback_if_unwritten,
               "body_write_required": body_write_required,
               "body_write_completed": not body_write_required}
    _write_json(journal_path, journal)
    try:
        _write_ledger(ledger_path, ledger)
        if body_write_required:
            knowledge.upsert_note(project_id, title, body, tags=["report"], expected_body=old_body)
            journal["body_write_completed"] = True
            _write_json(journal_path, journal)
    except Exception:
        if not journal["body_write_completed"]:
            _write_ledger(ledger_path, old_ledger)
        raise
    journal_path.unlink(missing_ok=True)


def _get_locked(project_id: str, title: str, *, require_project: bool = True) -> dict:
    _note, path = _report_paths(project_id, title, require_project=require_project)
    if _journal_path(path).exists():
        _recover(project_id, title, path)
    ledger = _read_ledger(path)
    body = knowledge.note_body(project_id, title)
    if ledger is not None and exports._replay(ledger)[2] != body:
        raise ReportConflictError("报告正文已在账本之外变化，请重新生成报告或刷新后重试")
    return {"ledger": ledger, "body": body}


def recover_pending(project_id: str) -> None:
    for note in knowledge.list_notes(project_id):
        if "report" not in note["tags"]:
            continue
        title = note["note"]
        with _report_lock(project_id, title):
            _, path = _report_paths(project_id, title)
            if _journal_path(path).exists():
                _recover(project_id, title, path)


def get(project_id: str, title: str, *, require_project: bool = True) -> dict:
    with _report_lock(project_id, title):
        return _get_locked(project_id, title, require_project=require_project)


def create(project_id: str, title: str, *, suggestion_id: str, target: str,
           before: str, after: str, reason: str = "", actor: str = "") -> dict:
    with _report_lock(project_id, title):
        current = _get_locked(project_id, title)
        if before != current["body"]:
            raise ValueError("建议原稿与报告当前内容不一致")
        ledger = exports.create_suggestion(current["ledger"], suggestion_id=suggestion_id, target=target,
                                           before=before, after=after, reason=reason, actor=actor)
        _commit(project_id, title, ledger, current["body"])
        return {"ledger": ledger, "body": current["body"]}


def review(project_id: str, title: str, suggestion_id: str, decision: str, *,
           reviewer: str = "", comment: str = "") -> dict:
    with _report_lock(project_id, title):
        current = _get_locked(project_id, title)
        ledger = exports.review_suggestion(current["ledger"], suggestion_id, decision,
                                           reviewer=reviewer, comment=comment)
        body = ledger["content"] if decision == "accept" else current["body"]
        _commit(project_id, title, ledger, body)
        return {"ledger": ledger, "body": body}


def rollback(project_id: str, title: str, suggestion_id: str, *, actor: str = "") -> dict:
    with _report_lock(project_id, title):
        current = _get_locked(project_id, title)
        ledger = exports.rollback_suggestion(current["ledger"], suggestion_id, actor=actor)
        _commit(project_id, title, ledger, ledger["content"])
        return {"ledger": ledger, "body": ledger["content"]}


def replace(project_id: str, title: str, body: str, *,
            expected_body: str | None | object = _UNSET,
            expected_ledger: dict | None | object = _UNSET,
            require_project: bool = True) -> str:
    with _report_lock(project_id, title):
        _commit(project_id, title, None, body,
                expected_body=expected_body, expected_ledger=expected_ledger,
                rollback_if_unwritten=True, require_project=require_project)
        return knowledge._slug(title)
