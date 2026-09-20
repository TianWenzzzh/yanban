"""一键综述报告（轮 20）：硬闸门、知识库落盘、双链回指与 API。"""
from __future__ import annotations

import os
import pathlib
import sys

os.environ["LLM_MOCK"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest

from fastapi.testclient import TestClient

import companion.db as db_module
import companion.knowledge as knowledge
from companion.conversation import mentor, report
from companion.intent.model import ResearchIntent
from companion.memory import paper_memory

PAPERS = [
    {"id": "p1", "title": "Visual Phishing Detection with CLIP", "year": 2022, "doi": "10.1/x",
     "abstract": "We use CLIP to embed URLs and train a classifier on 50000 phishing pages."},
    {"id": "p2", "title": "A Survey of Multi-Agent LLM Systems", "year": 2024,
     "abstract": "This survey reviews 120 papers on multi-agent LLM systems."},
]


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "test.db")
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    db_module._CONN = None
    from leader import app
    return TestClient(app)


def _intent() -> ResearchIntent:
    return ResearchIntent(project_id="projX", topic="多模态钓鱼检测")


def test_clean_report_drops_invented_titles_and_out_of_range_anchors():
    text = "这篇工作用了 CLIP [1]。《不存在的论文标题》非常厉害 [2]。顺带提一下 [9]。"
    out = report.clean_report(text, PAPERS)
    assert "不存在的论文标题" not in out          # 整句剔除（宁可少说，不可编造）
    assert "[1]" in out                          # 范围内的角标保留，能跳到论文卡
    assert "[9]" not in out                      # 只有 2 篇，越界角标是幻觉


def test_system_prompt_forbids_invention_and_fixes_anchor_format():
    assert "禁止编造" in report.SYSTEM and "[n]" in report.SYSTEM
    assert "不要 emoji" in report.SYSTEM


def test_mock_report_is_degraded_marked_and_links_every_paper(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    out = report.build_report("projX", _intent(), PAPERS)
    assert out["ok"] and out["degraded"] and out["papers"] == 2
    assert out["body"].startswith(mentor.DEGRADE_PREFIX)
    for p in PAPERS:
        assert f"[[论文：{p['title']}]]" in out["body"]
    assert set(report.SECTIONS) <= set(out["sections"])


def test_report_lands_in_vault_and_paper_note_backlinks_it(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    out = report.build_report("projX", _intent(), PAPERS)
    assert knowledge.get_note("projX", out["title"]) is not None
    assert out["title"] in knowledge.backlinks("projX", f"论文：{PAPERS[0]['title']}")
    assert pathlib.Path(tmp_path / "kb" / "projX" / f"{out['note_name']}.md").exists()


def test_report_without_papers_refuses(tmp_path, monkeypatch):
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    out = report.build_report("projEmpty", _intent(), [])
    assert out["ok"] is False and "论文" in out["note"]


def test_prompt_carries_matrix_block_and_section_contract():
    matrix = {"columns": [("method", "方法"), ("limitation", "局限")],
              "rows": [{"title": PAPERS[0]["title"], "cells": {"method": "用 CLIP 嵌入 URL", "limitation": "未知"}}]}
    prompt = report.build_prompt(_intent(), PAPERS, matrix)
    assert "跨论文对比表" in prompt and "用 CLIP 嵌入 URL" in prompt
    assert "方法对比" in prompt and "研究空白" in prompt
    assert PAPERS[1]["title"] in prompt            # 论文原文一起进上下文
    assert report.matrix_block(None) == ""


def test_normalize_sections_renames_near_miss_and_reports_missing():
    body = ("## 研究背景与问题\n钓鱼网站…\n\n## 工作分类\n两类…\n\n"
            "## 方法对比\n差异…\n\n## 引用论文\n- [[论文：X]]")
    out, missing = report.normalize_sections(body)
    assert "## 相关工作分类" in out                      # 模型简写的小节名被改回契约名
    assert missing == ["研究空白与可切入方向", "下一步建议"]  # 真缺的两节如实上报
    assert "（这一节没写出来，需要补）" in out
    assert "## 引用论文" in out                          # 非契约小节不动


def test_report_endpoint_requires_papers(client):
    pid = client.post("/companion/project", json={"name": "空报告"}).json()["project_id"]
    r = client.post(f"/companion/report/{pid}")
    assert r.status_code == 400 and "论文" in r.json()["detail"]


def test_report_endpoint_writes_note(client):
    pid = client.post("/companion/project", json={"name": "综述"}).json()["project_id"]
    client.post("/companion/chat", json={"user_text": "我想做多模态钓鱼网站检测，第一次做科研", "project_id": pid})
    paper_memory.save_many(pid, PAPERS)
    r = client.post(f"/companion/report/{pid}")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["title"].startswith("综述：") and data["degraded"] is True
    assert data["used_matrix"] is False            # 没先跑对比表 → 如实报告没用上
    assert knowledge.get_note(pid, data["title"]) is not None


def test_report_endpoint_reuses_cached_matrix_without_new_llm_call(client, tmp_path, monkeypatch):
    from companion.literature import matrix
    monkeypatch.setattr(matrix, "MATRIX_DIR", tmp_path / "matrix")
    pid = client.post("/companion/project", json={"name": "综述+表"}).json()["project_id"]
    client.post("/companion/chat", json={"user_text": "我想做多模态钓鱼网站检测", "project_id": pid})
    paper_memory.save_many(pid, PAPERS)
    assert matrix.build_matrix(pid, PAPERS)["rows"]      # 先建表（MOCK → 全「未知」，但已入缓存）
    r = client.post(f"/companion/report/{pid}")
    assert r.status_code == 200 and r.json()["used_matrix"] is True


def test_report_endpoint_404_for_unknown_project(client):
    assert client.post("/companion/report/does-not-exist").status_code == 404
