"""轮 106 P1：反证注入闸门——料只能来自原文，改完必须用同一把尺复算。

走 `build_report` 完整产品路径（不是直接调私有函数），并带一条
「模型只说换了词、没挂编号」的退回测试：闸门不许被话糊过去。
"""
import os

os.environ["LLM_MOCK"] = "1"  # 与同目录其它测试一致：import 期定值

import pytest

import companion.db as db_module
import companion.knowledge as knowledge
from companion.conversation import report
from companion.intent.model import ResearchIntent

ABS1 = ("We forecast photovoltaic output with a hybrid LSTM model trained on two years "
        "of interval data. However, nonstationarity and protracted cloud transients "
        "remain unresolved in operational photovoltaic dispatch across seasons.")
ABS2 = ("A transformer variant reduces forecast error for distributed energy resources "
        "and reports stable behaviour on several public benchmark series each year.")
ABS3 = ("A feature selection study for building load prediction with gradient boosting "
        "shows consistent gains on measured datasets at fifteen minute granularity.")
ABS4 = ("A review of uncertainty quantification for renewable generation summarises "
        "conformal intervals and argues calibration matters more than sharpness.")

PAPERS = [
    {"id": "a1", "title": "Hybrid LSTM photovoltaic forecasting", "abstract": ABS1, "year": 2024},
    {"id": "a2", "title": "Transformer forecasting of energy series", "abstract": ABS2, "year": 2024},
    {"id": "a3", "title": "Feature selection for building load prediction", "abstract": ABS3, "year": 2023},
    {"id": "a4", "title": "Uncertainty quantification for renewable generation", "abstract": ABS4, "year": 2023},
]


def _skeleton() -> str:
    """每节都带一条 [n]，让补引用闸门不触发，只有反证注入这一道会调模型。"""
    return "\n\n".join(f"## {s}\n这类做法在光伏预测里被反复使用 [1]。多数基准上误差下降 [2][3][4]。"
                       for s in report.SECTIONS)


@pytest.fixture()
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(db_module, "DB_PATH", tmp_path / "t.db")
    monkeypatch.setattr(knowledge, "KB_ROOT", tmp_path / "kb")
    db_module._CONN = None
    yield
    db_module._CONN = None


def _run(isolated, monkeypatch, reply: str, papers=None):
    import llm

    papers = PAPERS if papers is None else papers
    calls: list[str] = []

    async def fake(prompt, **kw):
        calls.append(prompt)
        if "这一节现在的样子" in prompt:
            return reply
        return _skeleton()

    async def fake_stream(prompt, **kw):
        for chunk in (_skeleton()[:400], _skeleton()[400:]):
            if chunk:
                yield chunk

    monkeypatch.setattr(llm, "LLM_MOCK", False)
    monkeypatch.setattr(llm, "chat", fake)
    monkeypatch.setattr(llm, "chat_stream", fake_stream)
    out = report.build_report("projCE", ResearchIntent(project_id="projCE", topic="光伏功率预测"), papers)
    return out, calls


def test_limitation_sentence_reaches_the_prompt_verbatim(isolated, monkeypatch):
    out, calls = _run(isolated, monkeypatch,
                      "nonstationarity 与 protracted cloud transients 至今未被解决 [1]。"
                      "这类做法在光伏预测里被反复使用 [1]。多数基准上误差下降 [2][3][4]。")
    assert out["ok"]
    assert len(calls) == 1, f"反证注入只许一次模型调用，实得 {len(calls)}"
    # 递给模型的必须是原文那句，连编号一起——不是「你去谈谈争议」这种空话
    assert "However, nonstationarity and protracted cloud transients" in calls[0]
    assert "[1]" in calls[0]
    assert out["sections_counterev"], "改成了就要如实上报"
    head = out["sections_counterev"][0]
    first = report._first_sentence(dict(report.split_sections(out["body"]))[head])
    assert "nonstationarity" in first and "[1]" in first


def test_gate_rejects_a_rewrite_without_the_citation(isolated, monkeypatch):
    """🔴 模型只换了说法、没挂上那篇的编号 → 必须整节退回，不能算「补了反证」。"""
    out, calls = _run(isolated, monkeypatch,
                      "这套办法其实也有做不到的地方，未来还需要更多验证。"
                      "这类做法在光伏预测里被反复使用 [2]。多数基准上误差下降 [3][4]。")
    assert out["ok"]
    assert len(calls) == 1
    assert out["sections_counterev"] == []
    for head, text in report.split_sections(out["body"]):
        if head and head not in report.LOCKED_SECTIONS:
            assert "做不到的地方" not in text, "被拒的改写不许留在正文里"


def test_gate_stays_shut_when_no_paper_admits_a_limitation(isolated, monkeypatch):
    """池子里没有否定/局限原文时，闸门必须一言不发——不许编一个分歧出来。"""
    calm = [dict(p, abstract=p["abstract"].replace(
        "However, nonstationarity and protracted cloud transients remain unresolved in operational photovoltaic dispatch across seasons.",
        "Besides, the model tracks seasonal variation closely on the studied benchmarks."))
        for p in PAPERS]
    out, calls = _run(isolated, monkeypatch, "随便写点什么 [1]。", calm)
    assert out["ok"]
    assert out["sections_counterev"] == []
    assert sum("库里核对" in c for c in calls) == 0, "没有素材就不该发起那一次调用"


def test_first_sentence_extraction():
    assert report._first_sentence("短句。第二句够长够长够长够长够长。") == "第二句够长够长够长够长够长。"
    assert report._first_sentence("") == ""
    assert report._first_sentence("只有一句且足够长的一段话用于核对。") == "只有一句且足够长的一段话用于核对。"
