"""跨论文结构化对比表（Elicit 式 evidence table）。

诚信约束：本模块不新增任何事实。LLM 只做「从给定的标题+摘要里抽取」，
且每个单元格过一道落地校验——出现摘要里没有的数字或英文术语就判为编造，一律改回「未知」。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
from typing import Any, Iterable

MATRIX_DIR = pathlib.Path(__file__).resolve().parent.parent / "data" / "matrix"
UNKNOWN = "未知"
BASE_COLUMNS: list[tuple[str, str]] = [
    ("method", "方法"), ("dataset", "数据与任务"), ("metric", "指标与结果"), ("limitation", "局限"),
]
MAX_PAPERS = 8
MAX_CELL = 60

_STOP = {"the", "and", "for", "with", "our", "we", "can", "may", "use", "used", "uses",
         "based", "via", "from", "that", "this", "are", "was", "were", "proposed", "novel"}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def source_text(paper: dict) -> str:
    """只喂 Provider 给过的自由文本，标题/摘要/TLDR 之外的东西一律不进上下文。"""
    parts = [paper.get("title", ""), paper.get("abstract", "") or "", paper.get("tldr", "") or ""]
    return re.sub(r"\s+", " ", " ; ".join(p for p in parts if p)).strip()


def fabricated(cell: str, source: str) -> bool:
    """单元格里出现摘要中不存在的数字或英文术语 → 判定为编造。

    已知口径：中文措辞无法逐字校验（允许改写），只拦最危险的两类幻觉——具体数值与专有名词。
    """
    text, src = _norm(cell), _norm(source)
    if not text or text == UNKNOWN:
        return False
    for num in re.findall(r"\d[\d.,]*%?", text):
        if num.rstrip(".,%") and num.rstrip(".,%") not in src:
            return True
    for word in re.findall(r"[a-z][a-z0-9+.-]{2,}", text):
        if word not in _STOP and word not in src:
            return True
    return False


def _prompt(papers: list[dict], columns: list[tuple[str, str]]) -> str:
    fields = "、".join(f"{k}={label}" for k, label in columns)
    blocks = "\n\n".join(f"[{i}] id={p.get('id')}\n标题：{p.get('title', '')}\n摘要：{source_text(p)[:1200]}"
                         for i, p in enumerate(papers, 1))
    return (f"下面给出 {len(papers)} 篇论文的真实标题与摘要（来自 Crossref/arXiv，未经改写）。\n"
            f"请**只依据每篇给出的文本**填写这些字段：{fields}。\n"
            f"规则：每个字段不超过 {MAX_CELL} 字，用中文短语；文本里找不到依据的字段必须原样写「{UNKNOWN}」；"
            f"禁止用你的先验知识补全，禁止编造数值、模型名、数据集名。同一句话里也别混入别的论文的内容。\n"
            f'只输出 JSON 数组，每项形如 {{"id": "…", "{columns[0][0]}": "…", …}}，不要解释。\n\n{blocks}')


def _parse_rows(raw: Any, papers: list[dict], columns: list[tuple[str, str]]) -> list[dict]:
    """按 id 对齐（LLM 漏项/多项都不影响），并对每个单元格做落地校验。"""
    items = raw if isinstance(raw, list) else (raw.get("items") if isinstance(raw, dict) else None) or []
    by_id = {str(it.get("id")): it for it in items if isinstance(it, dict)}
    by_title = {_norm(str(it.get("title", ""))): it for it in items if isinstance(it, dict)}
    rows: list[dict] = []
    for p in papers:
        pid = str(p.get("id") or "")
        it = by_id.get(pid) or by_title.get(_norm(p.get("title", ""))) or {}
        src = source_text(p)
        cells: dict[str, str] = {}
        for key, _label in columns:
            val = str(it.get(key) or "").strip()[:MAX_CELL]
            cells[key] = val if val and not fabricated(val, src) else UNKNOWN
        rows.append({"id": pid, "title": p.get("title", ""), "year": p.get("year"),
                     "doi": p.get("doi"), "cells": cells,
                     "unknown_count": sum(1 for v in cells.values() if v == UNKNOWN)})
    return rows


def _cache_key(pid: str, papers: list[dict], columns: list[tuple[str, str]]) -> str:
    """键与论文顺序无关：同一批论文换个顺序不该再花一次 LLM 调用。"""
    payload = json.dumps([pid, sorted(str(p.get("id") or p.get("title") or "") for p in papers), columns],
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]


def _load(pid: str) -> dict:
    path = MATRIX_DIR / f"{pid}.json"
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 — 缓存缺失/损坏都按未命中处理
        return {}


def _save(pid: str, cache: dict) -> None:
    MATRIX_DIR.mkdir(parents=True, exist_ok=True)
    (MATRIX_DIR / f"{pid}.json").write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


def peek_cached(project_id: str, papers: list[dict]) -> dict | None:
    """只读缓存，绝不再花一次 LLM 调用（综述生成用得上就带上）。"""
    picked = [p for p in papers if p.get("title")][:MAX_PAPERS]
    if not picked:
        return None
    rows = _load(project_id).get(_cache_key(project_id, picked, BASE_COLUMNS))
    return {"columns": BASE_COLUMNS, "rows": rows} if rows else None


def normalize_columns(extra: Iterable[dict] | None) -> list[tuple[str, str]]:
    """自定义列：key 由后端分配（c1/c2…），label 是用户的提问原话，最多 3 列。"""
    cols = list(BASE_COLUMNS)
    for i, item in enumerate(list(extra or [])[:3]):
        label = str(item.get("label", "")).strip()[:40]
        if label:
            cols.append((f"c{i + 1}", label))
    return cols


def build_matrix(project_id: str, papers: list[dict], *, extra_columns: list[dict] | None = None,
                 use_cache: bool = True) -> dict:
    from llm import LLM_MOCK, chat_json, run_async

    papers = [p for p in papers if p.get("title")][:MAX_PAPERS]
    columns = normalize_columns(extra_columns)
    if not papers:
        return {"columns": columns, "rows": [], "note": "还没有可对比的论文"}

    key = _cache_key(project_id, papers, columns)
    cache = _load(project_id) if use_cache else {}
    if key in cache:
        return {"columns": columns, "rows": cache[key], "cached": True}

    if LLM_MOCK:
        rows = _parse_rows([], papers, columns)          # MOCK 不发网络请求，整表「未知」
    else:
        try:
            raw = run_async(chat_json(_prompt(papers, columns), max_tokens=1800, timeout=90.0))
        except Exception as exc:  # noqa: BLE001 — 抽取失败要如实标注，不给假表
            return {"columns": columns, "rows": [], "note": f"抽取暂时不可用（{str(exc)[:120]}）"}
        rows = _parse_rows(raw, papers, columns)

    cache[key] = rows
    if use_cache:
        _save(project_id, cache)
    return {"columns": columns, "rows": rows, "cached": False}
