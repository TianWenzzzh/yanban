"""论文元数据、规则分类、缓存全文检索与近似查重（离线可测）。"""
from __future__ import annotations

import asyncio
import copy
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

from companion import db
from companion.literature.engine import paper_key
from companion.memory.paper_memory import list_papers
from companion.paper import downloader
from companion.paper.parser import SECTION_PATTERNS, parse_pdf


MAX_PDF_BYTES = 50 * 1024 * 1024
MAX_TEXT_CHARS = 200_000
MAX_SHINGLES = 20_000
_MISSING = object()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _doi(paper: dict) -> str | None:
    raw = str(paper.get("doi") or paper.get("url") or "").strip()
    if raw.lower().startswith(("http://", "https://")):
        parsed = urlsplit(raw)
        if parsed.hostname not in {"doi.org", "dx.doi.org"}:
            return None
        raw = unquote(parsed.path).removeprefix("/")
    raw = re.sub(r"^doi:\s*", "", raw, flags=re.I).strip()
    key = paper_key({"doi": raw})
    return raw if key and key[0] == "doi" else None


def _metric(value, source: str, retrieved_at: str, *, valid: bool = True,
            user: bool = False) -> dict:
    result = {
        "value": value if valid else None,
        "source": source,
        "retrieved_at": retrieved_at,
        "status": "ok" if valid else "unknown",
    }
    if user:
        result["authority"] = "non_authoritative"
    return result


def _user_value(user_metrics: dict, field: str):
    value = user_metrics.get(field, _MISSING)
    if isinstance(value, dict):
        value = value.get("value", _MISSING)
    return value


async def enrich_metadata(paper: dict, *, fetch=None, now: str | None = None) -> dict:
    """返回副本；三个权威源互不影响，未知值绝不写成 0。

    fetch 与 ``providers.base.get_json`` 同形（async(url, **kwargs)），便于离线注入。
    分区/JCR/IF 没有权威开放源，始终明确标记 unavailable。
    """
    result = copy.deepcopy(paper)
    retrieved_at = now or _now()
    metrics = {}
    previous_metrics = paper.get("metrics")
    if not isinstance(previous_metrics, dict):
        previous_metrics = {}
    user_metrics = paper.get("user_metrics")
    if not isinstance(user_metrics, dict):
        user_metrics = {}

    def previous_metric(field: str) -> dict | None:
        metric = previous_metrics.get(field)
        if (not isinstance(metric, dict) or metric.get("value") is None
                or not isinstance(metric.get("source"), str) or metric.get("status") != "ok"):
            return None
        return copy.deepcopy(metric)

    def fallback_metric(field: str, source: str) -> dict:
        supplied = _user_value(user_metrics, field)
        if supplied not in (_MISSING, None):
            return _metric(supplied, "user", retrieved_at, user=True)
        previous = previous_metric(field)
        if previous is not None:
            return previous
        if field == "citation_count":
            existing = paper.get("citation_count")
            if isinstance(existing, int) and not isinstance(existing, bool) and existing >= 0:
                metric = _metric(existing, "existing", retrieved_at)
                origin_sources = paper.get("source")
                if isinstance(origin_sources, str):
                    origin_sources = [origin_sources]
                if isinstance(origin_sources, (list, tuple)):
                    metric["origin_sources"] = [item for item in origin_sources if isinstance(item, str)]
                return metric
        return _metric(None, source, retrieved_at, valid=False)

    doi = _doi(paper)
    if fetch is None:
        from companion.literature.providers.base import get_json
        fetch = get_json

    payloads = {"openalex": None, "crossref": None, "unpaywall": None}
    if doi:
        requests = {
            "openalex": (f"https://api.openalex.org/works/https://doi.org/{doi}", {}),
            "crossref": (f"https://api.crossref.org/works/{doi}", {}),
            "unpaywall": (f"https://api.unpaywall.org/v2/{doi}",
                          {"params": {"email": "team@yanban.local"}, "name": "unpaywall"}),
        }
        async def fetch_source(url, **kwargs):
            try:
                data = await fetch(url, **kwargs)
                return data if isinstance(data, dict) else None
            except Exception:  # noqa: BLE001 — 单源故障只降级该源的指标
                return None

        payloads["openalex"], payloads["crossref"], payloads["unpaywall"] = await asyncio.gather(
            *(fetch_source(url, **kwargs) for url, kwargs in requests.values()))

    openalex = payloads["openalex"] or {}
    citations = openalex.get("cited_by_count", _MISSING)
    valid = isinstance(citations, int) and not isinstance(citations, bool) and citations >= 0
    supplied_citations = _user_value(user_metrics, "citation_count")
    if payloads["openalex"] is not None and valid:
        metrics["citation_count"] = _metric(citations, "openalex", retrieved_at)
    elif supplied_citations not in (_MISSING, None):
        metrics["citation_count"] = _metric(supplied_citations, "user", retrieved_at, user=True)
    else:
        metrics["citation_count"] = fallback_metric("citation_count", "openalex")

    crossref = payloads["crossref"]
    if isinstance(crossref, dict) and isinstance(crossref.get("message"), dict):
        crossref = crossref["message"]
    crossref = crossref or {}
    container_titles = crossref.get("container-title")
    issns = crossref.get("ISSN")
    if not isinstance(container_titles, (list, tuple)):
        container_titles = []
    if not isinstance(issns, (list, tuple)):
        issns = []
    journal = next((str(v).strip() for v in container_titles
                    if isinstance(v, str) and v.strip()), _MISSING)
    issn = next((str(v).strip() for v in issns
                 if isinstance(v, str) and v.strip()), _MISSING)
    for field, value in (("journal_title", journal), ("journal_issn", issn)):
        if payloads["crossref"] is not None and value is not _MISSING:
            metrics[field] = _metric(value, "crossref", retrieved_at)
        else:
            metrics[field] = fallback_metric(field, "crossref")

    unpaywall = payloads["unpaywall"] or {}
    oa_status = unpaywall.get("oa_status", _MISSING)
    location = unpaywall.get("best_oa_location", _MISSING)
    oa_valid = isinstance(oa_status, str) and bool(oa_status.strip())
    location_valid = location is None or isinstance(location, dict)
    for field, value, valid_value in (
        ("oa_status", oa_status, oa_valid),
        ("best_oa_location", location, location_valid),
    ):
        if payloads["unpaywall"] is not None and valid_value:
            metrics[field] = _metric(value, "unpaywall", retrieved_at)
        else:
            metrics[field] = fallback_metric(field, "unpaywall")

    for field in ("cas_partition", "jcr", "impact_factor"):
        metrics[field] = fallback_metric(field, "unavailable")

    result["metrics"] = metrics
    result["citation_count"] = metrics["citation_count"]["value"]
    return result


