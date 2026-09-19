"""User Profile 记忆：稳定用户画像。"""
from __future__ import annotations

import json

from companion import db


def upsert_user(user_id: str, profile: dict) -> dict:
    conn = db.get_conn()
    conn.execute(
        "INSERT INTO users (id, profile_json, created_at) VALUES (?,?,?) "
        "ON CONFLICT(id) DO UPDATE SET profile_json=excluded.profile_json",
        (user_id, json.dumps(profile, ensure_ascii=False), db.utcnow()),
    )
    conn.commit()
    return {"user_id": user_id, "profile": profile}


def get_profile(user_id: str) -> dict:
    row = db.get_conn().execute("SELECT profile_json FROM users WHERE id=?", (user_id,)).fetchone()
    return json.loads(row["profile_json"]) if row else {}


def snapshot(user_id: str) -> dict:
    return {"user_id": user_id, "profile": get_profile(user_id)}
