"""跨语言接地桥（中文句 ↔ 英文摘要）的回归测试，全部在 LLM_MOCK 或桩化通道下，零真实调用。

要守的三件事：
① 拿不到桥（MOCK、抛错、格式不合）时行为必须与今天**逐字相同**——降级不许被读成"没依据"；
② 桥只能用来**找重合**，不能把没依据的句子洗成有依据（负例必须仍然 true_gap）；
③ 用了桥就要在输出里声明（`bilingual`），读数不许不知道自己拿的是哪把尺。
"""
import os

os.environ["LLM_MOCK"] = "1"

import pytest

import companion.db as db_module
import llm
from companion.literature import evidence

ZH = "这篇图神经网络方法在钓鱼检测上做到 92% 的准确率[1]，用的是公开数据集。"
EN = "This graph neural network method reaches 92% accuracy on phishing detection datasets [1]."

PHISH = {"title": "Graph features for phishing detection",
         "abstract": "We achieve 92% accuracy on the Urbuna phishing dataset using graph features."}
MARINE = {"title": "Coral reef classification with remote sensing",
          "abstract": "Sea temperature drives coral bleaching rates across the Great Barrier Reef."}


def stub_gloss(monkeypatch, items):
    """桩化那条翻译调用：返回固定 JSON，且不真的出门。"""
    monkeypatch.setattr(llm, "LLM_MOCK", False)

    async def fake_chat_json(prompt, **kw):
        return {"items": items}

    monkeypatch.setattr(llm, "chat_json", fake_chat_json)


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "test.db")
    db_module._CONN = None
    yield
    db_module._CONN = None


# ── 什么时候起桥 ──────────────────────────────────────────────────────
def test_needs_gloss_only_for_chinese_with_citations():
    assert evidence.needs_gloss(ZH)
    assert not evidence.needs_gloss(EN)                    # 英文产物走原路，历史读数不受影响
    assert not evidence.needs_gloss("这句话很长但没有角标也没有篇名，纯粹在讲处境。")
    assert not evidence.needs_gloss("短[1]")               # 太短不值得多一次调用
    assert not evidence.needs_gloss("")


def test_mock_and_failure_both_degrade_to_literal():
    """MOCK 下必须一个字都不改地等于不开桥。"""
    a = evidence.grounding_report(ZH, [PHISH])
    b = evidence.grounding_report(ZH, [PHISH], bilingual=True)
    assert a == b and b["bilingual"] is False


def test_bridge_failure_does_not_break_the_reading(monkeypatch):
    monkeypatch.setattr(llm, "LLM_MOCK", False)

    async def boom(prompt, **kw):
        raise llm.LLMError("通道挂了")

    monkeypatch.setattr(llm, "chat_json", boom)
    assert evidence.english_gloss([ZH]) == {}
    got = evidence.grounding_report(ZH, [PHISH], bilingual=True)
    assert got["cited_sentences"] == 1 and got["bilingual"] is False


# ── 桥的校验：只收能核对的形状 ────────────────────────────────────────
def test_gloss_drops_every_unusable_row(monkeypatch):
    stub_gloss(monkeypatch, [
        {"i": 0, "k": "phishing graph accuracy 92"},        # 合格
        {"i": 1, "k": "phishing detection"},                # 越界编号
        {"i": 0, "k": "钓鱼 检测"},                          # 非 ASCII（没翻）
        {"i": 0, "k": "accuracy"},                          # 词数下限以下
        {"i": 0, "k": " ".join(["word"] * 12)},             # 词数超上限
        {"i": "x", "k": "phishing graph"},                  # 编号不是整数
        "不是对象",
    ])
    got = evidence.english_gloss([ZH])
    assert got == {evidence.gloss_key(ZH): "phishing graph accuracy 92"}


def test_temperature_and_retries_are_pinned(monkeypatch):
    """桥是判定用的一条腿：温度必须 0，否则同一句两次翻出不同词面，读数不可复现。"""
    seen = {}

    monkeypatch.setattr(llm, "LLM_MOCK", False)

    async def capture(prompt, **kw):
        seen.update(kw)
        return {"items": [{"i": 0, "k": "phishing graph accuracy"}]}

    monkeypatch.setattr(llm, "chat_json", capture)
    evidence.english_gloss([ZH])
    assert seen.get("temperature") == 0.0 and seen.get("max_tokens") == 420


