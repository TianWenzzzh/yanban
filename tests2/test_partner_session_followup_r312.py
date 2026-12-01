# -*- coding: utf-8 -*-
"""轮 312 第十段 —— 队长 §5 用例 09：跨轮的「改年份 / 续找 / 总结上一批」要接得上上一轮。

机制（`literature_partner.py` 的会话表）判的是四件事，每件各一条正向：
  S0 不带会话时行为逐字等于轮 311（篇数默认 10、认不出主题就反问）；
  S1 同 sessionId、换了 taskId、这句里没有新主题但点明了年份窗 ⇒ 沿用上轮主题 + **新**年份窗 + 篇数不加量；
  S2 「再多给 3 篇」⇒ 沿用主题，篇数＝上一轮 + 3，并如实报"相对上一批新增几条、重复几条"；
  S3 「总结一下上一批」⇒ **不再发检索**，只复述已发出去那份清单（条数／年份跨度／来源分布／条目）；
  S4 换一个 sessionId ⇒ 不串用别人的上一轮；换主题 ⇒ 显式断开，第三轮接的是新主题。
S5/S6 钉住「复述靠的是 `sources._fmt` 真发出来的行形状」这条耦合：桩的返回值由 `_fmt` 生成，
   所以 `_fmt` 一改排版，这里就会数不到条目而红——手写样串就看不见这件事。
S7 是「记录被抹掉后不假装记得」：`_sessions.clear()` 如今把内存与 Partner 本地卷一起抹＝重部署且卷销毁，
   之后同一 sessionId 的追加句要说**没有记录**，不许编主题。
S8 是我自己引入的新风险：继承说明那句会被外部网关原样并回下一轮，必须被回声分层摘干净。
S10/S11（P1-A，2026-11-01）：会话记录落 Partner 本地 SQLite——`put` 之后换一个新 store 重开（≈ 容器重建、
   持久卷还在）仍读得到上一轮；过期与超容量两支各自会咬。C1 用「ttl 拉到无穷／cap 拉到很大」证明
   这两支不是恒真，即 S11 里的 None 与 2 是判据在咬，不是读路径根本读不到。
S12 是 P1-A 自己引入的新风险：落盘以后「盘坏」成了一条可达路径，那一发仍要正常检索，
   追加句要说没有记录——把盘坏做成 500 等于用持久化换掉可用性。
I1–I4 是植入，逐条把机制改坏，要求对应正向判据必须红（闸门不许装饰）。I4 把 `put` 改成空操作 ⇒ 重开必须
   读不到，这条同时证明**判据读的是盘而不是内存**（`_session_peek` 只走本地库）。

🔴 全程零网络、零模型调用：`lp._search` 打桩，`_glm_review` 不进这几条路径。
"""
from __future__ import annotations

import asyncio
import importlib.util
import pathlib
import re
import sys
import time
import uuid

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

import sources                                               # noqa: E402
from acps_sdk.aip import TextDataItem                        # noqa: E402
from acps_sdk.aip.aip_base_model import TaskCommand          # noqa: E402
from companion.intent.extractor import year_range as _yr     # noqa: E402


