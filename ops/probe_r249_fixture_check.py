# -*- coding: utf-8 -*-
"""轮 249 夹具自检：只读打开**夹具自己的临时库**，问「这一轮程序到底有没有依据」。

为什么查它：屏面仪器 V1 判红——交付正文里连范围内的 `[1]` 都没了、`#paper-` 锚 0 颗，
行为与 `papers==[]` 时 `strip_dangling_citations` 全删标记完全同形。这分不清两种可能：
  (a) 我的桩论文根本没落到下游 ⇒ 清洗链取到空列表 ⇒ **夹具没接上**（RC=2 是对的，该修夹具）；
  (b) 论文落了、清洗链仍当它不存在 ⇒ **产品缺陷**（那才是本轮要落的读数）。
判据（现读 db.py 建表语句取的列名，第一次跑我按记忆写了 `projects.topic` ⇒ OperationalError，
已在 `输出/_logs/r249_schema.log` 留档）：
  Q1 项目行在场（列：id/name/state）
  Q2 `papers` 里该项目条目数（列：project_id）
  Q3 助手消息的 `meta_json` 里 `kind` / `paper_count`（列：messages.conversation_id → conversations.project_id）
  Q4 交付正文里 `[` 与 `】` 的残留数
判读：
  Q2 == 0 或交付轮 paper_count == 0              ⇒ FIXTURE_RC=2（夹具没接上，屏面读数作废，不写任何产品结论）
  Q2 >= 2 ∧ 交付轮 paper_count >= 2 ∧ 正文有 `[` ⇒ FIXTURE_RC=0（夹具接上了＝屏面读数的健康对照）
  Q2 >= 2 ∧ 交付轮 paper_count >= 2 ∧ 正文零标记 ⇒ FIXTURE_RC=3（产品红）
  其余                                           ⇒ FIXTURE_RC=2（读数不落在预登记的型里，只留档）
（首跑这份自检只写了后两型，于是把"夹具接上了"那一格读成 RC=2 ⇒ 补一条判读分支；屏面判据一条没放宽。）
全程只读（sqlite URI `mode=ro`），开的是本轮 TMP 那份库，不碰被跟踪的 data/yanban.db。
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import sys

db = pathlib.Path(sys.argv[1])
if not db.exists():
    print(f"FIXTURE_RC=2｜库文件不在：{db}")
    sys.exit(2)

con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True)
con.row_factory = sqlite3.Row
print(f"[r249-fixture-check] db={db}（只读）")

projects = [dict(r) for r in con.execute("select id, name, state from projects order by created_at")]
print(f"Q1 projects={len(projects)} {[(p['id'], p['state']) for p in projects]}")
if not projects:
    print("判读：库里没有项目行 ⇒ 会话根本没建起来 ⇒ FIXTURE_RC=2")
    sys.exit(2)
pid = projects[-1]["id"]

pc = con.execute("select count(*) from papers where project_id=?", (pid,)).fetchone()[0]
print(f"Q2 papers(项目 {pid}) = {pc}")

rows = [dict(r) for r in con.execute(
    "select m.role, m.content, m.meta_json from messages m "
    "join conversations c on c.id = m.conversation_id "
    "where c.project_id = ? order by m.rowid", (pid,))]
print(f"Q3 消息行数 = {len(rows)}（角色序列 {[r['role'] for r in rows]}）")

assist = [r for r in rows if r["role"] == "assistant"]
metas, marks = [], []
for r in assist:
    try:
        meta = json.loads(r["meta_json"] or "{}")
    except Exception as e:  # noqa: BLE001
        meta = {"_parse_err": str(e)}
    body = r["content"] or ""
    metas.append((meta.get("kind"), meta.get("paper_count"), len(body),
                  sorted(k for k in meta if k not in ("kind", "paper_count"))))
    marks.append((body.count("["), body.count("】"), body.count("#paper-")))
print(f"Q3 助手行 (kind, paper_count, 长度, 其余键) = {metas}")
print(f"Q4 助手行 (『[』数, 『】』数, 正文里 #paper- 串数) = {marks}")

intent = con.execute("select intent_json from research_intents where project_id=?", (pid,)).fetchone()
gate = {}
if intent:
    try:
        gate = json.loads(intent["intent_json"]).get("extra", {})
    except Exception as e:  # noqa: BLE001
        print(f"  intent extra 解析失败：{e}")
print(f"Q5 intent.extra 的记账键 = {sorted(gate)} ｜ gate_fires={gate.get('gate_fires')} "
      f"｜ clean_deletions={gate.get('clean_deletions')}")

last_body = assist[-1]["content"] if assist else ""
last_meta = {}
if assist:
    try:
        last_meta = json.loads(assist[-1]["meta_json"] or "{}")
    except Exception:  # noqa: BLE001
        last_meta = {}
pcount = last_meta.get("paper_count") or 0

if pc >= 2 and pcount >= 2 and last_body.count("[") >= 1:
    print(f"判读：夹具接上了——程序有依据（papers={pc}、交付轮 paper_count={pcount}）且交付正文仍带角标"
          f"（『[』{last_body.count('[')} 处）⇒ FIXTURE_RC=0（屏面读数的健康对照）")
    sys.exit(0)
if pc >= 2 and pcount >= 2 and last_body.count("[") == 0:
    print(f"判读：程序有依据（papers={pc}、交付轮 paper_count={pcount}）而交付正文零角标 ⇒ 产品红 ⇒ FIXTURE_RC=3")
    sys.exit(3)
if pc == 0 or pcount == 0:
    print(f"判读：桩论文没落到下游（papers={pc}、交付轮 paper_count={pcount}）⇒ 夹具没接上，"
          "屏面读数作废 ⇒ FIXTURE_RC=2")
    sys.exit(2)
print(f"判读：不落在预登记三型（papers={pc}, paper_count={pcount}, 正文 '[' 数={last_body.count('[')}）"
      "⇒ FIXTURE_RC=2")
sys.exit(2)
