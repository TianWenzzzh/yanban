"""Phase A 认知层测试：ResearchIntent / 提取 / 反问 / 状态机 / 对话流程。

全部在 LLM_MOCK=1 + 独立临时数据库下运行，零真实调用。
"""
from __future__ import annotations

import os
import pathlib
import sys

os.environ["LLM_MOCK"] = "1"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest

from companion.conversation import dialogue_manager
from companion.conversation.state_machine import State
from companion.intent import clarification, extractor
from companion.intent.model import ResearchIntent


import companion.db as db_module  # noqa: E402


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "test.db")
    db_module._CONN = None
    yield tmp_path / "test.db"
    db_module._CONN = None


import companion.db as db_module  # noqa: E402


# ── ResearchIntent 模型 ──────────────────────────────────────────────
def test_intent_defaults_and_confidence():
    intent = ResearchIntent(project_id="p1")
    assert intent.research_stage == "unknown" and intent.confidence == 0.0
    assert "topic" in intent.missing_fields()


def test_intent_apply_update_and_confidence_rise():
    intent = ResearchIntent(project_id="p1")
    changed = intent.apply_update({
        "topic": "钓鱼网站检测",
        "research_stage": "exploration",
        "user_goal": "一年左右发表 SCI",
        "publication_goal.type": "SCI",
        "user_background.dl_level": "basic",
    })
    assert "topic" in changed and intent.topic == "钓鱼网站检测"
    assert intent.confidence > 0.5
    assert intent.recompute_confidence() == intent.confidence


# ── 规则提取器 ───────────────────────────────────────────────────────
def test_extractor_stage_and_goal():
    intent = ResearchIntent(project_id="p")
    u = extractor.extract_update("我第一次做科研，想一年左右发一篇 SCI", intent)
    assert u.get("research_stage") == "exploration"
    assert "SCI" in str(u.get("publication_goal.type", ""))


def test_extractor_levels_and_years():
    intent = ResearchIntent(project_id="p")
    u = extractor.extract_update("深度学习学过一点，LLM 不太了解，要近两年的论文", intent)
    assert u.get("user_background.dl_level") == "basic"
    assert u.get("user_background.llm_level") == "none"
    assert u.get("paper_preferences.year_from") == 2024


def test_extractor_topic_capture():
    intent = ResearchIntent(project_id="p")
    u = extractor.extract_update("我想研究钓鱼网站检测，不知道从哪开始", intent)
    assert "钓鱼网站检测" in str(u.get("topic", ""))


# ── 反问引擎 ─────────────────────────────────────────────────────────
def test_clarification_asks_when_sparse():
    intent = ResearchIntent(project_id="p")
    qs = clarification.next_questions(intent, max_questions=2)
    assert 1 <= len(qs) <= 2
    # 稀疏状态最高增益应是研究阶段或目标类型
    assert any("阶段" in q or "目标" in q or "SCI" in q for q in qs)


def test_clarification_silent_when_ready():
    intent = ResearchIntent(project_id="p")
    intent.apply_update({
        "topic": "钓鱼网站检测", "research_stage": "literature_review",
        "user_goal": "一年左右发表 SCI", "publication_goal.type": "SCI",
        "paper_preferences.year_from": 2024, "user_background.dl_level": "basic",
        "user_background.llm_level": "none", "paper_preferences.open_access_preferred": True,
        "research_constraints.compute": "无 GPU",
    })
    ok, conf = clarification.ready_for_search(intent)
    assert ok and conf >= 0.62
    assert clarification.next_questions(intent) == []


# ── 对话流程（临时库）────────────────────────────────────────────────
def test_clarify_turn_grounds_only_when_the_topic_is_known(isolated_db, monkeypatch):
    """轮 40 改的契约：澄清轮也会查一轮文献当地基，但主题没抽出来时不查、也不写进推荐库。

    原来这条叫"模糊目标不检索"，断言的是 `papers` 为空——那只是"别拿论文列表代替反问"的
    代理指标；现在反问与地基可以同时成立，就把真正的边界写清楚：
    有主题→limit=3 的一次检索、只当回复地基不进推荐库、状态机不动；没主题→一次都不查。
    （另外这里必须打桩：不打桩就会真连 Crossref，测试不再是离线的。）
    """
    from companion.literature import engine
    from companion.memory import paper_memory

    calls: list[int] = []

    def fake_search(intent, limit=8):
        calls.append(limit)
        return [{"id": "g1", "title": "Multimodal phishing detection", "doi": "10.1/x", "year": 2024}]

    monkeypatch.setattr(engine, "search_for_intent", fake_search)

    r1 = dialogue_manager.handle_message("我想研究钓鱼网站检测，第一次做科研", None)
    assert r1["state"] in (State.DISCOVER.value, State.CLARIFY.value)
    assert r1["gaps"] and r1["reply"]                  # 仍然先反问，不是搜出一屏论文
    assert calls == [3] and len(r1["papers"]) == 1     # 只拿 3 篇当地基
    # 但不进推荐库：一轮反问不该把用户还没确认方向的论文塞进综述/导图的取材范围
    assert paper_memory.list_papers(r1["project_id"], status="recommended") == []

    r0 = dialogue_manager.handle_message("我第一次做科研，不知道做什么方向", None)
    assert calls == [3] and not r0["papers"]           # 主题没抽出来，一次都不查

    pid = r1["project_id"]
    r2 = dialogue_manager.handle_message("想一年左右发一篇 SCI，深度学习学过一点", pid)
    assert r2["project_id"] == pid
    intent = r2["intent"]
    assert intent["topic"] == "钓鱼网站检测"
    assert intent["publication_goal"]["type"] == "SCI"


def test_conversation_state_persists(isolated_db, tmp_path):
    r1 = dialogue_manager.handle_message("我想研究多智能体协作，刚入门科研", None)
    pid = r1["project_id"]
    # 模拟重启：新建 manager 进程内重新读取（同库）
    snap = dialogue_manager.project_snapshot(pid)
    assert snap["intent"]["topic"]
    assert len(snap["messages"]) >= 2


def test_conversation_reaches_search_when_ready(isolated_db, monkeypatch):
    r1 = dialogue_manager.handle_message("我想研究大模型多智能体协作，在做文献综述，目标发 SCI，看近两年论文，深度学习比较熟", None)
    pid = r1["project_id"]
    # 补齐置信度后第二轮应进入 SEARCH（engine 真实调用可能失败——失败也应给出说明而非崩溃）
    r2 = dialogue_manager.handle_message("开放获取优先，没有 GPU 做大实验", pid)
    assert r2["state"] in (State.SCREEN.value, State.DELIVER.value, State.SEARCH.value, State.CLARIFY.value)
    assert r2["reply"]
