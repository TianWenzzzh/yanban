"""Memory Retriever：按当前问题动态取 Top-K 相关记忆。

v1 用 TF-IDF（零外部依赖）；glm embedding 可用时自动切换（接口不变）。
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter

from companion import db


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z]{2,}|[\u4e00-\u9fff]", (text or "").lower())


class _TfIdf:
    def __init__(self, docs: list[str]):
        self.docs = docs
        self.tfs: list[Counter] = [Counter(_tokenize(d)) for d in docs]
        df: Counter = Counter()
        for tf in self.tfs:
            for tok in tf:
                df[tok] += 1
        self.idf = {t: math.log((len(docs) + 1) / (n + 1)) + 1 for t, n in df.items()}

    def top_k(self, query: str, k: int) -> list[tuple[float, int]]:
        q = Counter(_tokenize(query))
        scores = []
        for i, tf in enumerate(self.tfs):
            s = sum(tf[t] * self.idf.get(t, 1.0) * n for t, n in q.items() if t in tf)
            if s > 0:
                scores.append((s, i))
        scores.sort(reverse=True)
        return scores[:k]


def retrieve(project_id: str, query: str, k: int = 5) -> list[dict]:
    """跨 messages + events 检索与当前问题最相关的记忆片段。"""
    conn = db.get_conn()
    msgs = conn.execute(
        "SELECT role, content, created_at FROM messages WHERE conversation_id IN "
        "(SELECT id FROM conversations WHERE project_id=?) ORDER BY id DESC LIMIT 200",
        (project_id,),
    ).fetchall()
    evts = conn.execute(
        "SELECT kind, summary, created_at FROM events WHERE project_id=? ORDER BY id DESC LIMIT 100",
        (project_id,),
    ).fetchall()
    docs = [f"{m['role']}: {m['content']}" for m in msgs] + [f"[{e['kind']}] {e['summary']}" for e in evts]
    meta = [dict(m) for m in msgs] + [dict(e) for e in evts]
    if not docs:
        return []
    k = min(k, len(docs))
    picks = _TfIdf(docs).top_k(query, k)
    out = []
    for s, i in picks:
        m = dict(meta[i])
        m["score"] = round(float(s), 3)
        out.append(m)
    return out


def summarize_context(project_id: str, query: str, k: int = 5) -> str:
    """把 Top-K 记忆拼成可注入 prompt 的上下文块。"""
    items = retrieve(project_id, query, k)
    return "\n".join(f"- [{m.get('kind', m.get('role', '?'))}] {m.get('summary', m.get('content', ''))[:160]}"
                     for m in items)
