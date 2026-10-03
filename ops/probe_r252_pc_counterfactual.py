# -*- coding: utf-8 -*-
"""轮 252 可追溯/呈现：`project_created` 占了面板第 1 格，它**挤掉了什么**？——反事实检索。

为什么做：轮 251 的 G5b 数到 `project_created`（"新建项目"这种结构性事件）在 17 个项目的面板里
各占 1 行、其中 13 行排在**第 1 格**，但那一轮显式写了「只报数值，不写它挤掉了相关记忆——那是〔推断〕」。
未决 38 的处置①（把结构性事件从召回里排掉）值不值，就悬在这格〔未测〕上。本轮把它换成实测。

现读来的事实（不是猜的）：
  · events.kind 分布（原件、mode=ro 现查）：user_note 372 / state_change 66 / decision 62 /
    intent_updated 20 / project_created 17 —— `project_created` 恰好等于有 `project_created` 的项目数；
  · `retriever.retrieve`（`companion/memory/retriever.py:44`）纯 SELECT messages + events 两路，
    本地 TF-IDF 排序，返回行带 `score`（`:101`）；
  · `_used_memory`（`dialogue_manager.py:378`）取 `turn["memory_items"][:5]`，每行
    `source = kind or role or "?"`；
  · 「学生内容出处」这个集合不是我拍的：`episodic_memory.py:50,62` 里 `user_note → "你让我记住"`、
    `user → "你说过的话"`、`assistant → "研伴说过的话"`，三个都是学生侧/学生显式说过的话；
    `project_created → "新建项目"` 是状态机自己写的。

预登记判据（跑之前写死，跑完不改口）
  H0 只读自证：被跟踪的 `data/yanban.db` 一律以 `mode=ro` 连接、用 sqlite `backup` 现场复制出
     **三份互不相同的副本**（基线臂 / 治疗臂 / 空操作臂），DELETE 只作用在副本文件上。
     跑前跑后各算一次**原件** sha256[:16] + st_mtime_ns，必须逐字相等 ⇒ 否则 RC=2（碰了线上库＝本轮作废）。
  H1 基线可复现（回算旧账的前置）：本轮重算的基线面板，必须逐字复现轮 251 读数文件
     `输出/_scratch/r251_memory_promise.json` 记的四个数（有面板行的项目数 / 面板行合计 /
     project_created 行数 / 其中排第 1 格的行数）。不等 ⇒ RC=2：拿一把复现不了旧读数的尺子去做反事实，
     "换了内容"可能只是我这次读错了（§4 收敛规则那条硬要求）。
  H2 治疗臂（反事实本体）：在副本上 `DELETE FROM events WHERE kind='project_created'`（rowcount 必须
     等于基线里 project_created 的行数，否则删的东西比看到的少 ⇒ RC=2），同一批 project 再走一遍
     `retrieve` + `_used_memory`，与基线逐项目对齐。三格读数：
       ① **面板第 1 格换了内容**的项目数（`(after[0].text or None) != (base[0].text or None)`；
          面板空掉记成 None，同时进③）；
       ② **补进来的那一行是不是真相关内容**：只对"①开火且治疗后面板非空"的项目判定，
          新第 1 行满足 **②a 出处 ∈ {user, assistant, user_note}**（学生侧）**或**
          **②b 与本轮 topic 的连续 2 字片段重叠 ≥1** ⇒ 记 1；逐条打印 source / tag / score /
          重叠片段 / 前 36 字，供人工否决我的机械判据。②的分母同屏报（≠①，也≠项目总数）。
       ③ **面板变空或变短**的项目数（`len(after) < len(base)`）——只有结构性事件的项目会掉行，
          这是处置①的**代价**，必须与②同屏报，不许只报收益。
     🔴 预测下限 P：① ≥ 13（轮 251 实测 13 个项目的第 1 格就是 project_created，删掉它第 1 格必然换）。
        ① < 13 ⇒ RC=2 —— 说明改动没落在被测读取真正打开的那份库上（假反事实比没做更坏）。
  H3 尺子有牙·第一向（空操作对照）：另一份副本上把那条 DELETE 换成删一个**不存在的 kind**
     （`kind='r252_no_such_kind'`，rowcount 必须 == 0 先自证什么都没删）⇒ 面板必须与基线**逐字相同**
     （逐项目比 (source, tag, text, event_id, score) 全序列）。有任何一项不同 ⇒ RC=2（比对机器里
     有非确定性，反事实读数作废）。
  H4 尺子有牙·第二向（证明 H3 那条"逐字相同"不是恒真）：把治疗臂某一行的 text 原地改一个字符再比，
     必须判"不同"；判"相同" ⇒ RC=2。
  判读方向**不预设**：② > 0 ⇒ 处置①「排掉结构性事件」拿到收益证据；② == 0 ⇒ 撤掉这条收益主张，
  未决 38 只剩「面板 29.3% 是无关事件」这一格。本轮**没有产品红判据**（这是测量，不是闸门）：
  所以退出码只有 0（读数成立）与 2（尺子或只读自证不过），不写 RC=3。
零模型调用、零真检索（检索是本地 TF-IDF）、零配额、零写线上库。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r252_pc_counterfactual.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sqlite3
import sys
import tempfile

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))
TRK = REPO / "data" / "yanban.db"
OUT_DIR = REPO.parent.parent / "输出"
PREV = OUT_DIR / "_scratch" / "r251_memory_promise.json"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r252cf-"))

STUDENT_SOURCES = {"user", "assistant", "user_note"}   # 出处见文件头（SOURCE_TAG / ROLE_TAG）

fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("[ok] " if ok else "[RED] ") + name + (("｜" + detail) if detail else ""))
    if not ok:
        fails.append(name)


def note(s: str) -> None:
    print(s)


def digest(p: pathlib.Path):
    b = p.read_bytes()
    return hashlib.sha256(b).hexdigest()[:16], p.stat().st_mtime_ns


def make_arm(dst: pathlib.Path, delete_kind: str | None) -> int:
    """从被跟踪库以 mode=ro 现场 backup 出**这一臂自己的**副本，然后在副本上 DELETE，返回删掉行数。"""
    src = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
    con = sqlite3.connect(str(dst))
    src.backup(con)
    src.close()
    n = 0
    if delete_kind is not None:
        n = con.execute("DELETE FROM events WHERE kind=?", (delete_kind,)).rowcount
        con.commit()
    con.close()
    return n


def bigrams(s: str) -> set[str]:
    t = re.sub(r"\s+", "", str(s))
    return {t[i:i + 2] for i in range(len(t) - 1)}


# ---------- H0：跑前指纹 ----------
sha0, mt0 = digest(TRK)

import companion.db as db_module                                  # noqa: E402
from companion.memory import retriever                            # noqa: E402
from companion.conversation import dialogue_manager as dm         # noqa: E402


def use_db(path: pathlib.Path) -> None:
    """把产品自己的单例连接指向本臂副本（`db.py:97` 写明的测试隔离通道）。"""
    if db_module._CONN is not None:
        try:
            db_module._CONN.close()
        except sqlite3.Error:
            pass
    db_module.DB_PATH = path
    db_module._CONN = None


# ---------- 人群与 topic（列名一律现读，轮 251 首跑按记忆写 `topic` 崩过半路）----------
base_file = TMP / "arm_base.db"
noop_file = TMP / "arm_noop.db"
treat_file = TMP / "arm_treat.db"
make_arm(base_file, None)
# 🔴 草稿里我把下面的 load_intent 循环写在切副本**之前** —— `db.get_conn()` 会执行
#    `PRAGMA journal_mode=WAL` + executescript(SCHEMA)（`companion/db.py:110-112`），
#    那就等于拿"只读探针"去写被跟踪库。任何产品函数调用之前，先把单例连接钉到副本上。
use_db(base_file)
ro = sqlite3.connect("file:" + base_file.as_posix() + "?mode=ro", uri=True)
ro.row_factory = sqlite3.Row
ri_cols = [r[1] for r in ro.execute("PRAGMA table_info(research_intents)")]
check("H0d 取数用的列名是从 schema 现读的", "intent_json" in ri_cols,
      "research_intents 列：" + ",".join(ri_cols))
projs = [dict(r) for r in ro.execute("SELECT id, name FROM projects ORDER BY id")]
topics: dict[str, str] = {}
for p in projs:
    it = dm.load_intent(p["id"])
    topics[p["id"]] = ((getattr(it, "topic", "") or getattr(it, "user_goal", "")
                        or p["name"] or "研究") if it else (p["name"] or "研究"))
kind_dist = [(r[0], r[1]) for r in
             ro.execute("SELECT kind, count(*) FROM events GROUP BY kind ORDER BY 2 DESC")]
ro.close()
note(f"[申报] H0 副本里 project {len(projs)} 个；events.kind 分布 "
     + json.dumps({k: v for k, v in kind_dist}, ensure_ascii=False, sort_keys=True))


def snapshot(dbfile: pathlib.Path) -> dict[str, list[dict]]:
    use_db(dbfile)
    out: dict[str, list[dict]] = {}
    for pid in topics:
        items = retriever.retrieve(pid, topics[pid], k=8)
        out[pid] = dm._used_memory({"memory_items": items})
    return out


def key(row: dict):
    return (str(row.get("source")), str(row.get("tag")), str(row.get("text")),
            row.get("event_id"), row.get("score"))


# ---------- 基线 + H1 复现旧读数 ----------
BASE = snapshot(base_file)
with_rows = [pid for pid in topics if BASE[pid]]
n_rows = sum(len(BASE[p]) for p in with_rows)
pc_rows = sum(1 for p in with_rows for r in BASE[p] if str(r["source"]) == "project_created")
pc_first = sum(1 for p in with_rows if BASE[p] and str(BASE[p][0]["source"]) == "project_created")
prev = json.loads(PREV.read_text("utf-8"))
pv = prev["project_created"]
old_quad = (prev["projects_with_rows"], prev["panel_rows"], pv["pc_rows"], pv["pc_first"])
new_quad = (len(with_rows), n_rows, pc_rows, pc_first)
check("H1 基线逐字复现轮 251 记的四个数（否则反事实的参照系不存在）", old_quad == new_quad,
      f"轮251 {old_quad}（其原件 sha {prev['tracked_sha_before']}）vs 本轮 {new_quad}（当前 sha {sha0}）")
check("H1b 面板非空的项目够多，反事实有样本", len(with_rows) >= 10, f"{len(with_rows)} 个项目")
if fails:
    note("  诊断：前置不过 ⇒ 不写任何反事实读数")
    print("判读：" + "；".join(fails) + " ⇒ COUNTERFACT_RC=2（仪器/基线复现坏了）")
    sys.exit(2)

# ---------- H2 治疗臂 ----------
n_deleted = make_arm(treat_file, "project_created")
check("H2a 治疗臂删掉的行数 == 基线面板里看到的 project_created 行数（删的是同一批东西）",
      n_deleted == pc_rows, f"DELETE rowcount {n_deleted} vs 面板 pc_rows {pc_rows}（库里该型合计 "
      f"{sum(v for k, v in kind_dist if k == 'project_created')}）")
TREAT = snapshot(treat_file)

slot1_changed: list[str] = []
shorter_or_empty: list[str] = []
for pid in with_rows:
    b, a = BASE[pid], TREAT[pid]
    bt = str(b[0]["text"]) if b else None
    at = str(a[0]["text"]) if a else None
    if bt != at:
        slot1_changed.append(pid)
    if len(a) < len(b):
        shorter_or_empty.append(pid)
check("H2b 预测下限：第 1 格换内容的项目数 >= 13（轮 251 实测第 1 格是 pc 的项目数）",
      len(slot1_changed) >= pc_first,
      f"换内容 {len(slot1_changed)} 个 vs 下限 {pc_first} 个（不足＝改动没落到被测读取打开的那份库）")

# ---------- ② 补进来的那一行是不是真相关 ----------
detail2: list[dict] = []
benefit = 0
for pid in slot1_changed:
    a = TREAT[pid]
    if not a:
        continue                                   # 面板空掉 ⇒ 只算代价③，不进②的分母
    r = a[0]
    src, txt = str(r["source"]), str(r["text"])
    ov = sorted(bigrams(txt) & bigrams(topics[pid]))
    is_stu = src in STUDENT_SOURCES
    is_ov = len(ov) > 0
    if is_stu or is_ov:
        benefit += 1
    detail2.append({"project_id": pid[:8], "topic": topics[pid][:20], "new_source": src,
                    "new_tag": str(r["tag"]), "score": r.get("score"),
                    "stu_source": is_stu, "overlap": ov[:4], "text36": txt[:36]})
denom2 = len(detail2)
note(f"[读数②] 第 1 格换内容且治疗后非空的项目 {denom2} 个（①合计 {len(slot1_changed)}）；"
     f"其中判为「真相关」{benefit} 个（②a 学生侧出处 {sum(1 for d in detail2 if d['stu_source'])}、"
     f"②b 与 topic 有连续片段重叠 {sum(1 for d in detail2 if d['overlap'])}）")
for d in detail2:
    note("    · " + json.dumps(d, ensure_ascii=False))
note(f"[读数③ 代价] 面板变空或变短的项目 {len(shorter_or_empty)} 个 / {len(with_rows)}"
     f"（其中治疗后完全空 {sum(1 for p in shorter_or_empty if not TREAT[p])} 个）")
note("[读数① ] 面板第 1 格换了内容的项目 " + str(len(slot1_changed)) + " 个 / " + str(len(with_rows)))

# ---------- H3 空操作对照：删一个不存在的 kind，面板必须逐字相同 ----------
n_noop = make_arm(noop_file, "r252_no_such_kind")
check("H3a 空操作臂的 DELETE 什么都没删（rowcount==0）", n_noop == 0, f"rowcount {n_noop}")
NOOP = snapshot(noop_file)
diffs = [pid for pid in topics if [key(r) for r in NOOP[pid]] != [key(r) for r in BASE[pid]]]
check("H3b 空操作臂面板与基线逐字相同（否则这台机器有非确定性，反事实作废）", not diffs,
      f"不同的项目 {diffs[:3]} 共 {len(diffs)} 个")

# ---------- H4 证明 H3b 那条比对不是恒真：改一个字符必须判"不同" ----------
probe_rows = [dict(r) for r in NOOP[with_rows[0]]]
if probe_rows:
    probe_rows[0]["text"] = str(probe_rows[0]["text"])[:8] + "≠"
    same = [key(r) for r in probe_rows] == [key(r) for r in BASE[with_rows[0]]]
    check("H4 把一行文本改一个字符，'逐字相同'的比对必须判不同（证明 H3b 不是恒真）", not same,
          f"判为相同={same}")

# ---------- 读数落盘 ----------
out = OUT_DIR / "_scratch" / "r252_pc_counterfactual.json"
out.write_text(json.dumps({
    "tracked_sha_before": sha0, "tracked_mtime_before": mt0,
    "baseline_quad_reproduced": {"round251": old_quad, "this_round": new_quad},
    "projects_with_rows": len(with_rows), "panel_rows": n_rows,
    "pc_rows": pc_rows, "pc_first": pc_first,
    "deleted_rows_on_copy": n_deleted, "noop_deleted_rows": n_noop,
    "cell1_slot1_changed": len(slot1_changed),
    "cell2_benefit": benefit, "cell2_denominator": denom2, "cell2_detail": detail2,
    "cell3_shorter_or_empty": len(shorter_or_empty),
    "cell3_fully_empty": sum(1 for p in shorter_or_empty if not TREAT[p]),
    "noop_diff_projects": diffs,
}, ensure_ascii=False, indent=2), "utf-8")
note("[ok] 读数已落 " + str(out))

# ---------- 收尾：再验原件没被碰 ----------
sha1_, mt1_ = digest(TRK)
check("H0z 跑完之后被跟踪库仍逐字未动（sha 与 mtime_ns 都相等）",
      (sha0, mt0) == (sha1_, mt1_), f"跑后 sha {sha1_} mtime_ns {mt1_}")

if fails:
    print("判读：" + "；".join(fails) + " ⇒ COUNTERFACT_RC=2（尺子或只读自证坏了，反事实读数作废）")
    sys.exit(2)
print("判读：H0–H4 全过 ⇒ COUNTERFACT_RC=0（收益格 ②=%d/%d、代价格 ③=%d，处置①的取舍交回拍板）"
      % (benefit, denom2, len(shorter_or_empty)))
sys.exit(0)