DISCIPLINES = ("计算机科学", "人工智能", "医学", "生物", "工程", "数学", "社会科学", "其他")
_KEYWORDS = {
    "计算机科学": ("computer science", "计算机科学", "database", "数据库", "算法", "操作系统", "软件工程",
                 "network security", "网络安全", "data structure", "数据结构"),
    "人工智能": ("artificial intelligence", "人工智能", "machine learning", "机器学习",
                 "deep learning", "深度学习", "neural network", "神经网络", "transformer",
                 "自然语言处理", "computer vision", "计算机视觉", "large language model", "大语言模型"),
    "医学": ("clinical", "临床", "medical", "医学", "patient", "患者", "disease", "疾病",
             "treatment", "治疗", "randomised trial", "随机试验", "randomized trial"),
    "生物": ("gene", "基因", "protein", "蛋白质", "biology", "生物", "cell", "细胞",
             "genome", "基因组", "species", "物种"),
    "工程": ("engineering", "工程", "robotic", "机器人", "control system", "控制系统",
             "circuit", "电路", "manufacturing", "制造", "signal processing", "信号处理"),
    "数学": ("theorem", "定理", "mathematical", "数学", "equation", "方程", "proof", "证明",
             "optimisation", "optimization", "优化", "topology", "拓扑"),
    "社会科学": ("social science", "社会科学", "public policy", "公共政策", "behaviour", "行为",
                 "psychology", "心理", "education", "教育", "governance", "治理"),
}


def _keyword_result(paper: dict) -> dict:
    title = str(paper.get("title") or "").casefold()
    abstract = str(paper.get("abstract") or "").casefold()
    scores = {label: 0 for label in DISCIPLINES[:-1]}
    for label, words in _KEYWORDS.items():
        for word in words:
            keyword = word.casefold()
            if keyword in title:
                scores[label] += 3
            elif keyword in abstract:
                scores[label] += 1
    best = max(DISCIPLINES[:-1], key=lambda label: scores[label])
    score = scores[best]
    if not score:
        return {"field": "discipline", "label": "其他", "confidence": 0.0,
                "source": "keyword", "status": "unknown"}
    return {"field": "discipline", "label": best, "confidence": round(score / (score + 2), 2),
            "source": "keyword", "status": "classified"}


