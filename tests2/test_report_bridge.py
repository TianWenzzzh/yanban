"""报告闸门接上跨语言桥（轮 174）。开桥的依据是 g179/g180：线上 12 份中文报告／174 带角标句里
**45—46 句（25.9—26.4%）是"字面尺判没依据、经桥才接得住"**，而经桥那把尺自己也会因池序轮转塌陷
（0.743 → 0.128，P6），说明它分得清"引的是哪一篇"。

这组测试锁三件事：
① 开桥的位置精确——改指（`clean_report_with_ledger`）与反证的选节/验收三处；
   **补引用闸门不开**：它的开火与验收条件都是 `cited_sentences`（数带角标的句子），纯字面判据，
   桥改不动它，在那儿开桥只是多花几次翻译调用（这条判断在分析文档 §4 与探针 P4 里都记过）；
② 拿不到桥（MOCK、通道失败）时行为必须与开桥之前**逐字相同**——降级不许改变判定；
③ 一次清洗只发**一份**桥词（不是逐句一次调用），英文产物一次都不发。
"""
from __future__ import annotations

import os
import pathlib
import re
import sys

os.environ["LLM_MOCK"] = "1"
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import llm                                        # noqa: E402
from companion.conversation import report         # noqa: E402
from companion.literature import evidence         # noqa: E402

SRC = pathlib.Path(report.__file__).read_text(encoding="utf-8")

# 纯中文的一句论断：字面尺两侧都不重合（除了角标指向本身），只有经桥才看得见依据在 [1]。
ZH_CLAIM = "这篇用图神经网络把网址字符串编码后训练分类器，钓鱼检测的准确率做到九成二 [2]。"
P_GRAPH = {"id": "a", "title": "Graph features for phishing detection", "year": 2023,
           "abstract": "We reach 92% accuracy on phishing detection by training a graph neural "
                       "network over URL string embeddings with a contrastive objective."}
P_CORAL = {"id": "b", "title": "Coral reef classification with remote sensing", "year": 2021,
           "abstract": "Sea surface temperature drives coral bleaching rates across the Great "
                       "Barrier Reef, measured with satellite remote sensing since 2019."}
POOL = [P_GRAPH, P_CORAL]
GLOSS = "graph neural network url string embedding accuracy"


def stub_gloss(monkeypatch, words: str = GLOSS):
    """桩化那条翻译调用：形状用 g177 从真实通道采到的那一种（i 是字符串、k 是数组）。"""
    monkeypatch.setattr(llm, "LLM_MOCK", False)

    async def fake_chat_json(prompt, **kw):
        n = len([l for l in prompt.splitlines() if l[:2].strip().rstrip(".").isdigit()])
        return {"items": [{"i": str(i), "k": words.split()} for i in range(n)]}

    monkeypatch.setattr(llm, "chat_json", fake_chat_json)


# ── ① 改指这一环：不开桥看不见，开了桥才改得对 ────────────────────────
def test_literal_ruler_cannot_see_the_support(monkeypatch):
    """负对照：同一句、同一池子，不开桥时角标一动不动（否则下面那条"经桥才改对"没有对照）。"""
    stub_gloss(monkeypatch)
    out, moved = evidence.renumber_citations(ZH_CLAIM, POOL)
    assert moved == 0 and out == ZH_CLAIM


def test_bridged_renumber_moves_the_marker_to_the_paper_that_supports_it(monkeypatch):
    stub_gloss(monkeypatch)
    out, moved = evidence.renumber_citations(ZH_CLAIM, POOL, bilingual=True)
    assert moved == 1, f"经桥看得见依据在 [1]，却没改指：{out}"
    assert "[1]" in out and "[2]" not in out


def test_mock_leaves_the_reading_exactly_as_before():
    """MOCK 下开不开桥必须逐字相同：取不到桥就是"照旧判"，不是"判成没依据"。"""
    a = evidence.renumber_citations(ZH_CLAIM, POOL)
    b = evidence.renumber_citations(ZH_CLAIM, POOL, bilingual=True)
    assert a == b == (ZH_CLAIM, 0)


def test_english_artifacts_send_no_gloss_call(monkeypatch):
    """英文产物走原路：needs_gloss 判假 ⇒ 一次翻译调用都不该发（历史读数不受影响）。"""
    calls = []
    monkeypatch.setattr(llm, "LLM_MOCK", False)

    async def spy(prompt, **kw):
        calls.append(prompt)
        return {"items": []}

    monkeypatch.setattr(llm, "chat_json", spy)
    en = "We reach 92% accuracy on phishing detection with a graph neural network [1]."
    evidence.renumber_citations(en, POOL, bilingual=True)
    assert calls == []


