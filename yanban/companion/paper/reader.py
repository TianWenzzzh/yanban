"""B1 结构化精读：节级块树 + 句对齐 + 锚定批注 + 句级译缓存。

块指纹绑定原文：原文改动后批注/译文显式标 stale，不静默重锚。
"""
from __future__ import annotations

import hashlib
import re

from companion import db

KINDS = ("view", "method", "data", "question")
_SENT_SPLIT = re.compile(r"(?<=[.!?。！？])\s+")


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def sha16(text: str) -> str:
    return hashlib.sha256(norm(text).encode("utf-8")).hexdigest()[:16]


def split_sentences(text: str) -> list[str]:
    cleaned = norm(text)
    if not cleaned:
        return []
    parts = [p.strip() for p in _SENT_SPLIT.split(cleaned) if p.strip()]
    return parts or [cleaned]


def build_blocks(parsed: dict) -> list[dict]:
    blocks = []
    for section, text in (parsed.get("sections") or {}).items():
        cleaned = norm(text)
        if not cleaned:
            continue
        blocks.append({
            "id": f"{section}:0",
            "section": section,
            "text": cleaned,
            "sentences": split_sentences(cleaned),
            "sha": sha16(cleaned),
        })
    return blocks


def blocks_by_id(blocks: list[dict]) -> dict[str, dict]:
    return {b["id"]: b for b in blocks}


def list_annotations(project_id: str, filename: str, blocks: dict[str, dict]) -> list[dict]:
    conn = db.get_conn()
    rows = conn.execute(
        "SELECT id, block_id, sentence_idx, kind, note, anchor_sha, created_at, updated_at "
        "FROM reader_annotations WHERE project_id=? AND filename=? ORDER BY id",
        (project_id, filename),
    ).fetchall()
    out = []
    for row in rows:
        block = blocks.get(row["block_id"])
        out.append({
            "id": row["id"], "block_id": row["block_id"], "sentence_idx": row["sentence_idx"],
            "kind": row["kind"], "note": row["note"], "anchor_sha": row["anchor_sha"],
            "created_at": row["created_at"], "updated_at": row["updated_at"],
            "stale": block is None or block["sha"] != row["anchor_sha"],
        })
    return out


def add_annotation(project_id: str, filename: str, blocks: dict[str, dict], body: dict) -> dict:
    kind = (body or {}).get("kind", "")
    note = norm((body or {}).get("note", ""))
    block_id = (body or {}).get("block_id", "")
    if kind not in KINDS:
        raise ValueError(f"批注类型必须是 {KINDS} 之一")
    if not note:
        raise ValueError("批注内容不能为空")
    block = blocks.get(block_id)
    if block is None:
        raise KeyError(block_id)
    anchor = (body or {}).get("anchor_sha", "")
    if anchor != block["sha"]:
        raise LookupError("原文指纹不符：批注锚已失效，请重新选择原文")
    sentence_idx = int((body or {}).get("sentence_idx", -1))
    if sentence_idx >= len(block["sentences"]):
        raise ValueError("句序号超出该块范围")
    conn = db.get_conn()
    now = db.utcnow()
    cur = conn.execute(
        "INSERT INTO reader_annotations (project_id, filename, block_id, sentence_idx, kind, note, anchor_sha, created_at, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (project_id, filename, block_id, sentence_idx, kind, note, anchor, now, now),
    )
    conn.commit()
    return {"id": int(cur.lastrowid or 0), "block_id": block_id, "sentence_idx": sentence_idx,
            "kind": kind, "note": note, "anchor_sha": anchor, "stale": False}


def delete_annotation(project_id: str, filename: str, annotation_id: int) -> bool:
    conn = db.get_conn()
    cur = conn.execute(
        "DELETE FROM reader_annotations WHERE id=? AND project_id=? AND filename=?",
        (annotation_id, project_id, filename),
    )
    conn.commit()
    return cur.rowcount > 0


def cached_translations(project_id: str, filename: str, block: dict, lang: str) -> list[dict]:
    conn = db.get_conn()
    rows = conn.execute(
        "SELECT sentence_idx, source_sha, text FROM reader_translations "
        "WHERE project_id=? AND filename=? AND block_id=? AND lang=?",
        (project_id, filename, block["id"], lang),
    ).fetchall()
    cache = {row["sentence_idx"]: row for row in rows}
    out = []
    for idx, sentence in enumerate(block["sentences"]):
        row = cache.get(idx)
        fresh = row is not None and row["source_sha"] == block["sha"]
        out.append({"idx": idx, "text": sentence,
                    "translation": row["text"] if fresh else None, "cached": bool(fresh)})
    return out


def put_translation(project_id: str, filename: str, block: dict, lang: str, idx: int, text: str) -> None:
    conn = db.get_conn()
    conn.execute(
        "INSERT INTO reader_translations (project_id, filename, block_id, sentence_idx, lang, source_sha, text, created_at) "
        "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(project_id, filename, block_id, sentence_idx, lang) "
        "DO UPDATE SET source_sha=excluded.source_sha, text=excluded.text, created_at=excluded.created_at",
        (project_id, filename, block["id"], idx, lang, block["sha"], text, db.utcnow()),
    )
    conn.commit()
