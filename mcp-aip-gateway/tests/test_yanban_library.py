"""研伴 B2 文献库经真实 stdio MCP → registry → AIP 的离线契约测试。

使用临时 SQLite 数据启动配置中的真实 yanban 上游；不启动 Companion HTTP，
不调用模型，也不访问网络。生产配置若仍指向 demo，本测试会因工具契约缺失而失败。
"""
from __future__ import annotations

import json
import sqlite3
import tomllib
from pathlib import Path

import pytest
from acps_sdk.amp import AccessEmitter, HeartbeatEmitter
from fastapi.testclient import TestClient

import gateway.partner as partner
from gateway.registry import McpRegistry

ROOT = Path(__file__).resolve().parents[1]
NOW = "2026-11-25T08:00:00+00:00"
SCHEMAS = {
    "library.search": {
        "type": "object", "additionalProperties": False,
        "properties": {
            "project_id": {"type": "string"}, "query": {"type": "string"},
            "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 10},
        },
        "required": ["project_id", "query"],
    },
    "library.get": {
        "type": "object", "additionalProperties": False,
        "properties": {"project_id": {"type": "string"}, "paper_id": {"type": "string"}},
        "required": ["project_id", "paper_id"],
    },
    "library.annotations": {
        "type": "object", "additionalProperties": False,
        "properties": {"project_id": {"type": "string"}, "paper_id": {"type": "string"}},
        "required": ["project_id"],
    },
}


def _seed_library(path: Path) -> None:
    with sqlite3.connect(path) as conn:
        conn.executescript("""
            CREATE TABLE projects (
                id TEXT PRIMARY KEY, user_id TEXT NOT NULL, name TEXT NOT NULL,
                state TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
            CREATE TABLE papers (
                id TEXT PRIMARY KEY, project_id TEXT NOT NULL, paper_json TEXT NOT NULL,
                status TEXT NOT NULL, user_feedback TEXT NOT NULL, relevance REAL,
                difficulty REAL, created_at TEXT NOT NULL
            );
            CREATE TABLE reader_annotations (
                id INTEGER PRIMARY KEY, project_id TEXT NOT NULL, filename TEXT NOT NULL,
                block_id TEXT NOT NULL, sentence_idx INTEGER NOT NULL, kind TEXT NOT NULL,
                note TEXT NOT NULL, anchor_sha TEXT NOT NULL, created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE reader_translations (
                project_id TEXT NOT NULL, filename TEXT NOT NULL, block_id TEXT NOT NULL,
                sentence_idx INTEGER NOT NULL, lang TEXT NOT NULL, source_sha TEXT NOT NULL,
                text TEXT NOT NULL, created_at TEXT NOT NULL,
                PRIMARY KEY (project_id, filename, block_id, sentence_idx, lang)
            );
            CREATE TABLE library_terms (
                id INTEGER PRIMARY KEY, project_id TEXT NOT NULL, term TEXT NOT NULL,
                translation TEXT NOT NULL, definition TEXT NOT NULL, source TEXT NOT NULL,
                paper_id TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            );
        """)
        conn.execute("INSERT INTO projects VALUES (?,?,?,?,?,?)",
                     ("project-a", "default", "契约项目", "DISCOVER", NOW, NOW))
        paper = {"id": "paper-a", "project_id": "project-a", "title": "Needle paper",
                 "abstract": "Graph RAG abstract", "custom": {"kept": [1, "完整字段"]}}
        conn.execute("INSERT INTO papers VALUES (?,?,?,?,?,?,?,?)",
                     ("paper-a", "project-a", json.dumps(paper, ensure_ascii=False),
                      "favorite", "值得精读", 0.875, 2.5, NOW))
        conn.execute("INSERT INTO reader_annotations VALUES (?,?,?,?,?,?,?,?,?,?)",
                     (1, "project-a", "paper-a.pdf", "block", 0, "view",
                      "Needle annotation", "sha", NOW, NOW))
        conn.execute("INSERT INTO reader_translations VALUES (?,?,?,?,?,?,?,?)",
                     ("project-a", "paper-a.pdf", "block", 0, "zh", "sha",
                      "Needle translation", NOW))
        conn.execute("INSERT INTO library_terms VALUES (?,?,?,?,?,?,?,?,?)",
                     (1, "project-a", "Needle term", "检索词", "术语解释", "user",
                      "paper-a", NOW, NOW))


