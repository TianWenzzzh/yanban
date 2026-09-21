"""引用依据片段：把回复里的一句话回连到"我们真的拿到的文字"上。

对标 Elicit/Scite/Semantic Reader 的"角标 → 原文上下文"——这是行业标配而我们此前只做到
"角标 → 论文卡"。差别很关键：卡片证明这篇存在，片段才证明这句话有依据。

只搜我们自己持有的文本（Provider 给的摘要/TLDR，以及已缓存并解析过的 PDF 正文），
找不到就如实返回空：**"没有依据"本身就是产品该显示的信息**，不许拿模型的话补一段假依据。
"""
from __future__ import annotations

import re
from typing import Any, Iterable

MIN_TOKENS = 2          # 至少两个可核对的词面重合，避免"研究/方法"这种单字巧合


def _tokens(text: str) -> set[str]:
    out = {t.lower() for t in re.findall(r"[A-Za-z][A-Za-z0-9\-]{2,}", text or "")}
    out |= {t for t in re.findall(r"\d+(?:\.\d+)?%?", text or "")}
    cjk = "".join(ch if ("一" <= ch <= "鿿") else " " for ch in (text or ""))
    for seg in cjk.split():
        out |= {seg[i:i + 3] for i in range(len(seg) - 2)}
    return out


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?。！？])\s+|(?<=[。！？])|\n", text or "")
    return [p.strip() for p in parts if len(p.strip()) >= 25]


def sources(paper: dict, pdf_sections: Iterable[tuple[str, str]] = ()) -> list[tuple[str, str]]:
    """这篇论文手里有哪些文字可以用：(来源标签, 原文)。"""
    out: list[tuple[str, str]] = []
    for key, label in (("tldr", "TLDR"), ("abstract", "摘要")):
        v = str(paper.get(key) or "").strip()
        if v:
            out.append((label, v))
    for name, body in pdf_sections or []:
        if (body or "").strip():
            out.append((f"PDF·{name}"[:40], body))
    return out


def best_spans(claim: str, paper: dict, *, pdf_sections: Iterable[tuple[str, str]] = (),
               limit: int = 2) -> list[dict[str, Any]]:
    """返回最能支撑 claim 的原文片段（带来源与重合度），没有就返回空列表。"""
    want = _tokens(claim)
    if not want:
        return []
    scored: list[dict[str, Any]] = []
    for label, body in sources(paper, pdf_sections):
        for sent in _sentences(body):
            have = _tokens(sent)
            overlap = want & have
            if len(overlap) < MIN_TOKENS:
                continue
            scored.append({"text": sent[:600], "source": label,
                           "overlap": len(overlap),
                           "coverage": round(len(overlap) / max(1, len(want)), 3)})
    scored.sort(key=lambda d: (-d["coverage"], -d["overlap"]))
    picked: list[dict[str, Any]] = []
    seen: set[str] = set()
    for s in scored:
        key = s["text"][:60]
        if key in seen:
            continue
        seen.add(key)
        picked.append(s)
        if len(picked) >= limit:
            break
    return picked


def grounding_by_section(text: str, papers: list[dict]) -> list[dict]:
    """按 markdown 二级标题切节，逐节给引用接地率——只报一个总数字会藏住"哪一节是空的"。

    线上真实形态：综述报告的「批判性分析/缺口」节最容易写成没依据的套话，
    而总分 70% 时看不出问题出在哪一节。
    """
    chunks: list[tuple[str, list[str]]] = [("(开头)", [])]
    for line in (text or "").splitlines():
        head = re.match(r"^##\s+(.+)$", line)
        if head:
            chunks.append((head.group(1).strip()[:60], []))
        else:
            chunks[-1][1].append(line)
    out = []
    for head, lines in chunks:
        body = "\\n".join(lines).strip()
        if not body:
            continue
        g = grounding_report(body, papers)
        out.append({"section": head, **g})
    return [c for c in out if c["cited_sentences"]]


def pdf_sections_for(project_id: str, filename: str) -> list[tuple[str, str]]:
    """已缓存 PDF 的章节文本；没缓存就空——不为了凑证据去下载。"""
    if not filename:
        return []
    from companion.paper.downloader import PDF_DIR
    from companion.paper.parser import parse_pdf

    path = PDF_DIR / project_id / filename
    if not path.exists():
        return []
    sections = parse_pdf(str(path)).get("sections", {}) or {}
    return [(str(k), str(v or "")) for k, v in sections.items()]


NEGATION_RE = re.compile(r"然而|但与|并不|未能|不支持|反驳|质疑|无法复现|局限性|"
                         r"however|not\s+able|fail(?:s|ed|ure)?|contradict|inconclusive|"
                         r"no\s+significant|underperform", re.I)


def survey(claim: str, papers: list[dict], *, limit: int = 12) -> dict:
    """在项目论文库里数一遍：有几篇的原文真的支持这句、有几篇出现相反说法。

    "反对"只算**同时满足**"与这句话词面重合"且"重合处附近有否定/局限标记"的句子，
    否则宁可不显示这个数字——把关键词匹配说成结论判定，是产品最容易骗人的地方。
    """
    want = _tokens(claim)
    if not want:
        return {"checked": 0, "support": 0, "against": 0, "hits": []}
    support = against = checked = 0
    hits: list[dict] = []
    for p in papers[:limit]:
        recs = sources(p)
        if not recs:
            continue
        checked += 1
        best = None
        neg = False
        for label, body in recs:
            for sent in _sentences(body):
                if len(_tokens(sent) & want) < MIN_TOKENS:
                    continue
                if best is None:
                    best = {"source": label, "text": sent[:400]}
                if NEGATION_RE.search(sent):
                    neg = True
        if best:
            support += 1
            hits.append({"title": str(p.get("title") or "")[:120], "stance": "against" if neg else "support",
                         **best})
        if neg:
            against += 1
    return {"checked": checked, "support": support, "against": against, "hits": hits[:4]}


def grounding_report(text: str, papers: list[dict]) -> dict:
    """这篇产物里带引用的句子，有多少句真能在被引那篇的原文里找到依据。

    为什么需要它：调研实测到"引用痕迹"本身就能讨好模型评委（Search Arena β_citations=+0.209，
    而"来源真的支持"与"来源无关"几乎等效），所以**不能让"看起来有引用"充当质量证据**。
    这个读数把"有引用"与"引用得住"分开计量——它是产品自己的可核对性指标，不需要评委。
    """
    cited = grounded = 0
    missing: list[str] = []
    for raw in re.split(r"(?<=[。！？!?\n])", text or ""):
        s = raw.strip()
        if len(s) < 8 or not (re.search(r"\[\d{1,2}\]", s) or "《" in s):
            continue
        cited += 1
        idxs = [int(m) - 1 for m in re.findall(r"\[(\d{1,2})\]", s)]
        pool = [papers[i] for i in idxs if 0 <= i < len(papers)] or list(papers)
        if any(best_spans(s, p) for p in pool):
            grounded += 1
        elif len(missing) < 3:
            missing.append(s[:120])
    return {"cited_sentences": cited, "grounded": grounded,
            "coverage": round(grounded / cited, 3) if cited else None,
            "ungrounded_samples": missing}