# ── 起桥之后判据往哪边走 ─────────────────────────────────────────────
def test_chinese_claim_becomes_grounded_only_via_bridge(monkeypatch):
    assert evidence.grounding_report(ZH, [PHISH])["true_gap"] == 1        # 瞎尺子：看不见依据
    stub_gloss(monkeypatch, [{"i": 0, "k": "phishing graph accuracy 92 urbuna"}])
    got = evidence.grounding_report(ZH, [PHISH], bilingual=True)
    assert got["bilingual"] is True
    assert got["grounded"] == 1 and got["true_gap"] == 0
    span = got["rows"][0]["span"]
    assert span["text"] in PHISH["abstract"]          # 片段必须逐字来自原文，不是模型的话
    assert span["paper"] == 0


def test_bridge_cannot_invent_grounding(monkeypatch):
    """翻了也没用：池子里没有那些词，结局照旧是没依据。这条防的是"翻译即接地"的假阳性。"""
    stub_gloss(monkeypatch, [{"i": 0, "k": "phishing graph accuracy 92 urbuna"}])
    got = evidence.grounding_report(ZH, [MARINE], bilingual=True)
    assert got["bilingual"] is True and got["true_gap"] == 1 and got["grounded"] == 0


def test_wrong_number_still_readable_as_misnumbered(monkeypatch):
    """[2] 挂错篇、依据在池子别处：桥把这类从 true_gap 里分出来，改指才有对象。"""
    stub_gloss(monkeypatch, [{"i": 0, "k": "coral bleaching sea temperature reef"}])
    claim = "海水温度上升导致大堡礁珊瑚白化率上升[2]，这套遥感分类方法也用上了。"
    literal = evidence.grounding_report(claim, [MARINE, PHISH])
    bridged = evidence.grounding_report(claim, [MARINE, PHISH], bilingual=True)
    assert literal["true_gap"] == 1
    assert bridged["misnumbered"] == 1 and bridged["true_gap"] == 0


def test_english_text_unaffected_by_the_flag(monkeypatch):
    stub_gloss(monkeypatch, [{"i": 0, "k": "should not be used"}])
    a = evidence.grounding_report(EN, [PHISH])
    b = evidence.grounding_report(EN, [PHISH], bilingual=True)
    assert a == b                                          # needs_gloss 为假 ⇒ 一次调用都不发


# ── 单一出处与端点 ───────────────────────────────────────────────────
def test_bridge_has_one_producer_only():
    src = os.path.join(os.path.dirname(evidence.__file__), "evidence.py")
    text = open(src, encoding="utf-8").read()
    assert text.count("def english_gloss(") == 1
    assert text.count("english_gloss(") == 2               # 定义 + grounding_report 里唯一调用点
    router = open(os.path.join(os.path.dirname(os.path.dirname(evidence.__file__)),
                               "api", "router.py"), encoding="utf-8").read()
    assert router.count("english_gloss(") == 1


def test_cite_context_endpoint_reports_the_bridge_state(client_isolated):
    from companion.memory import paper_memory
    pid = "cite-bl"
    paper_memory.save_many(pid, [dict(PHISH, id="p1")], status="recommended")
    body = {"project_id": pid, "claim": ZH, "paper_index": 1}
    r = client_isolated.post("/companion/cite/context", json=body)
    assert r.status_code == 200 and r.json()["found"] is False and r.json()["bilingual"] is False


def test_cite_context_actually_uses_the_bridge(client_isolated, monkeypatch):
    """光声明 bilingual 不够：端点必须真的把桥词喂进 best_spans（否则这条用户可见的路径没接上）。"""
    from companion.memory import paper_memory
    pid = "cite-bl2"
    paper_memory.save_many(pid, [dict(PHISH, id="p1")], status="recommended")
    stub_gloss(monkeypatch, [{"i": 0, "k": "phishing graph accuracy 92 urbuna"}])
    r = client_isolated.post("/companion/cite/context",
                             json={"project_id": pid, "claim": ZH, "paper_index": 1})
    body = r.json()
    assert body["bilingual"] is True and body["found"] is True
    assert body["spans"][0]["text"] in PHISH["abstract"]


@pytest.fixture()
def client_isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "cite.db")
    db_module._CONN = None
    from leader import app
    from fastapi.testclient import TestClient
    return TestClient(app)