def classify_paper(paper: dict, use_llm: bool = True) -> dict:
    """只输出受控学科标签；LLM 不可用或返回越界标签时回退关键词规则。"""
    fallback = _keyword_result(paper)
    if not use_llm:
        return fallback

    import llm

    if llm.LLM_MOCK:
        return fallback
    title = str(paper.get("title") or "")[:300]
    abstract = str(paper.get("abstract") or "")[:2000]
    prompt = (
        "仅依据下面标题和摘要，从受控学科中选择最合适的一类。"
        "不得添加摘要外事实，不要解释。候选：" + "/".join(DISCIPLINES)
        + '\n关键词规则建议：' + fallback["label"]
        + '\n返回 JSON：{"label":"受控学科","confidence":0到1小数}\n'
        + f"标题：{title}\n摘要：{abstract}"
    )
    try:
        raw = llm.run_async(llm.chat_json(prompt, temperature=0, max_tokens=120, retries=0, timeout=25))
        if not isinstance(raw, dict) or raw.get("label") not in DISCIPLINES[:-1]:
            raise ValueError("LLM 返回了不受控的学科")
        confidence = raw.get("confidence")
        if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
            raise ValueError("LLM confidence 不是数字")
        if not 0 <= confidence <= 1:
            raise ValueError("LLM confidence 越界")
        return {"field": "discipline", "label": raw["label"], "confidence": float(confidence),
                "source": "llm", "status": "classified"}
    except Exception:  # noqa: BLE001 — 分类失败不影响论文本身
        return {**fallback, "source": "keyword_fallback"}


def _norm_text(value) -> str:
    return " ".join(str(value or "").split())


def _text_values(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for item in value.values() for text in _text_values(item)]
    if isinstance(value, (list, tuple, set)):
        return [text for item in value for text in _text_values(item)]
    return []


def _hit(text: str, query: str) -> tuple[int, str] | None:
    normalized = _norm_text(text)[:MAX_TEXT_CHARS]
    position = normalized.casefold().find(query.casefold())
    if position < 0:
        return None
    if len(normalized) <= 240:
        return position, normalized
    start = max(0, position - 80)
    end = min(len(normalized), position + len(query) + 80)
    return position, ("…" if start else "") + normalized[start:end] + ("…" if end < len(normalized) else "")


def _pdf_path(project_id: str, paper_id: str) -> Path | None:
    root = Path(downloader.PDF_DIR).resolve()
    try:
        path = (root / str(project_id) / f"{paper_id}.pdf").resolve()
    except (OSError, RuntimeError):
        return None
    return path if path.is_relative_to(root) else None


def _pdf_pages(project_id: str, paper_id: str) -> list[dict]:
    path = _pdf_path(project_id, paper_id)
    if path is None:
        return []
    try:
        if not path.is_file() or path.stat().st_size > MAX_PDF_BYTES:
            return []
        with path.open("rb") as handle:
            data = handle.read(MAX_PDF_BYTES + 1)
        if len(data) > MAX_PDF_BYTES or not data.startswith(b"%PDF"):
            return []
        parsed = parse_pdf(data)
        pages = []
        used = 0
        for page in parsed.get("pages") or []:
            text = str(page.get("text") or "")
            page_no = page.get("page")
            section = (parsed.get("page_sections") or {}).get(str(page_no))
            lines = text.splitlines()
            if section and lines and any(re.match(pattern, lines[0].strip(), re.I)
                                         for _, pattern in SECTION_PATTERNS):
                lines = lines[1:]
            text = "\n".join(lines)[:max(0, MAX_TEXT_CHARS - used)]
            pages.append({"page": page_no, "text": text, "section": section})
            used += len(text)
            if used >= MAX_TEXT_CHARS:
                break
        return pages
    except Exception:  # noqa: BLE001 — 损坏/不可读 PDF 等同没有全文证据
        return []


def _annotations(project_id: str) -> dict[str, list[str]]:
    rows = db.get_conn().execute(
        "SELECT filename, note FROM reader_annotations WHERE project_id=? ORDER BY id",
        (project_id,),
    ).fetchall()
    notes: dict[str, list[str]] = {}
    for row in rows:
        notes.setdefault(row["filename"], []).append(_norm_text(row["note"])[:MAX_TEXT_CHARS])
    return notes


