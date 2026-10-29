# -*- coding: utf-8 -*-
"""轮 316：外部 Leader 的**槽位**主题抽取（真触发源是线上实测，不是设计偏好）。

起因（2026-10-29 线上，梧桐平台叮当编排那一跳红了）：
  外部 Leader 发来的任务原文几乎都写成「主题：X」「X主题」「主题是X」「「X」主题」，
  而伙伴的规则通道只会**按词序抓** ⇒ 抓到的是「相关的论文」「论文」「检索」这类泛化尾巴。
  线上实测读数（`https://47.95.252.83:8443/rpc`，身份绑定客户端，真发任务）：

    「请检索主题相关的论文 10 篇」      → 主题「相关的论文」   送库 `related papers`
    「主题：钓鱼网站，请检索相关论文」    → 主题「相关」        送库 `相关`
    「请检索「钓鱼网站」主题的论文」      → 主题「论文」        送库 `论文`
    「检索钓鱼网站主题的论文 10 篇」      → 主题「论文」        送库 `论文`
    「请就钓鱼网站这一主题检索 10 篇论文」 → 主题「检索」       送库 `information retrieval …`

  ⇒ 调用方看到的永远是同一个泛词，"不管问什么，回来的都是主题"。

本文件钉住两件事：
  · 槽位值优先——标记词（主题/题目/研究方向/课题/关键词）紧邻的那个值才是真主题；
  · 泛化尾巴不算主题——「相关的论文」剥掉壳之后不剩实词 ⇒ 宁可反问主题，也不送一个泛词去检索
    （这是产品「宁缺毋造」那条口径在槽位这一层的延伸，不是新口味）。

🔴 边界（不许越界）：
  · 「主题模型」「主题发现」这类**复合真术语**必须照旧可用（壳词只在**剥完不剩东西**时才判否）；
  · 真主题带「的文献」这种尾巴时，**送去检索的**要剥干净（「钓鱼网站相关的文献」→「钓鱼网站」），
    但真术语的尾巴不许被剥（「实证研究」不许变成「实证」）。
"""
from __future__ import annotations

import asyncio
import importlib.util
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))


def _load_lp():
    path = pathlib.Path(__file__).resolve().parent.parent / "literature_partner.py"
    spec = importlib.util.spec_from_file_location("lp_under_test_r316", str(path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _topic(text: str) -> str:
    lp = _load_lp()
    return asyncio.run(lp._extract_topic(text))


def test_B12_slot_value_wins_over_the_generic_tail():
    """槽位标记词旁边的值就是真主题；不许被按词序抓到的泛化尾巴顶掉。"""
    assert _topic("主题：钓鱼网站，请检索相关论文 10 篇") == "钓鱼网站"
    assert _topic("请检索「钓鱼网站」主题的论文 10 篇") == "钓鱼网站"
    assert _topic("研究主题是钓鱼网站，请找 10 篇论文") == "钓鱼网站"
    assert _topic("检索主题为钓鱼网站的相关文献 10 篇") == "钓鱼网站"
    assert _topic("请就钓鱼网站这一主题检索 10 篇论文") == "钓鱼网站"
    assert _topic("检索钓鱼网站主题的论文 10 篇") == "钓鱼网站"


def test_B12_a_topic_without_a_real_value_is_refused():
    """标记词后面没跟实词 ⇒ 宁缺毋造，反问主题；绝不送「相关的论文」去检索。"""
    assert _topic("请检索主题相关的论文 10 篇") == ""


def test_B12_plain_topics_keep_working():
    """不许因为多了槽位这一层就把原本就对的几条弄坏。"""
    assert _topic("检索钓鱼网站相关的论文 3 篇") == "钓鱼网站"
    assert _topic("检索多智能体协作的文献 5 篇") == "多智能体协作"
    assert _topic("检索：RAG 与 Agent 方向的文献 5 篇") == "RAG 与 Agent"


def test_B12_composite_real_terms_are_not_shell_words():
    """「主题模型」「主题发现」这类复合真术语必须照旧可用（壳词只在剥完不剩东西时才判否）。

    🔴 边界要钉的是「**不许被槽位切碎**」：「主题」在复合真术语里是真术语的一部分，
    槽位那一层若不要求显式分隔符就会把它劈开（「主题模型」→「模型」）。
    另注：「主题发现相关的文献」被抽成「现相关的文献」是**既有**的产品窗口行为，
    不在本轮范围内（轮 311 已记录过同一类：把「主题」判成壳词后顶上来的换成了另一截）。
    """
    assert _topic("检索主题建模的文献 5 篇") == "主题建模"
    assert "主题模型" in _topic("检索主题模型相关的文献 5 篇")


def test_B12_a_refusal_still_refuses():
    """钉住轮 301 那条：不许因为真 GLM 在场就把「不要检索」编成一个合法主题。"""
    assert _topic("只回一句：你现在能正常工作吗？不要检索。") == ""
