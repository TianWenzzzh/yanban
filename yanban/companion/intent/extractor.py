"""对话 → ResearchIntent 增量提取。

双通道：
1. 规则通道（零 LLM、确定性、可测试）：关键词/正则捕获高信号字段；
2. LLM 通道（可选增强）：chat_json 提取规则覆盖不到的语义信息；LLM_MOCK=1 时跳过。
"""
from __future__ import annotations

import re

from .model import RESEARCH_STAGES

# ── 规则库（确定性提取）───────────────────────────────────────────────
_STAGE_HINTS = [
    (r"第一次做科研|不知道从哪|刚接触|入门|不了解.*(研究|科研)", "exploration"),
    (r"大量看论文|读文献|综述|领域地图|研究现状", "literature_review"),
    (r"确定.*选题|定题|选方向|论文选题", "topic_selection"),
    (r"设计.*(方法|模型|方案)|方法设计|提出.*方法", "method_design"),
    (r"做实验|跑实验|复现|baseline", "experiment"),
    (r"写论文|投稿|写作", "writing"),
]

_GOAL_HINTS = [
    (r"(一年|1年|一年左右).*(SCI|投稿|论文|发表)", "一年左右发表 SCI"),
    (r"毕业(论文|设计)", "完成毕业论文"),
    (r"(比赛|竞赛)", "参加竞赛"),
    (r"(半年|6个月).*(投稿|论文)", "半年内投稿"),
    (r"老师让|导师让", "导师要求的科研任务"),
]

_LEVEL_HINTS: dict[str, list[tuple[str, str]]] = {
    "dl_level": [
        (r"深度学习(学过一点|学过|基础|跑过|入门)", "basic"),
        (r"深度学习.*(熟练|熟悉|精通|较多)", "intermediate"),
        (r"(没|不).{0,2}(接触|了解|会).{0,3}深度学习", "none"),
    ],
    "llm_level": [
        (r"(LLM|大模型).{0,4}(不|没).{0,2}(了解|熟|会|接触)", "none"),
        (r"(了解|用过|学过).{0,4}(LLM|大模型)", "basic"),
    ],
    "ml_level": [
        (r"机器学习.*(基础|学过|入门)", "basic"),
    ],
    "paper_reading_level": [
        (r"(第一次|没怎么|很少).{0,4}(读|看).{0,3}论文", "needs_explanation"),
        (r"(读过大量|读过很多|经常读).{0,3}论文", "advanced"),
    ],
}

_YEAR_HINTS = [
    (r"近两年|最近两年", 2024, 2026),
    (r"近三年", 2023, 2026),
    (r"近五年|最近五年", 2021, 2026),
    (r"2024[-—~至]+2026", 2024, 2026),
    (r"最新|这两年", 2024, 2026),
]

_OA_HINTS = [(r"(能|可以|尽量|优先).{0,6}(下载|全文|开放获取|OA)", True)]


def extract_update(message: str, intent) -> dict:
    """规则通道：从用户消息提取 ResearchIntent 增量 dict（未命中键不出现）。"""
    text = (message or "").strip()
    if not text:
        return {}
    update: dict = {}

    for pat, stage in _STAGE_HINTS:
        if re.search(pat, text):
            update["research_stage"] = stage
            break

    for pat, goal in _GOAL_HINTS:
        if re.search(pat, text):
            update["user_goal"] = goal
            break

    for field, hints in _LEVEL_HINTS.items():
        for pat, level in hints:
            if re.search(pat, text):
                update[f"user_background.{field}"] = level
                break

    for pat, y1, y2 in _YEAR_HINTS:
        if re.search(pat, text):
            update["paper_preferences.year_from"] = y1
            update["paper_preferences.year_to"] = y2
            break

    for pat, flag in _OA_HINTS:
        if re.search(pat, text):
            update["paper_preferences.open_access_preferred"] = flag
            break

    # 发布类型
    if re.search(r"SCI", text, re.I):
        update["publication_goal.type"] = "SCI"
    elif re.search(r"CCF", text, re.I):
        update["publication_goal.type"] = "CCF"

    # 主题捕获：仅当 topic 为空时从"研究X / X方向 / 做X"捕获（避免覆盖明确主题）
    if not getattr(intent, "topic", ""):
        m = (re.search(r"(?:想|打算|准备|要)?研究(.{2,20}?)(?:，|。|,|的|$)", text)
             or re.search(r"(.{2,18}?)方向", text)
             or re.search(r"做(.{2,18}?)(?:检测|推荐|分类|生成|问答|识别)", text))
        if m:
            topic = m.group(1).strip()
            if 2 <= len(topic) <= 20 and not re.search(r"你|我|他|这|那|什么|怎么", topic):
                update["topic"] = topic

    # 研究阶段中文映射校验
    if update.get("research_stage") and update["research_stage"] not in RESEARCH_STAGES:
        update.pop("research_stage")
    return update