def test_one_clean_sends_exactly_one_gloss_batch(monkeypatch):
    """成本闸门：整份文本一次取词，不是逐句一次调用（三份句子一批走）。"""
    n = {"c": 0}
    real = evidence.english_gloss

    def counting(sents):
        n["c"] += 1
        return real(sents)

    monkeypatch.setattr(evidence, "english_gloss", counting)
    stub_gloss(monkeypatch)
    text = ZH_CLAIM + "\n" + ZH_CLAIM.replace("[2]", "[1]") + "\n" + ZH_CLAIM.replace("九成二", "九成三")
    evidence.renumber_citations(text, POOL, bilingual=True)
    assert n["c"] == 1, f"整份清洗发了 {n['c']} 次取词，应该是一次批量"


# ── ② 接线：报告路径真的把 bilingual 送到改指 ─────────────────────────
def test_clean_report_wires_the_bridge_to_renumber(monkeypatch):
    seen = {}

    def spy(text, papers, **kw):
        seen.update(kw)
        return text, 0

    monkeypatch.setattr(evidence, "renumber_citations", spy)
    report.clean_report_with_ledger(ZH_CLAIM, POOL)
    assert seen.get("bilingual") is True, f"报告清洗没把开桥的决定送到改指：{seen}"


def _func_body(head: str, nxt: str) -> str:
    i, j = SRC.index(f"def {head}("), SRC.index(f"def {nxt}(")
    return SRC[i:j]


def test_bilingual_declares_actual_usage_not_the_table(monkeypatch):
    """共用一份桥词之后，某一节可能一句都没用上——那节就不该自称"经跨语言核对"。
    （轮 174 首版按"表非空"声明，独立评审抓到逐节读数会虚报。）"""
    stub_gloss(monkeypatch)
    used = evidence.grounding_report(ZH_CLAIM, POOL, bilingual=True)
    assert used["bilingual"] is True and used["gloss_used"] == 1
    other = "这一节讲的是海水温度上升导致大堡礁珊瑚白化率上升[1]，遥感分类方法也用上了。"
    gm = evidence.english_gloss([ZH_CLAIM])                  # 表非空，但与这句无关
    got = evidence.grounding_report(other, POOL, gloss_map=gm)
    assert got["bilingual"] is False and got["gloss_used"] == 0, got


def test_counter_evidence_uses_one_ruler_on_both_sides():
    """选节、改前、改后三处必须共用**同一份**桥词：两侧口径不一致时，"新句没带依据"
    会被尺子换向读成进步；而每判一处就各取一份桥词，一次报告要多烧十次翻译调用
    （轮 174 首版就是这个形状，被 test_counter_evidence 的成本断言抓到）。"""
    body = _func_body("_counter_evidence", "rewrite_section")
    assert body.count("evidence.grounding_report(") == 3
    assert body.count("gloss_map=") == 3
    assert body.count("evidence.english_gloss(") == 2          # 整份一次 + 新写那句一次
    assert "bilingual=True" not in body
    assert "evidence.survey(sentence, papers)" in body          # 那一腿故意留在字面尺


def test_backfill_gate_stays_literal():
    """补引用闸门不许"顺手"开桥：它的条件是 cited_sentences（数带角标的句子），
    桥改不动这个数，开了只多花几次翻译调用。这条是"不许顺手治掉"型对照。"""
    body = _func_body("_cite_missing_sections", "_first_sentence")
    assert "bilingual" not in body
    assert body.count("grounding_report(") == 2             # 开火条件 + 复算验收


def test_bridge_has_a_single_cleaning_entry():
    """全仓只许**一处**"带桥的改指调用"（两处就会各自算一套改指数）。
    数的是调用点文本，不是"这个文件提没提到 bilingual"——后者会被同文件别处的开桥字样蒙过
    （首版就是这么写的，植入 Q1 之后它照样绿）。"""
    call = re.compile(r"renumber_citations\([^)]*bilingual\s*=\s*True[^)]*\)")
    skip = ("tests2", "snapshots", str(pathlib.Path("companion") / "literature" / "evidence.py"))
    hits = [(str(p.relative_to(ROOT)), m.group(0)) for p in ROOT.rglob("*.py")
            if not any(s in str(p.relative_to(ROOT)) for s in skip)
            for m in call.finditer(p.read_text(encoding="utf-8"))]
    assert len(hits) == 1, f"带桥的改指调用应恰好 1 处，实际 {hits}"
    assert hits[0][0] == str(pathlib.Path("companion") / "conversation" / "report.py"), hits
