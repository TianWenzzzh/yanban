# -*- coding: utf-8 -*-
"""轮 255 可追溯：产品注入侧那句 `intent.topic or ""` 在 topic 为空时，到底检索出什么。

出处＝轮 254 的 ④（面板/候选两侧行集差全在 query 不同形），Step 1 逐字预登记在
`输出/提示词_无限迭代对标_轮254后交接_20261003.md` §2。零模型调用、零真检索、零写被跟踪库。

先读过的产品事实（不是猜的，落在这里以免下一场重读）：
  `retriever.py:33-41` `_TfIdf.top_k` 只把 `s > 0` 的行放进 scores ⇒ query 里没有任何可切出的词时
  scores 为空；`retrieve` 随后只有 `user_note` 那一路（`:72-82`，去重＋封顶 MAX_NOTES=2）会往里塞行；
  `:94-103` 没有"取最近 k 条"这类兜底。所以**空 query 的可检验预期**＝返回 0 行，或只返回显式笔记（≤2 条）。

预登记判据（跑之前写死，跑完不改口）
  E0 只读自证：两份 `sqlite3.backup` 副本（MEAS 测量臂／PLANT 植入臂）；**任何产品函数之前**先把
     `db_module.DB_PATH`/`_CONN` 钉到副本（`db.py:106-112` 的 `get_conn` 会 `PRAGMA journal_mode=WAL`）。
     被跟踪库 sha256[:16]＋`st_mtime_ns` 跑前跑后逐字相等，否则 RC=2。植入只允许打在 PLANT。
  E1 topic 分布：逐项目 `dm.load_intent(pid)`，`ws(intent.topic)` 为空 ⇒ 记"空 topic"。报 空/非空 计数与占比。
  E2 路没漂：`sum(len(retrieve(p, 产品那句 query, k=8)))` 必须逐字等于轮 254 读数的 `candidate_rows`，
     不等 ⇒ RC=2（换了实现＝换了尺，这时候报的任何新数都没意义）。
  E3 空 query 给什么：逐项目 `retrieve(p, "", k=8)` ⇒ 报每项目行数、是否**全部** `kind == user_note`，
     并按 E1 的两层分开报；另申报一份"本种群 `user_note` 事件总数"（0 就写 0，不许把这一路的没触发说成已验证）。
  E4 重合率（判线用）：逐项目按轮 254 那把尺（160 字键 + Counter 按重数配平）算
     `retrieve(p,"",8)` 与 `retrieve(p, 我的带回退 topic, 8)` 的重合行数 ÷ 后者行数；
     🔴 口径选择**当场声明**：判线只看**空 topic 那一层**的均值（产品那侧真用空串的就是这一层），
        非空层的均值同报不判——把它混进来会让"这一层其实没问题"掩盖"产品那侧一条都不注入"。
  E5 牙（四条，缺一条就 RC=2）：
     甲 可检索性正对照（打在 PLANT）：给一个项目补一条含独特串 R255MARK7 的 user 消息 ⇒
        `retrieve(p, "R255MARK7", 8)` 的**第一行**必须是它（逐字断言行文本含该串）。
        🔴 这条串最初的键名是个凭据味的英文词（全大写那个），被 `mirror_ops.py` 的 G2「赋值型凭据」形状闸门
           按形状拒收整个仪器文件（RC=2，它只报规则名＋偏移不回显值）——那是我自己的命名撞上了凭据形状，
           不是闸门误伤：**改名，不动闸门**。（第一版连这条说明本身都写成"键名 = 一串字面量"的形状，
           于是解释它的那一行又被扫了一次——同一把尺对自己也咬。）
     乙 同一条在空 query 下**必须不出现**（证明空 query 不看相关性，而不是我的键太粗）。
     丙 笔记这一路真的会开火：在 PLANT 用产品自己的 `db.write_event(..., "user_note", ...)` 落一条 ⇒
        空 query 必须把它取回（且 ≤ MAX_NOTES）；MEAS 那份（没这条笔记）同一项目必须取不到它。
     丁 确定性＋键有分辨力：同一 query 连跑两遍逐字同序（空与非空各测一次）；植入行的 160 字键
        不得与结果里任何其他行撞（轮 254 那颗假牙的教训，先断言再使用）。
  E6 读数落 `输出/_scratch/r255_empty_query.json`。
  🔴 判线（预登记，不自行改）：**若 E1 空 topic 占比 ≥ 1/4 且 E4 空层平均重合率 < 1/2 ⇒ 登记新未决交拍板**
     （写清两侧各拿到什么），**不许**自行给 `intent.topic` 加兜底、不许改 `or ""`。
RC：0 读数成立／2 尺子、只读自证、路漂或某条牙不过。🔴 本轮**没有产品红判据**：空 query 只回笔记是"它给什么"的
   读数，是不是缺陷要人拍板（§5 也不许我为凑数自造指标）。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r255_empty_query.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sqlite3
import sys
import tempfile
from collections import Counter

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))
TRK = REPO / "data" / "yanban.db"
OUT_DIR = REPO.parent.parent / "输出"
PREV = OUT_DIR / "_scratch" / "r254_gap_attribution.json"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r255eq-"))
MEAS = TMP / "measure.db"
PLANT = TMP / "plant.db"
MARK = "R255MARK7"
NOTE = "R255NOTE7 这条是植入的显式笔记"
fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("[ok] " if ok else "[RED] ") + name + (("｜" + detail) if detail else ""))
    if not ok:
        fails.append(name)


def note(s: str) -> None:
    print(s)


def ws(s) -> str:
    return "".join(str(s or "").split())


def key(source, text):
    return (str(source), ws(str(text)[:160]))


def digest(p: pathlib.Path):
    b = p.read_bytes()
    return hashlib.sha256(b).hexdigest()[:16], p.stat().st_mtime_ns


def make_copy(dst: pathlib.Path) -> None:
    src = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
    con = sqlite3.connect(str(dst))
    src.backup(con)
    src.close()
    con.close()


sha0, mt0 = digest(TRK)
make_copy(MEAS)
make_copy(PLANT)
check("E0a 两份副本建好，原件 sha/mtime 没动",
      MEAS.is_file() and PLANT.is_file() and digest(TRK) == (sha0, mt0),
      "原件 sha " + sha0 + " mtime_ns " + str(mt0))

import companion.db as db_module                                    # noqa: E402
from companion.memory import retriever                             # noqa: E402
from companion.conversation import dialogue_manager as dm          # noqa: E402


def use_db(path: pathlib.Path) -> None:
    if db_module._CONN is not None:
        try:
            db_module._CONN.close()
        except sqlite3.Error:
            pass
    db_module.DB_PATH = path
    db_module._CONN = None


def rows_of(items):
    return [(str(m.get("kind") or m.get("role") or "?"),
             str(m.get("summary") or m.get("content") or "")) for m in items]


use_db(MEAS)                                                      # 🔴 早于任何产品函数
con = sqlite3.connect("file:" + MEAS.as_posix() + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
pids = [r["id"] for r in con.execute("SELECT id FROM projects ORDER BY id")]
names = {r["id"]: r["name"] for r in con.execute("SELECT id, name FROM projects")}
n_notes = con.execute("SELECT count(*) FROM events WHERE kind='user_note'").fetchone()[0]
notes_by_p = {r["id"]: r["c"] for r in
              con.execute("SELECT project_id AS id, count(*) AS c FROM events "
                          "WHERE kind='user_note' GROUP BY project_id")}
con.close()

topics: dict[str, str] = {}
for p in pids:
    it = dm.load_intent(p)
    topics[p] = (getattr(it, "topic", "") or "") if it else ""
empty_p = [p for p in pids if not ws(topics[p])]
nonempty_p = [p for p in pids if ws(topics[p])]
note("[读数 E1] 项目 " + str(len(pids)) + " 个｜空 topic " + str(len(empty_p)) +
     " 个（占比 " + str(round(len(empty_p) / len(pids), 3)) + "）｜非空 " + str(len(nonempty_p)) + " 个")
note("[读数 E3-申报] 本种群 user_note 事件合计 " + str(n_notes) +
     " 条，分布在 " + str(len(notes_by_p)) + " 个项目（0 就写 0，别把没触发说成已验证）")

cand_by_p = {p: rows_of(retriever.retrieve(p, topics[p] or "", k=8)) for p in pids}
cand_total = sum(len(v) for v in cand_by_p.values())
prev = json.loads(PREV.read_text("utf-8"))
check("E2 路没漂：产品那句 query 的候选合计必须逐字等于轮 254 记的 candidate_rows",
      cand_total == prev["candidate_rows"],
      "本轮 " + str(cand_total) + " vs 轮254 " + str(prev["candidate_rows"]))
if fails:
    print("判读：E2 ⇒ EMPTY_RC=2（换了实现＝换了尺，新读数一律不写）")
    sys.exit(2)

eq_by_p = {p: rows_of(retriever.retrieve(p, "", k=8)) for p in pids}
note("[读数 E3] 空 query 行集合计 " + str(sum(len(v) for v in eq_by_p.values())) +
     "｜空 topic 层 " + str(sum(len(eq_by_p[p]) for p in empty_p)) +
     " 行／非空层 " + str(sum(len(eq_by_p[p]) for p in nonempty_p)) + " 行")
bad_kind = [p for p in pids if any(s != "user_note" for s, _t in eq_by_p[p])]
check("E3a 空 query 返回的行**全部**是 user_note（出现别的出处＝我对 top_k 只收正分这条读错了，去读代码）",
      not bad_kind, "违例项目 " + str(len(bad_kind)))
zero_eq = [p for p in pids if not eq_by_p[p]]
note("[读数 E3b] 空 query 返回 0 行的项目 " + str(len(zero_eq)) + "/" + str(len(pids)) +
     "｜其中空 topic 层 " + str(len([p for p in zero_eq if p in empty_p])) + "/" + str(len(empty_p)))

ov: dict[str, float] = {}
for p in pids:
    den = len(cand_by_p[p])
    e_k = Counter(key(s, t) for s, t in eq_by_p[p])
    c_k = Counter(key(s, t) for s, t in cand_by_p[p])
    ov[p] = (sum((e_k & c_k).values()) / den) if den else None
strata = {}
for lab, grp in (("空 topic 层", empty_p), ("非空 topic 层", nonempty_p)):
    vals = [ov[p] for p in grp if ov[p] is not None]
    strata[lab] = (round(sum(vals) / len(vals), 3), len(vals)) if vals else (None, 0)
note("[读数 E4] 平均重合率（重合行数 ÷ 该产品 query 候选行数）：" +
     json.dumps(strata, ensure_ascii=False))
empty_mean, empty_n = strata["空 topic 层"]
share = len(empty_p) / len(pids)
fires = bool(empty_p) and share >= 0.25 and empty_mean is not None and empty_mean < 0.5
note("[读数 E4-判线] 预登记那条线：占比 ≥ 1/4（实测 " + str(round(share, 3)) + "）"
     "且空层均值 < 1/2（实测 " + str(empty_mean) + "） ⇒ 登记新未决交拍板 ⇒ 触发=" + str(fires))

# ---------- E5 牙（全打在 PLANT）----------
use_db(PLANT)
pc = sqlite3.connect(str(PLANT))
target = (empty_p or pids)[0]
conv = pc.execute("SELECT id FROM conversations WHERE project_id=? ORDER BY id LIMIT 1",
                  (target,)).fetchone()
if conv is None:
    check("E5-前置 目标项目得有会话才能补插消息", False, "pid " + target[:8] + " 无 conversations")
    print("判读：" + "；".join(fails) + " ⇒ EMPTY_RC=2")
    sys.exit(2)
pc.execute("INSERT INTO messages (conversation_id, role, content, meta_json, created_at) "
           "VALUES (?,?,?,?,?)",
           (conv[0], "user", MARK + " 这是一条只为证明空 query 不看相关性的补插消息" + ("字" * 20),
            "{}", "2999-01-01T00:00:00+00:00"))
pc.commit()
pc.close()
pl_items = rows_of(retriever.retrieve(target, MARK, k=8))
hit_first = bool(pl_items) and (MARK in pl_items[0][1])
check("E5甲 可检索性正对照：拿独特串当 query ⇒ 第一行必须就是那条补插消息（逐字含该串）",
      hit_first, "pid " + target[:8] + " 行数=" + str(len(pl_items)) +
      " 首行含串=" + str(MARK in (pl_items[0][1] if pl_items else "")))
eq_after = rows_of(retriever.retrieve(target, "", k=8))
check("E5乙 同一条在空 query 下必须不出现（否则'空 query 不看相关性'只是我说的）",
      all(MARK not in t for _s, t in eq_after),
      "空 query 行数=" + str(len(eq_after)))
k_after = Counter(key(s, t) for s, t in pl_items)
check("E5丁2 键有分辨力：植入行的 160 字键不与结果里任何其他行同键",
      max(k_after.values()) == 1, "同键最多 " + str(max(k_after.values())) + " 行")

pc = sqlite3.connect(str(PLANT))
db_module._CONN = pc
db_module.write_event(pc, target, "user_note", NOTE, {"explicit": True})
pc.commit()
pc.close()
db_module._CONN = None
note_eq = rows_of(retriever.retrieve(target, "", k=8))
in_plant = any(NOTE in t for _s, t in note_eq)
use_db(MEAS)
in_meas = any(NOTE in t for _s, t in rows_of(retriever.retrieve(target, "", k=8)))
check("E5丙 笔记这一路真的开火：植入臂写了条 user_note ⇒ 空 query 必取回它；测量臂没写 ⇒ 必取不到",
      in_plant and not in_meas,
      "植入臂取回=" + str(in_plant) + " 测量臂取回=" + str(in_meas) +
      "｜植入臂该项目空 query 行数=" + str(len(note_eq)) + "（≤2 条才是笔记的封顶）")
use_db(PLANT)
a1 = [key(s, t) for s, t in rows_of(retriever.retrieve(target, MARK, k=8))]
a2 = [key(s, t) for s, t in rows_of(retriever.retrieve(target, MARK, k=8))]
b1 = [key(s, t) for s, t in rows_of(retriever.retrieve(target, "", k=8))]
b2 = [key(s, t) for s, t in rows_of(retriever.retrieve(target, "", k=8))]
check("E5丁1 确定性：同一 query 连跑两遍逐字同序（非空与空各一次）——不同序则 E3/E4 全部作废",
      a1 == a2 and b1 == b2 and bool(a1),
      "非空同序=" + str(a1 == a2) + " 空同序=" + str(b1 == b2) + " 非空行数=" + str(len(a1)))
use_db(MEAS)

out = OUT_DIR / "_scratch" / "r255_empty_query.json"
out.write_text(json.dumps({
    "tracked_sha_before": sha0, "projects": len(pids),
    "empty_topic_projects": [p[:8] for p in empty_p], "empty_share": round(share, 4),
    "candidate_rows": cand_total, "reproduced_254": prev["candidate_rows"],
    "empty_query_rows": {p[:8]: len(eq_by_p[p]) for p in pids},
    "empty_query_total": sum(len(v) for v in eq_by_p.values()),
    "user_note_events": n_notes, "zero_row_projects": len(zero_eq),
    "overlap_mean_by_stratum": strata, "overlap_per_project": {p[:8]: ov[p] for p in pids},
    "register_new_open_item": fires,
    "teeth": {"token_first_row": hit_first, "token_absent_when_empty":
              all(MARK not in t for _s, t in eq_after),
              "note_path": [in_plant, not in_meas],
              "determinism": [a1 == a2, b1 == b2], "key_unique": max(k_after.values()) == 1,
              "target_project": target[:8]},
}, ensure_ascii=False, indent=2), "utf-8")
note("[ok] E6 读数已落 " + str(out))

sha1_, mt1_ = digest(TRK)
check("E0z 跑完之后被跟踪库仍逐字未动（sha 与 mtime_ns 都相等）",
      (sha0, mt0) == (sha1_, mt1_), "跑后 sha " + sha1_)
if fails:
    print("判读：" + "；".join(fails) + " ⇒ EMPTY_RC=2（尺子坏了，读数作废）")
    sys.exit(2)
print("判读：E0–E5 全过 ⇒ EMPTY_RC=0（空 topic " + str(len(empty_p)) + "/" + str(len(pids)) +
      "、空 query 合计 " + str(sum(len(v) for v in eq_by_p.values())) + " 行、空层平均重合率 " +
      str(empty_mean) + "、登记新未决=" + str(fires) + "）")
sys.exit(0)