def _configured_yanban_registry(tmp_path: Path, db_path: Path) -> McpRegistry:
    production = tomllib.loads((ROOT / "gateway" / "config.toml").read_text(encoding="utf-8"))
    spec = next(server for server in production["server"] if server["ns"] == "yanban")
    env = {**spec.get("env", {}), "YANBAN_DB_PATH": str(db_path), "LLM_MOCK": "1"}
    config = tmp_path / "yanban-only.toml"
    config.write_text(
        "[[server]]\n"
        + f'ns = {json.dumps(spec["ns"])}\n'
        + f'transport = {json.dumps(spec["transport"])}\n'
        + f'command = {json.dumps(spec["command"])}\n'
        + f'args = {json.dumps(spec["args"], ensure_ascii=False)}\n'
        + "env = {"
        + ", ".join(f"{json.dumps(key)} = {json.dumps(value, ensure_ascii=False)}"
                    for key, value in env.items())
        + "}\n"
        + "[gateway]\nprobe_interval_seconds = 30\n",
        encoding="utf-8",
    )
    return McpRegistry(config, "http://localhost:8021/rpc", partner.GATEWAY_AIC)


@pytest.fixture()
def yanban_client(tmp_path, monkeypatch):
    db_path = tmp_path / "library.db"
    _seed_library(db_path)
    registry = _configured_yanban_registry(tmp_path, db_path)
    monkeypatch.setattr(partner, "registry", registry)
    monkeypatch.setattr(partner, "access_emitter",
                        AccessEmitter(tmp_path / "access.jsonl", aic=partner.GATEWAY_AIC))
    monkeypatch.setattr(partner, "heartbeat",
                        HeartbeatEmitter(tmp_path / "heartbeat.jsonl", aic=partner.GATEWAY_AIC))
    with TestClient(partner.app) as client:
        yield client, registry


def _start(client: TestClient, task_id: str, tool: str, arguments: dict) -> dict:
    response = client.post("/rpc", json={
        "jsonrpc": "2.0", "id": task_id, "method": "rpc",
        "params": {"command": {
            "id": f"command-{task_id}", "type": "task-command", "command": "start",
            "senderRole": "leader", "senderId": "test", "taskId": task_id,
            "sentAt": NOW,
            "dataItems": [{"id": "input", "type": "text",
                           "text": json.dumps({"tool": tool, "arguments": arguments},
                                              ensure_ascii=False)}],
        }},
    })
    assert response.status_code == 200
    return response.json()["result"]


def _product_json(task: dict):
    assert task["status"]["state"] == "awaiting-completion", task
    return json.loads(task["products"][0]["dataItems"][0]["text"])


def test_configured_yanban_exposes_read_only_contract_and_serves_real_library(yanban_client):
    client, registry = yanban_client
    state = registry.states["yanban"]
    assert state.online and state.error == ""
    assert set(state.tools) == set(SCHEMAS)
    for name, schema in SCHEMAS.items():
        tool = state.tools[name]
        assert tool.input_schema == schema
        assert tool.annotations.model_dump(by_alias=True, exclude_none=True) == {
            "readOnlyHint": True, "destructiveHint": False,
            "idempotentHint": True, "openWorldHint": False,
        }

    acs = client.get("/acs").json()
    assert {skill["id"] for skill in acs["skills"]} == {
        f"yanban__{name}" for name in SCHEMAS
    }

    search = _product_json(_start(client, "library-search", "yanban__library.search", {
        "project_id": "project-a", "query": "needle", "limit": 10,
    }))
    assert {row["evidence_type"] for row in search} == {"paper", "annotation", "term"}
    assert all(row["paper_id"] == "paper-a" for row in search)

    paper = _product_json(_start(client, "library-get", "yanban__library.get", {
        "project_id": "project-a", "paper_id": "paper-a",
    }))
    assert paper["custom"] == {"kept": [1, "完整字段"]}
    assert paper["status"] == "favorite" and paper["user_feedback"] == "值得精读"
    assert paper["annotations"][0]["note"] == "Needle annotation"
    assert paper["translations"][0]["text"] == "Needle translation"
    assert paper["terms"][0]["term"] == "Needle term"

    annotations = _product_json(_start(client, "library-annotations", "yanban__library.annotations", {
        "project_id": "project-a", "paper_id": "paper-a",
    }))
    assert len(annotations) == 1 and annotations[0]["paper_id"] == "paper-a"


def test_library_contract_rejects_invalid_arguments_and_missing_project(yanban_client):
    client, _ = yanban_client
    cases = [
        ("limit-zero", "library.search", {"project_id": "project-a", "query": "needle", "limit": 0}),
        ("extra-field", "library.search", {"project_id": "project-a", "query": "needle", "write": True}),
        ("missing-paper", "library.get", {"project_id": "project-a"}),
        ("missing-project", "library.search", {"project_id": "missing", "query": "needle"}),
    ]
    for task_id, tool, arguments in cases:
        task = _start(client, task_id, f"yanban__{tool}", arguments)
        assert task["status"]["state"] == "failed", task
        assert not task.get("products")
