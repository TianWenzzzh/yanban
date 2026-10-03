# -*- coding: utf-8 -*-
"""轮 251 可追溯/呈现：面板那句「点开看是哪几条、**各自来自哪里**」，每行到底给不给得出"哪里"。

现读来的事实（不是猜的）：
  · `webui/src/pages/Companion.tsx:863` 的文案承诺"各自来自哪里"；
  · 每行渲染 `· [{m.tag}] {m.text}`（`:870`），**只有** `typeof m.event_id === "number"` 才多出
    一颗「看这一条」跳转钮（`:871-877`，`setMemFocus` + 切到 memory 页）；
  · `_used_memory`（`companion/conversation/dialogue_manager.py:380-384`）里
    `source = kind or role or "?"`、`tag = episodic_memory.source_tag(kind or "", role or "")`、
    `event_id = m.get("id")`；而 `retriever.retrieve`（`companion/memory/retriever.py:53-63`）
    两路取数：messages 行**只有 role 没有 id**、events 行**只有 kind 有 id**。
⇒ 于是有两问：①**出处标签**是不是每行都有（能判红：某行 tag 空或就是 "?" ⇒ 那句承诺落空）；
   ②**可跳转**覆盖率多少（申报：只有 events 来的行有「看这一条」）。

预登记判据（跑之前写死，跑完不改口）
  G0 连得上＋只读自证：把被跟踪的 `data/yanban.db` 用 sqlite backup 复制到临时库，`db.DB_PATH`
     指副本；跑完再算**原件** sha256 + mtime_ns，与跑前逐字相等 ⇒ 否则 RC=2（碰了线上库＝本轮作废）。
  G0d 列名现读：`PRAGMA table_info(research_intents)` 必须含 `intent_json`，取数走产品自己的
     `dialogue_manager.load_intent`。🔴 首跑我按记忆写了 `topic` 列 ⇒ `OperationalError` 崩在半路、
     零判读行（留档 `输出/_logs/r251_memory_promise_run1_traceback.log`），这一格就是给那个坑的牙。
  G1 静态腿（控件真在场）：`Companion.tsx` 里 `typeof m.event_id === "number"` 恰好命中 1 次；
     🔴 同一条判据作用在 `webui/src/App.tsx` 必须命中 0 次（证明这条 grep 不是恒真）。
  G2 分母：库里有多少 project、其中多少 project 的 messages/events 两路合计有候选行（够 retrieve 取样）。
  G3 主判据（能咬人）：逐 project 调产品自己的 `retriever.retrieve(pid, topic, k=8)`，喂进
     `_used_memory`，取面板会列出的那几条 ⇒ **每行 tag 必须非空且不等于 "?"**、source 必须非空。
     有任一行不满足 ⇒ MEMPROMISE_RC=3（文案承诺"各自来自哪里"，屏上那行给不出"哪里"）。
  G4 尺子有牙（植入，不碰产品代码）：造一行既无 kind 又无 role 的记录喂 `_used_memory`，
     G3 那把尺**必须**抓到它；抓不到 ⇒ RC=2（G3 恒真，本轮"每行都有出处"三个字都不许写）。
  G5 申报（不判）：可跳转覆盖率 = 面板行里 `event_id` 是数字的条数 / 总条数，按 project 分布打印；
     以及 kind/role 的构成（events vs messages）。🔴 覆盖率低**不判红**——聊天行没有 id 是设计如此
     （`dialogue_manager.py:382` 注释写明"不许编一个"），它只是这句承诺的兑现方式差异。
  G5b 申报（不判）：`project_created` 这类**结构性事件**在面板里的占比、排第几位、文本是否逐字同一种
     （首版读数里它恰好等于 project 数 17/17 ⇒ 每个项目的面板都带着"项目建了"这一条）。
     🔴 只报数值，不写"它挤掉了相关记忆"——那是〔推断〕，要另立判据才许说。
  G6 读数落 `输出/_scratch/r251_memory_promise.json`。
零模型调用、零真检索（检索是本地 TF-IDF）、零配额；RC：0 通过／3 有行给不出出处／2 仪器或只读自证不过。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r251_memory_promise.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sqlite3
import sys
import tempfile

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))
TRK = REPO / "data" / "yanban.db"
WEBUI = REPO / "webui" / "src"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r251mem-"))
COPY = TMP / "readcopy.db"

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


# ---------- G0 ----------
sha0, mt0 = digest(TRK)
src = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
dst = sqlite3.connect(str(COPY))
src.backup(dst)
dst.close()
src.close()
sha_after_copy, mt_after_copy = digest(TRK)
check("G0a 只读复制建好，原件 sha/mtime 没动",
      COPY.is_file() and (sha0, mt0) == (sha_after_copy, mt_after_copy),
      "原件 sha " + sha0 + " mtime_ns " + str(mt0))

import companion.db as db_module                        # noqa: E402
db_module.DB_PATH = COPY                                # 🔴 一切查询打在副本上
db_module._CONN = None
from companion.memory import retriever                  # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402
check("G0b 产品函数取得到（import 的是仓内那一份）",
      hasattr(retriever, "retrieve") and hasattr(dm, "_used_memory"),
      "retriever=" + str(getattr(retriever, "__file__", "?")))

# ---------- G1 静态腿 ----------
TX = (WEBUI / "pages" / "Companion.tsx").read_text("utf-8", errors="replace")
KEY = 'typeof m.event_id === "number"'
hit_main = TX.count(KEY)
other = WEBUI / "App.tsx"
hit_other = other.read_text("utf-8", errors="replace").count(KEY) if other.is_file() else -1
check("G1 跳转控件的判据会红会绿：Companion.tsx 命中 1 次、App.tsx 命中 0 次",
      hit_main == 1 and hit_other == 0,
      f"Companion={hit_main} App={hit_other}（App 不在盘上记 -1）")

# ---------- G2 分母 ----------
con = sqlite3.connect("file:" + COPY.as_posix() + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
# 🔴 列名一律先现读 schema 再用（首跑我按记忆写了 `research_intents.topic` ⇒ OperationalError，
#    崩在半路、零判读行；留档 输出/_logs/r251_memory_promise_run1_traceback.log）。
ri_cols = [r[1] for r in con.execute("PRAGMA table_info(research_intents)")]
check("G0d 取数用的列名是从 schema 现读的（不是我猜的）", "intent_json" in ri_cols,
      "research_intents 列：" + ",".join(ri_cols))
projs = [dict(r) for r in con.execute("SELECT id, name FROM projects ORDER BY id")]
topics: dict[str, str] = {}
for p in projs:
    it = dm.load_intent(p["id"])          # 产品自己的反序列化（dialogue_manager.py:51）
    topics[p["id"]] = (getattr(it, "topic", "") or getattr(it, "user_goal", "")
                       or p["name"] or "研究") if it else (p["name"] or "研究")
n_msg = con.execute("SELECT count(*) FROM messages").fetchone()[0]
n_evt = con.execute("SELECT count(*) FROM events").fetchone()[0]
note(f"[申报] G2 副本里有 project {len(projs)} 个、messages {n_msg} 行、events {n_evt} 行"
     f"（原件 sha {sha0}，被跟踪库未改）")
per = []
for p in projs:
    q = (topics.get(p["id"]) or p["name"] or "研究")
    items = retriever.retrieve(p["id"], q, k=8)
    panel = dm._used_memory({"memory_items": items})
    rows = [{"source": m["source"], "tag": m["tag"], "text": m["text"],
             "jump": isinstance(m["event_id"], int)} for m in panel]
    if rows:
        per.append({"project_id": p["id"], "topic": q[:28], "retrieved": len(items),
                    "listed": len(rows), "rows": rows})

total = sum(len(x["rows"]) for x in per)
check("G2b 真流量里确实取到了面板行（否则本轮无从判读）", total > 0,
      f"project 有 {len(per)} 个、面板行合计 {total} 条")
if fails:
    note("  诊断：前置不过 ⇒ 不写任何产品结论")
    print(f"判读：{len(fails)} 条前置不过 ⇒ MEMPROMISE_RC=2（仪器没连上）")
    sys.exit(2)

# ---------- G3 主判据 ----------
bad = [(x["project_id"], r["source"], r["tag"]) for x in per for r in x["rows"]
       if not str(r["tag"]).strip() or str(r["tag"]).strip() == "?" or not str(r["source"]).strip()]
check("G3 主判据：面板列出的每一行都给得出出处标签（文案承诺『各自来自哪里』）",
      not bad, f"面板 {total} 行里给不出的 {len(bad)} 行 {bad[:3]}")

# ---------- G4 植入：无 kind 无 role 的行必须被 G3 那把尺抓到 ----------
planted = dm._used_memory({"memory_items": [{"summary": "R251PLANTED 没有任何来源字段" + ("字" * 200)}]})
prow = planted[0]
caught = ((not str(prow["tag"]).strip()) or str(prow["tag"]).strip() == "?"
          or not str(prow["source"]).strip())
check("G4 尺子有牙：造一行既无 kind 又无 role 的记录，G3 的判据必须抓到它", caught,
      f"植入行 source={prow['source']!r} tag={prow['tag']!r} 抓到={caught}")

# ---------- G5 申报：可跳转覆盖率 ----------
jump = sum(1 for x in per for r in x["rows"] if r["jump"])
note("[申报] G5 面板 %d 行里，带「看这一条」跳转钮（来自 events、有 id）的 %d 行 = %.3f；"
     "其余来自聊天行（无 id，只有标签，这是设计如此，不判红）"
     % (total, jump, jump / total if total else 0.0))
kinds: dict[str, int] = {}
for x in per:
    for r in x["rows"]:
        k = str(r["source"])
        kinds[k] = kinds.get(k, 0) + 1
note("[申报] G5 source 构成：" + json.dumps(kinds, ensure_ascii=False, sort_keys=True))

# ---------- G5b 申报：结构性事件（project_created）是不是每项目必现、排在第几 ----------
# 为什么量它：source 构成里 project_created 恰好等于 project 数（17/17）⇒ 它每条面板都在，
# 于是"参考了 N 条"里至少有一条是"项目建了"这种与本轮问题无关的结构性事件。这是**观察**，
# 要先把它量成数值（排第几、文本是否逐字相同），不要直接写成"它挤掉了相关记忆"（那是推断）。
pc_first = pc_rows = pc_distinct = pc_total = 0
texts: dict[str, int] = {}
for x in per:
    for i, r in enumerate(x["rows"]):
        r["rank"] = i + 1
        if str(r["source"]) == "project_created":
            pc_rows += 1
            if i == 0:
                pc_first += 1
            t = str(r.get("text") or "")
            texts[t] = texts.get(t, 0) + 1
pc_distinct = len(texts)
top = max(texts.items(), key=lambda kv: kv[1]) if texts else ("", 0)
note("[申报] G5b project_created 共 %d 行（面板合计 %d 行），排在**第 1 位**的有 %d 行；"
     "去重后的文本有 %d 种，最常见一种占 %d 行（占该型 %.3f）"
     % (pc_rows, total, pc_first, pc_distinct, top[1], top[1] / pc_rows if pc_rows else 0.0))
readings_b = {"pc_rows": pc_rows, "pc_first": pc_first, "pc_distinct_texts": pc_distinct,
              "pc_top_count": top[1], "pc_top_text": top[0][:60]}

out = REPO.parent.parent / "输出" / "_scratch" / "r251_memory_promise.json"
out.write_text(json.dumps({"tracked_sha_before": sha0, "tracked_mtime_before": mt0,
                           "projects_with_rows": len(per), "panel_rows": total,
                           "jumpable_rows": jump, "bad_rows": bad,
                           "plant_caught": caught, "project_created": readings_b,
                           "per_project": per[:40]},
                          ensure_ascii=False, indent=2), "utf-8")
note("[ok] G6 读数已落 " + str(out))

# ---------- 收尾：再验原件没被碰 ----------
sha1_, mt1_ = digest(TRK)
check("G0c 跑完之后被跟踪库仍逐字未动（sha 与 mtime_ns 都相等）",
      (sha0, mt0) == (sha1_, mt1_), f"跑后 sha {sha1_} mtime_ns {mt1_}")

hard = [f for f in fails if not f.startswith("G3")]
if hard:
    print("判读：" + "；".join(hard) + " ⇒ MEMPROMISE_RC=2（尺子或只读自证坏了，读数作废）")
    sys.exit(2)
if bad:
    print("判读：G3 有 %d 行给不出出处标签 ⇒ MEMPROMISE_RC=3（产品红，读数照写）" % len(bad))
    sys.exit(3)
print("判读：G1–G4 全过 ⇒ MEMPROMISE_RC=0（每行都有出处标签；可跳转覆盖率只是申报，不判红）")
sys.exit(0)
