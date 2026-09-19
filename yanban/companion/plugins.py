"""插件集：关键词检索 / 翻译 / 思维导图(Mermaid) 生成。"""
from __future__ import annotations

import re

from companion import knowledge
from companion.memory import paper_memory, retriever


# ── 关键词检索（跨论文/记忆/知识库）──────────────────────────────────
def keyword_search(project_id: str, query: str, limit: int = 20) -> dict:
    q = query.strip().lower()
    if not q:
        return {"papers": [], "memories": [], "notes": []}
    papers = [p for p in paper_memory.list_papers(project_id)
              if q in (p.get("title", "") + " " + p.get("abstract", "")).lower()][:limit]
    memories = retriever.retrieve(project_id, query, k=limit)
    notes = knowledge.search(project_id, query, limit=limit)
    return {"papers": papers[:limit], "memories": memories[:limit], "notes": notes}


# ── 翻译 ─────────────────────────────────────────────────────────────
async def translate(text: str, target: str = "zh") -> dict:
    """中英互译（LLM）。MOCK 模式返回确定性占位。"""
    from llm import LLM_MOCK, chat

    target_name = "中文" if target.startswith("zh") else "English"
    direction = "翻译成中文（学术语境，保留术语原文括注）" if target.startswith("zh") else "Translate to academic English"
    prompt = f"{direction}：\n\n{text}\n\n只输出译文，不要解释。"
    if LLM_MOCK:
        return {"target": target, "translation": f"[MOCK-翻译→{target_name}] {text[:80]}", "chars": len(text)}
    out = await chat(prompt, temperature=0.2, max_tokens=2048)
    return {"target": target, "translation": out.strip(), "chars": len(text)}


# ── 思维导图（Mermaid mindmap）/ 流程图（Mermaid flowchart）──────────
def _safe(text: str) -> str:
    return re.sub(r"[\[\](){},;:\"`]", " ", (text or "").strip())[:40] or "未知"


def mindmap_from_project(intent, papers: list[dict]) -> str:
    """ResearchIntent + 论文集合 → Mermaid mindmap 文本。"""
    lines = ["mindmap", "  root((研伴研究图))"]
    topic = _safe(intent.topic if intent.topic else "待定主题")
    lines.append(f"    {topic}")
    stage = intent.research_stage if intent.research_stage != "unknown" else "调研中"
    lines.append(f"      阶段·{_safe(stage)}")
    if intent.current_focus:
        lines.append("      关注方向")
        for f in intent.current_focus[:3]:
            lines.append(f"        {_safe(f)}")
    if intent.rejected_directions:
        lines.append("      已排除")
        for f in intent.rejected_directions[:3]:
            lines.append(f"        {_safe(f)}")
    by_status: dict[str, list[str]] = {}
    for p in papers:
        by_status.setdefault(p.get("status", "recommended"), []).append(p.get("title", ""))
    for status, titles in by_status.items():
        label = {"recommended": "推荐", "to_read": "待读", "read": "已读",
                 "favorite": "收藏", "rejected": "已排除"}.get(status, status)
        lines.append(f"      {label}")
        for t in titles[:4]:
            lines.append(f"        {_safe(t)}")
    return "\n".join(lines)


def flowchart_of_pipeline() -> str:
    """当前研伴工作流的 Mermaid flowchart（可视化说明用）。"""
    return "\n".join([
        "flowchart LR",
        "  U[用户输入] --> C{意图分类}",
        "  C -->|快问快答| LLM[研伴直接回答]",
        "  C -->|检索/综述| S[多源检索引擎]",
        "  C -->|实验/写作| O[Leader 多智能体编排]",
        "  O --> P[Partner 集群]",
        "  S --> R[去重与排序]",
        "  R --> D[论文卡片 + PDF 阅读]",
        "  D --> F[用户反馈]",
        "  F --> M[(记忆系统)]",
        "  M --> C",
    ])