def _load_lp():
    spec = importlib.util.spec_from_file_location("lp_under_test_r312sess", str(ROOT / "literature_partner.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lp = _load_lp()

TOPIC_A = "钓鱼网站检测"
TOPIC_B = "多智能体协作"


@pytest.fixture(autouse=True)
def _clean_sessions():
    """会话表有两层（内存句柄＋Partner 本地 SQLite）：`_sessions.clear()` 把两层一起抹，
    所以每例前后都清得干净，否则用例之间会互相「记得」。"""
    lp._sessions.clear()
    yield
    lp._sessions.clear()


def _cmd(text: str, task_id: str | None = None, session_id: str | None = None) -> TaskCommand:
    kw = {"type": "task-command", "id": "c-" + uuid.uuid4().hex[:8],
          "sentAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
          "senderRole": "leader", "senderId": "1.2.156.3088.1.1.LDR001.LDR001.1.0002",
          "command": "start", "taskId": task_id or ("t-" + uuid.uuid4().hex[:8]),
          "dataItems": [TextDataItem(text=text)]}
    if session_id is not None:
        kw["sessionId"] = session_id
    return TaskCommand(**kw)


def _list_md(titles, years, venue="Crossref", doi_prefix="10.1000"):
    """造一份**由产品自己的排版函数**产出的清单（不是手写样串，理由见模块 docstring 的 S5/S6）。"""
    papers = [{"title": t, "authors": ["A. Author", "B. Bee"], "year": y, "venue": venue,
               "doi": f"{doi_prefix}.{i}", "citations": 7} for i, (t, y) in enumerate(zip(titles, years), 1)]
    return "## 检索结果\n" + "\n".join(sources._fmt(papers, venue))


def _search_stub(monkeypatch, md_by_call):
    """桩：记下每一发的 (topic, limit, year_range)，按调用次序给回清单文本。"""
    calls: list[tuple] = []

    async def fake(topic: str, limit: int, year_range=None) -> str:
        calls.append((topic, limit, year_range))
        md = md_by_call[min(len(calls) - 1, len(md_by_call) - 1)]
        return md if isinstance(md, str) else md(topic)

    monkeypatch.setattr(lp, "_search", fake)
    return calls


def _text_of(result) -> str:
    items = (result.products or [])[0].dataItems if result.products else result.status.dataItems
    return items[0].text


# ── S0：没有会话记录时，行为逐字等于轮 311 ─────────────────────────────────────
def test_S0_first_turn_keeps_the_r311_shape(monkeypatch):
    calls = _search_stub(monkeypatch, [_list_md(["Paper One"], [2021])])
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献", session_id="s-r312-s0"), None))
    assert calls == [(TOPIC_A, 10, None)], f"没写篇数就该是轮 311 那个 10：{calls}"
    calls.clear()
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 4 篇", session_id="s-r312-s0b"), None))
    assert calls == [(TOPIC_A, 4, None)], calls


def test_S0b_no_topic_and_no_session_still_asks_for_topic(monkeypatch):
    calls = _search_stub(monkeypatch, [_list_md(["Paper One"], [2021])])
    got = asyncio.run(lp.on_start(_cmd("你现在能正常工作吗？不要检索。", session_id=None), None))
    assert not calls, f"认不出主题却去检索了：{calls}"
    assert got.status.state == "awaiting-input"
    assert "请补充研究主题" in got.status.dataItems[0].text


# ── S1：跨 taskId 的同会话改年份 ───────────────────────────────────────────────
def test_S1_year_only_followup_inherits_topic_with_new_window(monkeypatch):
    two = _list_md(["Phishing site detection", "URL ranking"], [2019, 2024])
    calls = _search_stub(monkeypatch, [two, two])
    sid = "s-r312-s1"
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 5 篇", task_id="t-s1-a", session_id=sid), None))
    assert calls[-1] == (TOPIC_A, 5, None)
    got = asyncio.run(lp.on_start(_cmd("改成近三年的", task_id="t-s1-b", session_id=sid), None))

    topic, limit, yr = calls[-1]
    assert len(calls) == 2, f"追加句没有触发第二发检索：{calls}"
    assert topic == TOPIC_A, f"主题没继承：{topic}"
    assert yr == _yr("近三年") and yr is not None, f"年份窗没按这句走：{yr}"
    assert limit == 5, f"只换年份不许顺手加量：{limit}"
    text = _text_of(got)
    assert "沿用上一轮主题" in text and "这一句里没有新主题" in text, text
    assert TOPIC_A in text


# ── S2：续找要加量，并如实报新增/重复 ─────────────────────────────────────────
def test_S2_more_followup_grows_limit_and_reports_overlap(monkeypatch):
    first = _list_md(["Alpha", "Beta", "Gamma"], [2020, 2021, 2022])
    second = _list_md(["Alpha", "Beta", "Delta", "Epsilon"], [2020, 2021, 2023, 2024])
    calls = _search_stub(monkeypatch, [first, second])
    sid = "s-r312-s2"
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 3 篇", task_id="t-s2-a", session_id=sid), None))
    got = asyncio.run(lp.on_start(_cmd("再多给 4 篇", task_id="t-s2-b", session_id=sid), None))

    assert calls[-1][0] == TOPIC_A and calls[-1][1] == 7, f"续找篇数＝上一轮+点明数：{calls[-1]}"
    text = _text_of(got)
    assert "相对上一批：本轮 4 条，新增 2 条，重复 2 条" in text, text


# ── S3：总结上一批＝复述，不再发检索 ──────────────────────────────────────────
def test_S3_summarize_restates_the_delivered_list_without_a_new_search(monkeypatch):
    md = _list_md(["Alpha paper", "Beta paper", "Gamma paper"], [2019, 2023, 2023])
    calls = _search_stub(monkeypatch, [md])
    sid = "s-r312-s3"
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 3 篇", task_id="t-s3-a", session_id=sid), None))
    assert len(calls) == 1
    got = asyncio.run(lp.on_start(_cmd("总结一下上一批", task_id="t-s3-b", session_id=sid), None))

    assert len(calls) == 1, f"复述这一发不该再检索：{calls}"
    text = _text_of(got)
    assert "本轮没有再发检索" in text, text
    assert "共 3 条" in text, text
    for t in ("Alpha paper", "Beta paper", "Gamma paper"):
        assert t in text, f"条目 {t} 没被复述出来：{text}"
    assert "2019—2023，2 个不同年份" in text, text
    assert "Crossref 3 条" in text, text
    assert TOPIC_A in text, "复述要说清这是哪一主题的上一批"


def test_S4_other_session_does_not_steal_the_previous_turn(monkeypatch):
    md = _list_md(["Alpha", "Beta"], [2020, 2021])
    calls = _search_stub(monkeypatch, [md, md])
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 5 篇", task_id="t-s4-a", session_id="s-r312-A"), None))
    got = asyncio.run(lp.on_start(_cmd("改成近三年的", task_id="t-s4-b", session_id="s-r312-B"), None))

    assert len(calls) == 1, f"别的会话的追加句去查了：{calls}"
    text = got.status.dataItems[0].text
    assert "没有上一轮记录" in text, text
    assert TOPIC_A not in text, f"把 A 会话的主题递给了 B 会话：{text}"


def test_S4b_topic_switch_breaks_inheritance_then_follows_the_new_one(monkeypatch):
    md = _list_md(["Alpha", "Beta"], [2020, 2021])
    calls = _search_stub(monkeypatch, [md, md, md])
    sid = "s-r312-s4b"
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 5 篇", task_id="t-1", session_id=sid), None))
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_B}的文献 2 篇", task_id="t-2", session_id=sid), None))
    assert calls[1] == (TOPIC_B, 2, None), f"换题后不许把上一轮的窗/量带过来：{calls[1]}"
    asyncio.run(lp.on_start(_cmd("再多给 3 篇", task_id="t-3", session_id=sid), None))
    assert calls[2] == (TOPIC_B, 5, None), f"第三轮该接新主题而不是最初那个：{calls[2]}"

    # B 线 P0：直接钉产品提取器的六轮改题序列，避免伙伴继承逻辑掩盖规则通道缺陷。
    from companion.intent import extractor
    from companion.intent.model import ResearchIntent

    assert extractor.capture_topic("我想研究一下大模型幻觉") == "大模型幻觉"
    assert extractor.capture_topic("我想研究一下钓鱼网站检测") == "钓鱼网站检测"
    long_topic = "超长上下文大模型检索增强生成与知识图谱融合"
    assert extractor.capture_topic(f"我想研究{long_topic}") == long_topic
    assert extractor.capture_topic("我想研究一段式语音识别") == "一段式语音识别"
    assert extractor.capture_topic("我想研究一点法参数辨识") == "一点法参数辨识"
    assert extractor.capture_topic("我想研究研究方法的改进") == "研究方法的改进"
    assert extractor.capture_topic("题目是研究方法的改进") == "研究方法的改进"
    assert extractor.capture_topic("我想研究否定识别") == "否定识别"
    assert extractor.capture_topic("我想研究把图像改成文本的方法") == "把图像改成文本的方法"
    assert extractor.capture_topic("我想研究把主题模型改成可解释模型的方法") == "把主题模型改成可解释模型的方法"
    for text in (
        "我不是想研究联邦学习",
        "我并不想研究联邦学习",
        "我以前不想研究联邦学习",
        "我不再想研究联邦学习",
        "我不打算再研究联邦学习",
        "我没再想研究联邦学习",
        "不打算研究联邦学习",
        "我想研究的不是联邦学习",
        "我的主题不是联邦学习",
        "题目未定",
        "题目尚未最终确定",
        "题目不确定",
        "我不会研究联邦学习",
        "我不会去研究联邦学习",
        "我没有计划研究联邦学习",
        "题目改成大模型幻觉",
        "将题目改成大模型幻觉",
        "题目待定",
        "主题仍没变",
        "我的主题没变",
        "换个方向，研究联邦学习",
        "其实我想换个方向，研究联邦学习",
        "我想研究问题还没定",
        "课题未定",
        "把课题改为钓鱼网站检测",
        "我想把课题改为钓鱼网站检测",
        "把主题改成大模型幻觉",
        "把课题改为 2023 年以后的工作",
        "我想研究：把课题改为钓鱼网站检测",
        "先把课题改为钓鱼网站检测",
        "我想先把课题改为钓鱼网站检测",
        "我想研究：先把课题改为钓鱼网站检测",
    ):
        assert extractor.capture_topic(text) == "", f"否定/未定题或动作壳被误捕：{text} -> {extractor.capture_topic(text)}"
    def unexpected_topic_model_call(_text):
        raise AssertionError("否定、未定题或动作壳不应调用主题模型")
    monkeypatch.setattr(extractor, "llm_topic", unexpected_topic_model_call)
    empty_intent = ResearchIntent(project_id="p-b-p0-empty-action-shell")
    for text in (
        "把课题改为钓鱼网站检测",
        "我并不想研究联邦学习",
        "我以前不想研究联邦学习",
        "我不再想研究联邦学习",
        "我不打算再研究联邦学习",
        "我没再想研究联邦学习",
        "换个方向，研究联邦学习",
        "其实我想换个方向，研究联邦学习",
        "把主题改成大模型幻觉",
        "把课题改为 2023 年以后的工作",
        "把课题改为钓鱼网站检测，谢谢",
        "我想研究：把课题改为钓鱼网站检测",
        "先把课题改为钓鱼网站检测",
        "我想先把课题改为钓鱼网站检测",
        "我想研究：先把课题改为钓鱼网站检测",
        "题目尚未最终确定",
        "题目不确定",
        "我不会研究联邦学习",
        "我不会去研究联邦学习",
        "我没有计划研究联邦学习",
        "题目改成大模型幻觉",
        "将题目改成大模型幻觉",
        "题目待定",
        "我的主题没变",
    ):
        update = extractor.extract_update(text, empty_intent)
        assert "topic" not in update, f"空主题时动作壳被误写成主题：{text} -> {update}"
    assert extractor.capture_topic("我想研究" + "题" * 161 + "方向") == ""
    for core_length in (159, 160):
        core = "题" * core_length
        assert extractor.capture_topic(f"我想研究{core}方向") == core
    assert extractor.capture_topic("我想研究一下" + "题" * 160) == "题" * 160
    prefixed_topic = "超长上下文大模型检索增强生成与知识图谱融合及其在医疗问答中的应用"
    assert extractor.capture_topic(f"题目是{prefixed_topic}") == prefixed_topic
    assert extractor.capture_topic("题目定为联邦学习") == "联邦学习"
    assert extractor.capture_topic("题目是" + "题" * 160) == "题" * 160
    assert extractor.capture_topic("题目是" + prefixed_topic * 6) == ""
    assert extractor.capture_topic("题目是" + "联邦学习方向" + "题" * 155) == ""
    assert extractor.capture_topic("题目是" + "研究" + "题" * 159) == ""
    monkeypatch.setattr(extractor, "_today_year", lambda: 2027)
    followup = ResearchIntent(project_id="p-b-p0-followup")
    turns = (
        "我想研究大模型幻觉",
        "帮我看看这个方向能不能做",
        "今天天气怎么样",
        "我想研究检索增强生成在医疗问答里的效果，检索增强生成",
        "那换个年份，只看 2023 年以后的工作，检索增强生成",
        "我想研究大模型幻觉",
    )
    updates = []
    seen = []
    for text in turns:
        update = extractor.extract_update(text, followup)
        updates.append(update)
        followup.apply_update(update)
        seen.append(followup.topic)
    assert seen == [
        "大模型幻觉",
        "大模型幻觉",
        "大模型幻觉",
        "检索增强生成在医疗问答里的效果",
        "检索增强生成在医疗问答里的效果",
        "大模型幻觉",
    ], f"六轮主题被错误覆盖或丢失：{seen}"
    assert all("topic" not in updates[i] for i in (1, 2, 4)), updates
    assert followup.paper_preferences.year_from == 2023
    assert followup.paper_preferences.year_to == 2027

    explicit = extractor.extract_update("其实我想研究联邦学习", followup)
    assert explicit.get("topic") == "联邦学习", explicit
    explicit = extractor.extract_update("那我想研究联邦学习", followup)
    assert explicit.get("topic") == "联邦学习", explicit
    prefixed_explicit = extractor.extract_update("好的，那我想研究联邦学习", followup)
    assert prefixed_explicit.get("topic") == "联邦学习", prefixed_explicit
    negated_topic = extractor.extract_update("我想研究否定识别", followup)
    assert negated_topic.get("topic") == "否定识别", negated_topic
    for switch_text in (
        "我要研究钓鱼网站检测",
        "我准备研究钓鱼网站检测",
        "我想重点研究联邦学习",
        "题目是联邦学习",
        "我现在想研究联邦学习",
        "我还想研究大模型幻觉",
        "我想研究的主题没变，后来我准备研究钓鱼网站检测",
    ):
        switched = extractor.extract_update(switch_text, followup)
        expected = ("大模型幻觉" if switch_text == "我还想研究大模型幻觉" else "联邦学习" if switch_text in ("我想重点研究联邦学习", "题目是联邦学习", "我现在想研究联邦学习") else "钓鱼网站检测")
        assert switched.get("topic") == expected, (switch_text, switched)
    latest_switch = extractor.extract_update("我想研究联邦学习，后来我准备研究大模型幻觉", followup)
    assert latest_switch.get("topic") == "大模型幻觉", latest_switch
    latest_capture = "我想研究联邦学习，再想研究大模型幻觉"
    assert extractor.capture_topic(latest_capture) == "大模型幻觉"
    assert extractor.extract_update(latest_capture, followup).get("topic") == "大模型幻觉"
    colon_capture = "我想研究：把主题模型改成可解释模型的方法"
    assert extractor.capture_topic(colon_capture) == "把主题模型改成可解释模型的方法"
    assert extractor.extract_update(colon_capture, followup).get("topic") == "把主题模型改成可解释模型的方法"
    for switch_text in ("想研究大模型幻觉", "然后想研究大模型幻觉"):
        switched = extractor.extract_update(switch_text, followup)
        assert switched.get("topic") == "大模型幻觉", (switch_text, switched)
    subjectless_latest = extractor.extract_update("我想研究联邦学习，然后想研究大模型幻觉", followup)
    assert subjectless_latest.get("topic") == "大模型幻觉", subjectless_latest
    unchanged = extractor.extract_update("我想研究的主题没变", followup)
    assert "topic" not in unchanged, unchanged
    assert extractor.capture_topic("我想研究的主题没变") == ""
    for unchanged_text in (
        "我想研究原来的方向",
        "我想研究的主题没有变",
        "我想研究的问题没有变化",
        "我想研究的主题仍没变",
        "我想研究的主题目前没变",
        "我想研究的主题没发生变化",
        "我想研究的主题没换",
        "我准备研究的主题仍没变",
        "我要研究的主题没发生变化",
        "我的主题没变",
    ):
        unchanged = extractor.extract_update(unchanged_text, followup)
        assert "topic" not in unchanged, f"未改题却覆盖旧主题：{unchanged_text} -> {unchanged}"
        assert extractor.capture_topic(unchanged_text) == "", unchanged_text
    problem_led = extractor.extract_update("我想研究问题驱动的药物重定位", followup)
    assert problem_led.get("topic") == "问题驱动的药物重定位", problem_led
    later_clause = extractor.extract_update("我想研究一下，但具体方向还没定；我打算研究联邦学习", followup)
    assert later_clause.get("topic") == "联邦学习", later_clause

    for text in (
        "把主题改成大模型幻觉",
        "把课题改为钓鱼网站检测",
        "换个方向，研究联邦学习",
        "其实我想换个方向，研究联邦学习",
        "其实我想研究的问题没变",
        "将题目改成大模型幻觉",
        "我不会去研究联邦学习",
        "题目待定",
        "我的主题没变",
        "把课题改为 2023 年以后的工作",
        "我想研究一下，但具体方向还没定",
        "我打算研究一下，方向还没定",
    ):
        update = extractor.extract_update(text, followup)
        assert "topic" not in update, f"改题动作壳被误写成主题：{text} -> {update}"


def test_unchanged_topic_never_calls_the_model_even_without_a_prior_topic(monkeypatch):
    from companion.intent import extractor
    from companion.intent.model import ResearchIntent

    def unexpected_model_call(_text):
        raise AssertionError("未改题语句不应调用主题模型")

    monkeypatch.setattr(extractor, "llm_topic", unexpected_model_call)
    for text in (
        "我想研究的主题没变",
        "我还想研究的主题没变",
        "我想研究的主题没变。",
        "我想研究的主题没变，谢谢",
        "我想研究原来的方向",
        "我想研究的主题没有变",
        "我想研究的问题没有变化",
        "我想研究的主题仍没变",
        "我想研究的主题目前没变",
        "我想研究的主题没发生变化",
        "我想研究的主题没换",
        "我准备研究的主题仍没变",
        "我要研究的主题没发生变化",
        "主题仍没变",
        "题目未定",
        "题目待定",
        "我的主题不是联邦学习",
        "我没有计划研究联邦学习",
        "我的主题没变",
        "我不会去研究联邦学习",
        "将题目改成大模型幻觉",
    ):
        update = extractor.extract_update(text, ResearchIntent(project_id="p-b-p0-unchanged-empty"))
        assert "topic" not in update, (text, update)
        assert extractor.capture_topic(text) == "", (text, extractor.capture_topic(text))


# ── S5/S6：复述靠的是 `_fmt` 真发出来的形状 ────────────────────────────────────
def test_S5_digest_reads_the_shipped_entry_shape(monkeypatch):
    """正向对照：桩给的是 `_fmt` 真产出的文本，摘取尺必须逐条数得出来。"""
    md = _list_md(["Alpha", "Beta", "Gamma"], [2019, 2024, 2024])
    assert lp._titles_of(md) == ["Alpha", "Beta", "Gamma"], "条目行形状与 `_fmt` 不再一致"
    details = lp._ENTRY_DETAIL.findall(md)
    assert [d[0] for d in details] == ["2019", "2024", "2024"], details
    assert all(d[2].strip() == "Crossref" for d in details), details


def test_S6_empty_list_is_reported_as_empty_not_invented():
    """上一发是综述提纲（没有清单）时，复述那支不许报出「共 0 条」假装做了事。"""
    prior = {"t": time.monotonic(), "topic": TOPIC_A, "year": None, "limit": 5,
             "skill": "yanban.literature.review-framework", "list_md": "", "titles": []}
    text = lp._summarize(prior)
    assert "没有留下可复述的条目清单" in text, text
    assert "共 0 条" not in text, text


# ── S7：记录被抹掉后不假装记得 ─────────────────────────────────────────────────
def test_S7_after_the_store_is_gone_it_asks_instead_of_pretending(monkeypatch):
    md = _list_md(["Alpha", "Beta"], [2020, 2021])
    calls = _search_stub(monkeypatch, [md, md])
    sid = "s-r312-s7"
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 5 篇", task_id="t-s7-a", session_id=sid), None))
    lp._sessions.clear()                        # ＝重部署且本地卷一起销毁（卷还在时接得上，见 S10）
    got = asyncio.run(lp.on_start(_cmd("总结一下上一批", task_id="t-s7-b", session_id=sid), None))

    assert len(calls) == 1, f"记录没了还去检索＝把追问洗成了动作：{calls}"
    text = got.status.dataItems[0].text
    assert "没有上一轮记录" in text and "请补充研究主题" in text, text
    assert TOPIC_A not in text, f"没有记录却把主题递回去了：{text}"


def test_S8_inheritance_head_is_stripped_as_echo_on_the_next_turn():
    """我这句话会被网关原样并回下一轮 ⇒ 回声分层必须整句摘掉，句里的主题不许当新主题竞争。"""
    head = lp._inherited_head({"topic": TOPIC_A, "why": "你这轮点明了新的年份窗"})
    assert lp._user_span(head).strip() == "", repr(lp._user_span(head))
    assert lp._topic_candidates(lp._user_span(head)) == []
    note = lp._fresh_note(_list_md(["Alpha", "Beta"], [2020, 2021]),
                          {"topic": TOPIC_A, "titles": ["Alpha"]})
    assert lp._user_span(note).strip() == "", repr(lp._user_span(note))
    # 正向对照：同一把尺对用户自己的话不动手，否则上面三条是恒真
    user = f"检索{TOPIC_A}的文献 5 篇"
    assert TOPIC_A in lp._user_span(user)


# ── S9：追加句的动词残片 ──────────────────────────────────────────────────────
def test_S9_condition_change_verbs_never_become_a_topic():
    """追加句里的动词残片不许被当主题——这是会话继承的前提（轮 312 探针
    `输出/_logs/r312_p276_probe_followup_topic.log`：改前 `改成近三年的` 吐出「改成」、
    `再多给 4 篇` 吐出「再多给」、`继续找` 吐出「继续」，于是永远轮不到继承那条路）。
    🔴 没有会话记录时也一样要成立：那种残片拿去检索＝拿动词去查文献，是独立的产品缺陷。"""
    for s in ("改成近三年的", "换成近三年的", "再多给 4 篇", "总结一下上一批", "继续找", "改一下年份"):
        assert asyncio.run(lp._extract_topic(s)) == "", f"{ascii(s)} 还吐出残片"
    # 正向对照：同一把尺对真主题不动手，否则上面六条是恒真
    assert asyncio.run(lp._extract_topic(f"检索{TOPIC_A}的文献 5 篇")) == TOPIC_A
    assert asyncio.run(lp._extract_topic(f"改成近三年的{TOPIC_B}")) == TOPIC_B


# ── S10/S11：P1-A 群组会话落 Partner 本地库 ───────────────────────────────────
def test_S10_group_session_survives_store_reopen(tmp_path, monkeypatch):
    """同一临时库重开一个 store（≈ Partner 容器重建后持久卷还在）仍能读到上一轮。
    🔴 重开前把**内存那一层**单独摘掉（只 pop 不 clear，clear 会把盘上的记录一起抹掉），
    所以这一条能读到的东西只可能来自盘——I4 把 `put` 改成空操作时这里就必须红。"""
    db = tmp_path / "group_sessions.db"
    first = lp.GroupSessionStore(db)
    monkeypatch.setattr(lp, "_session_db", first)
    lp._session_store("s-persist", {
        "t": time.monotonic(), "topic": TOPIC_A, "year": None, "limit": 5,
        "skill": "yanban.literature.search", "list_md": "", "titles": [],
    })
    first.close()
    assert lp._sessions.pop("s-persist", None) is not None, "内存层没写过，下面那条断言就恒真"

    second = lp.GroupSessionStore(db)
    monkeypatch.setattr(lp, "_session_db", second)
    prior = lp._session_peek("s-persist")
    assert prior and prior["topic"] == TOPIC_A and prior.get("updated_at"), prior
    second.close()


def test_S11_group_session_ttl_and_cap(tmp_path):
    s = lp.GroupSessionStore(tmp_path / "g.db", ttl_s=1, cap=2)
    s.put("old", {"topic": "A"}, now="2020-01-01T00:00:00+00:00")
    assert s.get("old", now="2020-01-01T00:00:02+00:00") is None
    for i in range(3):
        s.put(f"s{i}", {"topic": f"T{i}"}, now=f"2020-01-01T00:00:0{i + 1}+00:00")
    assert s.count() == 2
    assert s.get("s0", now="2020-01-01T00:00:04+00:00") is None
    assert s.get("s2", now="2020-01-01T00:00:04+00:00")["topic"] == "T2"
    s.close()


# ── S12：盘坏了怎么办＝丢接续，不丢能力 ───────────────────────────────────────
def test_S12_a_broken_disk_degrades_to_no_memory_not_a_dead_search(tmp_path, monkeypatch):
    """库路径指向一个**目录**（sqlite 打不开）＝卷挂坏／挂载只读的代理形状。
    这一发仍要正常检索并答出来；下一句「改成近三年的」必须说没有记录，而不是编个主题。
    🔴 这条钉的是 P1-A **自己引入**的新风险：轮 312 那份纯内存实现不会失败，落盘之后
    「盘坏」成了一条可达路径——把它做成 500 等于用持久化换掉了可用性。"""
    monkeypatch.setattr(lp, "_session_db", None)
    monkeypatch.setenv("YANBAN_GROUP_STATE_DB", str(tmp_path))
    md = _list_md(["Alpha", "Beta"], [2020, 2021])
    calls = _search_stub(monkeypatch, [md])
    sid = "s-r312-s12"
    got = asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 3 篇", task_id="t-s12-a", session_id=sid), None))
    assert calls == [(TOPIC_A, 3, None)], f"盘坏了就不检索＝能力被打死：{calls}"
    state = getattr(got.status.state, "value", str(got.status.state))
    assert state in ("completed", "awaiting-completion"), state
    got2 = asyncio.run(lp.on_start(_cmd("改成近三年的", task_id="t-s12-b", session_id=sid), None))
    assert len(calls) == 1, f"读盘失败却去查了第二发＝把追问洗成了动作：{calls}"
    text = got2.status.dataItems[0].text
    assert "没有上一轮记录" in text and TOPIC_A not in text, text


# ── I1–I4：植入，证明上面那些绿不是运气 ────────────────────────────────────────
def test_I1_if_the_lookup_returns_nothing_S1_must_not_inherit(monkeypatch):
    """把「取上一轮记录」改成恒空 ⇒ S1 那两句必须退化成反问，而不是偷偷继续。"""
    md = _list_md(["Alpha", "Beta"], [2020, 2021])
    calls = _search_stub(monkeypatch, [md, md])
    monkeypatch.setattr(lp, "_session_peek", lambda sid: None)
    sid = "s-r312-i1"
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 5 篇", task_id="t-i1-a", session_id=sid), None))
    got = asyncio.run(lp.on_start(_cmd("改成近三年的", task_id="t-i1-b", session_id=sid), None))
    assert len(calls) == 1, f"摘掉记录这一支还跑了第二发：{calls}"
    assert "没有上一轮记录" in got.status.dataItems[0].text


def test_I2_if_summarize_pattern_is_loose_a_year_turn_gets_no_search(monkeypatch):
    """判据放宽成恒真 ⇒ 「改成近三年的」会被当成复述，检索不发——正向 S1 的红就是这条的绿。"""
    md = _list_md(["Alpha", "Beta"], [2020, 2021])
    calls = _search_stub(monkeypatch, [md, md])
    monkeypatch.setattr(lp, "_SUMMARIZE_R", re.compile(".*"))
    sid = "s-r312-i2"
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 5 篇", task_id="t-i2-a", session_id=sid), None))
    got = asyncio.run(lp.on_start(_cmd("改成近三年的", task_id="t-i2-b", session_id=sid), None))
    assert len(calls) == 1, f"复述判据恒真却还是查了：{calls}"
    assert "本轮没有再发检索" in _text_of(got)


def test_I3_keying_by_task_instead_of_session_breaks_S1(monkeypatch):
    """把键从 sessionId 换成 taskId ⇒ 换发 taskId 的追加句立刻接不上（这正是选 sessionId 的理由）。"""
    md = _list_md(["Alpha", "Beta"], [2020, 2021])
    calls = _search_stub(monkeypatch, [md, md])
    real_store = lp._session_store

    def by_task(sid, rec):
        real_store("t-" + uuid.uuid4().hex[:8], rec)      # 每发都换一个键

    monkeypatch.setattr(lp, "_session_store", by_task)
    sid = "s-r312-i3"
    asyncio.run(lp.on_start(_cmd(f"检索{TOPIC_A}的文献 5 篇", task_id="t-i3-a", session_id=sid), None))
    got = asyncio.run(lp.on_start(_cmd("改成近三年的", task_id="t-i3-b", session_id=sid), None))
    assert len(calls) == 1 and "没有上一轮记录" in got.status.dataItems[0].text


def test_I4_if_put_never_writes_the_disk_a_reopen_loses_the_turn(tmp_path, monkeypatch):
    """把落盘改成空操作 ⇒ 换一个新 store 重开必须读不到（正向 S10 的红就是这条的绿）。
    🔴 这条同时证明**判据读的是盘而不是内存**：若 `_session_peek` 走的是内存那层，
    这里照样能读到，植入就开不了火，S10 也跟着变成一条恒真的安慰剂。"""
    db = tmp_path / "i4.db"
    monkeypatch.setattr(lp.GroupSessionStore, "put", lambda self, session_id, rec, now=None: None)
    first = lp.GroupSessionStore(db)
    monkeypatch.setattr(lp, "_session_db", first)
    lp._session_store("s-i4", {"t": time.monotonic(), "topic": TOPIC_A, "year": None, "limit": 5,
                               "skill": "yanban.literature.search", "list_md": "", "titles": []})
    first.close()
    assert lp._sessions.pop("s-i4", None) is not None, "内存层没写过，S10 那条 pop 就会红"
    second = lp.GroupSessionStore(db)
    monkeypatch.setattr(lp, "_session_db", second)
    assert lp._session_peek("s-i4") is None, "put 已是空操作却还读得到＝读的根本不是盘"
    second.close()


def test_C1_ttl_and_cap_legs_are_not_vacuous(tmp_path):
    """正向对照（不是植入）：把 ttl 拉到无穷、cap 拉到很大＝「过期／超容量这两支被删掉」的形状
    ⇒ 同一条 2020 年的记录读得到、三份都留下。所以 S11 里的 None 与 count()==2 是那两支在咬，
    不是读路径本身读不到。"""
    s = lp.GroupSessionStore(tmp_path / "wide.db", ttl_s=10 ** 9, cap=99)
    s.put("old", {"topic": "A"}, now="2020-01-01T00:00:00+00:00")
    assert s.get("old", now="2020-01-01T00:00:02+00:00")["topic"] == "A"
    for i in range(3):
        s.put(f"s{i}", {"topic": f"T{i}"}, now=f"2020-01-01T00:00:0{i + 1}+00:00")
    assert s.count() == 4
    assert s.get("s0", now="2020-01-01T00:00:04+00:00")["topic"] == "T0"
    s.close()
