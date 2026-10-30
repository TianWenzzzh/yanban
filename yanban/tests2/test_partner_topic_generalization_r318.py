# -*- coding: utf-8 -*-
"""轮 318：partner 侧主题抽取的通用形状与冻结留出回归。"""
from __future__ import annotations

import asyncio
import importlib.util
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from fixtures_topic_corpus import NEGATIVE  # noqa: E402


def _load_lp():
    path = pathlib.Path(__file__).resolve().parent.parent / "literature_partner.py"
    spec = importlib.util.spec_from_file_location("lp_under_test_r318", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lp = _load_lp()


def _topic(text: str) -> str:
    return asyncio.run(lp._extract_topic(text))


@pytest.mark.parametrize("text,want", [
    ("调研一下联邦学习的现状", "联邦学习"),
    ("研究大语言模型微调方法", "大语言模型微调"),
    ("看看 Transformer 综述", "Transformer"),
    ("讲讲图神经网络的文章", "图神经网络"),
    ("please find recent papers about federated learning", "federated learning"),
])
def test_known_health_check_gaps(text: str, want: str):
    assert _topic(text) == want


# 冻结留出：这些关键词不在 ops/topic_health_check.py 的 26 条矩阵中。
# 前五条覆盖与已知缺口相同的语法形状；后两条保护原本就正确的普通请求。
FROZEN_HOLDOUT = (
    ("调研一下因果推断的进展", "因果推断"),
    ("研究扩散模型蒸馏方法", "扩散模型蒸馏"),
    ("看看神经辐射场综述", "神经辐射场"),
    ("讲讲蛋白质结构预测的报告", "蛋白质结构预测"),
    ("please find recent papers about contrastive learning", "contrastive learning"),
    ("检索量子纠错相关的论文", "量子纠错"),
    ("弱监督语义分割", "弱监督语义分割"),
)


@pytest.mark.parametrize("text,want", FROZEN_HOLDOUT)
def test_frozen_holdout_shapes(text: str, want: str):
    assert _topic(text) == want


@pytest.mark.parametrize("text", [
    "研究现状",
    "看看综述",
    "讲讲论文的文章",
    "please find recent papers",
    "hello world",
    "Cora, CiteSeer, PubMed",
    "看下投稿须知",
])
def test_inputs_without_a_topic_stay_empty(text: str):
    assert _topic(text) == ""


@pytest.mark.parametrize("text", NEGATIVE)
def test_partner_layer_never_turns_a_registered_negative_into_a_topic(text: str):
    """共享抽取器的负例夹具必须在 partner 层同样成立，不能只把负例接在半条链上。"""
    assert _topic(text) == ""


@pytest.mark.parametrize("text,want", [
    ("调研一下案例研究", "案例研究"),
    ("看看综述写作方法", "综述写作"),
    ("研究一下方法", ""),
])
def test_tail_stripping_keeps_a_semantic_floor(text: str, want: str):
    assert _topic(text) == want


@pytest.mark.parametrize("text", [
    "帮我找研究论文", "帮我找研究资料", "帮我找研究文献", "帮我找研究",
    "我要看研究论文", "帮我找论文资料", "我要看学术报告",
])
def test_request_verb_plus_shell_never_becomes_a_topic(text: str):
    assert _topic(text) == ""


def test_request_verb_shell_cross_product_never_leaks_a_topic():
    """624 个“请求动词×壳词×句式”组合一次性钉住，防止逐词补洞。"""
    verbs = ("找", "看", "查", "搜", "讲", "说", "聊", "谈", "要", "给", "读", "选")
    shells = ("研究", "论文", "文献", "学术", "资料", "报告", "方法",
              "进展", "现状", "成果", "内容", "方向", "主题")
    leaks = []
    for verb in verbs:
        for shell in shells:
            for text in (f"帮我{verb}{shell}", f"帮我{verb}{shell}的论文",
                         f"我要{verb}{shell}", f"请{verb}{shell}"):
                got = _topic(text)
                if got:
                    leaks.append((text, got))
    assert not leaks, f"动词×壳词组合漏成主题：{leaks[:10]}"


@pytest.mark.parametrize("text,want", [
    ("帮我找研究联邦学习的论文", "联邦学习"),
    ("帮我找研究多智能体协作的论文", "多智能体协作"),
    ("我要看研究联邦学习的综述", "联邦学习"),
])
def test_research_after_a_request_verb_is_an_infinitive(text: str, want: str):
    assert _topic(text) == want


@pytest.mark.parametrize("text,want", [
    ("帮我找联邦学习的论文", "联邦学习"),
    ("帮我找多智能体协作的论文", "多智能体协作"),
    ("帮我找联邦学习的文献", "联邦学习"),
    ("帮我找联邦学习的综述", "联邦学习"),
    ("帮我找一下联邦学习的论文", "联邦学习"),
])
def test_find_verb_never_survives_into_the_topic(text: str, want: str):
    assert _topic(text) == want


@pytest.mark.parametrize("text", [
    "实证研究", "学习方法", "自然语言处理方法", "求和", "总和",
    "本体论", "本体学习", "本体对齐",
])
def test_pure_keywords_keep_lexical_suffixes(text: str):
    """体裁尾只可在明确请求语境中剥离，不能把纯关键词自身的词尾削掉。"""
    assert _topic(text) == text


def test_action_like_word_inside_bare_term_is_preserved():
    """纯关键词里的「做」是术语本身，不是可剥的请求前缀。"""
    assert _topic("做市商") == "做市商"


def test_request_like_word_inside_explicit_request_is_preserved():
    assert _topic("请检索研究型大学相关的论文 3 篇") == "研究型大学"


@pytest.mark.parametrize("pad", [1990, 1992, 1993, 1995])
def test_overlong_input_never_yields_a_half_term(pad: int):
    """超长输入只能在完整分句边界截断；跨边界术语宁可为空，不可送半截。"""
    assert _topic("准" * pad + "；主题是联邦学习与隐私保护") == ""


def test_overlong_input_without_a_boundary_is_empty():
    assert _topic("准" * 2100) == ""


def test_normalisation_rounds_are_capped(monkeypatch):
    """有界性用调用次数证明，不用墙钟：重复体裁尾不能按长度线性增加轮数。"""
    real = lp._REQUEST_TAIL

    def count_calls(repeats: int) -> int:
        calls = 0

        class CountingTail:
            def sub(self, pattern, value):
                nonlocal calls
                calls += 1
                return real.sub(pattern, value)

            def search(self, value):
                return real.search(value)

        monkeypatch.setattr(lp, "_REQUEST_TAIL", CountingTail())
        assert _topic("研究" + "现状" * repeats) == ""
        return calls

    small = count_calls(200)
    large = count_calls(800)
    assert small == large
    # 必须先证明载荷真的进入多轮剥离，否则空串首轮收敛会让断言空过。
    assert lp._MAX_TAIL_STRIPS < large <= 4 * lp._MAX_TAIL_STRIPS


def test_completion_selector_tolerates_an_empty_pool():
    assert lp._prefer_complete_candidate([]) == ""


@pytest.mark.parametrize("text", [
    "研究方法论", "研究型大学", "研究生教育", "研究范式", "研究设计",
    "研究假设", "研究热点", "研究框架", "研究样本", "研究质量", "研究经费",
])
def test_bare_keyword_whose_head_is_a_request_verb_is_not_truncated(text: str):
    """纯关键词以“研究”开头时，它是术语，不是“研究 + 宾语”。"""
    assert _topic(text) == text


def test_clean_candidate_wins_over_a_longer_still_shelled_one():
    assert _topic("调研联邦学习的现状和进展") == "联邦学习"


@pytest.mark.parametrize("text", [
    "Cora, CiteSeer, PubMed",
    "Cora/CiteSeer/PubMed",
    "Cora CiteSeer PubMed",
])
def test_english_enumerations_are_never_glued_into_one_topic(text: str):
    assert _topic(text) == ""


@pytest.mark.parametrize("text", [
    "keep on second thought",
    "let's focus on something else",
])
def test_english_sentence_without_a_research_topic_stays_empty(text: str):
    assert _topic(text) == ""


@pytest.mark.parametrize("text,want", [
    ("说说图神经网络的文章", "图神经网络"),
    ("聊聊联邦学习的现状", "联邦学习"),
    ("谈谈多智能体协作的方法", "多智能体协作"),
    ("了解一下联邦学习的进展", "联邦学习"),
])
def test_synonym_request_verbs_behave_like_the_matrix_verbs(text: str, want: str):
    assert _topic(text) == want


@pytest.mark.parametrize("text,want", [
    ("看一下联邦学习的现状", "联邦学习"),
    ("帮我查查联邦学习", "联邦学习"),
])
def test_split_verb_fragments_are_not_left_in_the_topic(text: str, want: str):
    assert _topic(text) == want


def test_prefer_complete_candidate_prefers_the_term_not_the_shell():
    assert lp._prefer_complete_candidate(
        ["方法论", "研究方法论"], "研究方法论") == "研究方法论"
    assert lp._prefer_complete_candidate(
        ["型大学", "研究型大学"], "研究型大学") == "研究型大学"
    assert lp._prefer_complete_candidate(
        ["联邦学习", "联邦学习的现状和"], "调研联邦学习的现状和进展") == "联邦学习"
    assert lp._prefer_complete_candidate(
        ["大语言模型", "大语言模型 微调"], "研究大语言模型 微调方法") == "大语言模型"
    assert lp._prefer_complete_candidate(
        ["模型", "该模型"], "该模型") == "模型"


@pytest.mark.xfail(strict=True, reason="共享 capture 仍把“搜索”当请求动词；本轮不动共享正则")
def test_bare_term_starting_with_request_verb_is_a_known_shared_gap():
    assert _topic("搜索算法") == "搜索算法"


# ── 轮 318 部署后补测：长句回退通道（叮当式自然语言）────────────────────
# 现场：公网 mTLS 实测「帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展」
#      → 主题空 → 调用方收到「请补充研究主题」。R317 与 R318 行为逐字一致 ⇒ 既有缺口。
# 判据：以**请求动词为锚点**、到**第一个虚词边界**（在/对/的/方法…）为止的那段实词。


@pytest.mark.parametrize("text,want", [
    ("帮我查一下联邦学习在医疗数据上的隐私保护有哪些最新进展", "联邦学习"),
    ("我想了解图神经网络在交通流量预测中的应用情况", "图神经网络"),
    ("找几篇讲扩散模型在图像生成上怎么用的论文", "扩散模型"),
    ("请帮我查一下强化学习在机器人控制中的应用论文", "强化学习"),
])
def test_long_sentence_falls_back_to_the_verb_object(text: str, want: str):
    """长句里按“动词锚点 + 虚词边界”切出术语核心。"""
    assert _topic(text) == want


@pytest.mark.parametrize("text,want", [
    # 既有行为必须逐字不变（回退通道只在前面的通道都失败时才生效）
    ("请调研一下联邦学习的现状", "联邦学习"),
    ("讲讲图神经网络的文章", "图神经网络"),
    ("帮我找联邦学习的论文", "联邦学习"),
    ("请研究大语言模型微调方法", "大语言模型微调"),
    ("看看综述写作方法", "综述写作"),
    ("检索多智能体协作相关的论文 3 篇", "多智能体协作"),
    ("主题：多智能体协作，请检索相关论文 3 篇", "多智能体协作"),
    ("please find recent papers about federated learning", "federated learning"),
])
def test_long_sentence_fallback_does_not_change_existing_behaviour(text: str, want: str):
    assert _topic(text) == want


@pytest.mark.parametrize("text", [
    "我想发一篇论文",
    "研究一下方法",
    "只回一句：你现在能正常工作吗？不要检索。",
    "帮我找研究论文",
    "组会汇报应该讲哪些内容",
    "送外审的时候专家会不会觉得工作量不够",
])
def test_long_sentence_fallback_never_invents_a_topic(text: str):
    """回退通道不得把人话当主题（负例必须仍然为空）。"""
    assert _topic(text) == ""


def test_long_sentence_fallback_prefers_the_earliest_verb_anchor():
    """位置优先于长度：句子里有多个动词时取最靠前的锚点。

    「找几篇讲扩散模型在图像生成上怎么用的论文」——锚点「找」切出的是带动词的残串，
    锚点「讲」切出的才是「扩散模型」；剥掉残留动词后取后者。
    """
    assert _topic("找几篇讲扩散模型在图像生成上怎么用的论文") == "扩散模型"


def test_long_sentence_where_the_old_channel_already_answers_is_not_touched():
    """老通道已经答对的形状，回退通道不得插手（冻结后已签字的行为一律不动）。

    「检索一下大语言模型做代码生成的评测方法有哪些」——老通道给「代码生成」，
    这是既有行为（共享语料里 `capture_topic` 的期望是另一个口径，但 partner 层
    一直给这个，且已签字）⇒ 回退通道不得把它改成「大语言模型」。
    """
    assert _topic("检索一下大语言模型做代码生成的评测方法有哪些") == "代码生成"
    assert _topic("老师让我先看看图神经网络的综述") == "图神经网络的综述"
    assert _topic("我打算调研一下强化学习的样本效率") == "强化学习的样本效率"