def search_fulltext(project_id: str, query: str, limit: int = 20, *,
                    max_papers: int | None = None) -> list[dict]:
    """检索元数据、批注与缓存 PDF；每篇只返回最强的一条可追溯证据。"""
    query = _norm_text(query)
    if not query:
        raise ValueError("query 不能为空")
    if limit < 1 or (max_papers is not None and max_papers < 1):
        raise ValueError("limit 与 max_papers 必须为正整数")

    papers = sorted((p for p in list_papers(project_id) if p.get("id")),
                    key=lambda p: str(p["id"]))
    if max_papers is not None:
        papers = papers[:max_papers]
    annotations = _annotations(project_id)
    library_terms: dict[str, list[str]] = {}
    for row in db.get_conn().execute(
        "SELECT paper_id,term,translation,definition FROM library_terms WHERE project_id=? ORDER BY id",
        (project_id,),
    ):
        text = "\n".join(str(row[field] or "") for field in ("term", "translation", "definition"))
        library_terms.setdefault(str(row["paper_id"] or ""), []).append(text)
    evidence_rank = {"title": 0, "abstract": 1, "terms": 2, "annotation": 3, "fulltext": 4}
    results = []
    for paper in papers:
        paper_id = str(paper["id"])
        title = _norm_text(paper.get("title"))
        candidates = [
            ("title", title),
            ("abstract", _norm_text(paper.get("abstract"))),
            ("terms", "\n".join(_text_values(paper.get("terms"))
                                + _text_values(paper.get("keywords"))
                                + library_terms.get("", []) + library_terms.get(paper_id, []))),
            ("annotation", "\n".join(annotations.get(f"{paper_id}.pdf", []))),
        ]
        found = None
        for evidence_type, text in candidates:
            hit = _hit(text, query)
            if hit:
                found = {"paper_id": paper_id, "title": title, "snippet": hit[1],
                         "page": None, "section": None, "evidence_type": evidence_type}
                break
        if found is None:
            for page in _pdf_pages(project_id, paper_id):
                hit = _hit(page["text"], query)
                if hit:
                    found = {"paper_id": paper_id, "title": title, "snippet": hit[1],
                             "page": page["page"], "section": page["section"],
                             "evidence_type": "fulltext"}
                    break
        if found is not None:
            results.append(found)
    results.sort(key=lambda row: (evidence_rank[row["evidence_type"]], row["paper_id"],
                                  row["page"] or 0))
    return results[:limit]


def _identities(paper: dict) -> set[tuple[str, str]]:
    keys = set()
    primary = paper_key(paper)
    if primary:
        keys.add(primary)
    aliases = paper.get("arxiv_aliases") or []
    if isinstance(aliases, str):
        aliases = [aliases]
    for alias in aliases:
        key = paper_key({"doi": alias})
        if key:
            keys.add(key)
    return keys


def _title_key(title: str) -> str:
    return "".join(str(title or "").casefold().split()) if not str(title or "").strip() else re.sub(
        r"[\W_]+", "", str(title).casefold(), flags=re.UNICODE,
    )


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+|[\u3400-\u9fff]", text.casefold())[:MAX_TEXT_CHARS]


def _shingles(text: str) -> set[tuple[str, ...]]:
    tokens = _tokens(text)
    result = set()
    for i in range(max(0, len(tokens) - 4)):
        result.add(tuple(tokens[i:i + 5]))
        if len(result) >= MAX_SHINGLES:
            break
    return result


def find_near_duplicates(project_id: str, threshold: float = 0.82, *,
                         max_papers: int | None = None) -> list[dict]:
    """稳定身份优先；无身份论文再比较规范化标题与正文 5-shingle Jaccard。"""
    try:
        threshold = float(threshold)
    except (TypeError, ValueError) as exc:
        raise ValueError("threshold 必须在 [0, 1]") from exc
    if not 0 <= threshold <= 1 or (max_papers is not None and max_papers < 1):
        raise ValueError("threshold 必须在 [0, 1]，max_papers 必须为正整数")

    papers = sorted((p for p in list_papers(project_id) if p.get("id")),
                    key=lambda p: str(p["id"]))
    if max_papers is not None:
        papers = papers[:max_papers]
    identities = {str(p["id"]): _identities(p) for p in papers}
    titles = {str(p["id"]): _title_key(str(p.get("title") or "")) for p in papers}
    bodies: dict[str, set[tuple[str, ...]]] = {}
    pairs = []
    for i, left in enumerate(papers):
        a = str(left["id"])
        for right in papers[i + 1:]:
            b = str(right["id"])
            if identities[a] & identities[b]:
                pairs.append({"a_paper_id": a, "b_paper_id": b, "score": 1.0, "basis": "identity"})
                continue
            # 有稳定身份的论文不靠题名/正文近似合并；尤其不能合并冲突 DOI。
            if identities[a] or identities[b]:
                continue
            if titles[a] and titles[a] == titles[b]:
                pairs.append({"a_paper_id": a, "b_paper_id": b, "score": 1.0, "basis": "title"})
                continue
            for paper_id in (a, b):
                if paper_id not in bodies:
                    text = "\n".join(page["text"] for page in _pdf_pages(project_id, paper_id))
                    bodies[paper_id] = _shingles(text)
            union = bodies[a] | bodies[b]
            score = len(bodies[a] & bodies[b]) / len(union) if union else 0.0
            if score > 0 and score >= threshold:
                pairs.append({"a_paper_id": a, "b_paper_id": b, "score": score, "basis": "fulltext"})
    return sorted(pairs, key=lambda pair: (pair["a_paper_id"], pair["b_paper_id"]))
