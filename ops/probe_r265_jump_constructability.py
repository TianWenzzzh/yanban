# -*- coding: utf-8 -*-
"""轮 265 S3：跳转这一支在本地有多少项目真走得通（只读、零模型调用、零真检索）。

出处＝v24 接棒件 §2 预登记的轮 265 Step 1 的 S3。为什么要这一跑：
  「点了『看这一条』但那条不在清单里」这一支要到屏上，得先有一个**目标事件落在窗口外**的项目；
  轮 264 那套夹具（TARGET 只有 11 条事件）里两颗跳转按钮的目标**都**在窗口内 ⇒ 缺失态在那儿构造不出来。
  现读机制（file:line，不是猜）：召回侧 `companion/memory/retriever.py:58-61` 取的是
  `ORDER BY id DESC LIMIT 100`，面板侧 `companion/api/router.py:491-493` 取的是 `LIMIT 40`
  ⇒ 事件数 >40 的项目才有「召回得到、面板画不出」的结构余量；TF-IDF 按相关度排序不按 id，
  所以第 41–100 名完全可能进 top。这个余量到底有多少项目用得上，就是本轮的分母问题。

判据（跑前写死；红了只能改测量并把理由追加在这里，判据实质不许放宽）
  Z0 只读自证：被跟踪库 sha256[:16] 与 mtime_ns 跑前跑后逐字相等；一切取数都在 `sqlite3.backup`
     副本上，且 `db.DB_PATH` 在**任何产品函数之前**钉到副本（`get_conn` 会建表并留 WAL）。
  Z1 面语义＝产品自己的路由：面板窗口 id 集**现调** `router.list_memories(pid)`（不手抄 SQL），
     同时用复刻 SQL（`ORDER BY id DESC LIMIT 40`）独立算一份；跳转目标＝`_used_memory` 的口径
     ＝ `retriever.retrieve(pid, intent.topic or "", k=8)` 里带 `id` 的那些（聊天行没有 id ⇒ 没按钮），
     再截前 5 条（`dialogue_manager.py:384` 的 `[:5]`）。
  Z2 牙（四颗，缺一即 RC=2）：
     甲 面语义对账：每个项目「路由返回的 id 列」与「复刻 SQL 的 id 列」逐字相等（不等＝我读错了面）；
     乙 正向对照：至少一个项目的跳转目标**全部**落在窗口内（否则"走得通"不可达，比率没有正向那一半）；
     丙 分辨力对照：至少一个项目**有**目标落在窗口外；否则「缺失态」这一支在种群上根本没有对象。
        🔴 首跑更正（见下面 Z2 丙 那段代码注释）：这一条不按 RC=2 走而是独立 RC=3——"没有对象"是
        读数而不是尺子坏了，屏面那一腿据此只能记"未自然构造"，不许读成"0%"；
     丁 解析条数自证：被数过的项目数 == 权威项目数 `SELECT COUNT(*) FROM projects`（不等＝我的
        分组扫描漏了条目，"没有 X" 全部作废）。
  Z3 地板与分母：有跳转目标的项目数 ≥10 才出占比；<10 ⇒ **RC=3**（这份分布不充当读数，
     既不读成"没问题"也不读成"有问题"），逐项目明细仍落 json 供屏面那一腿挑靶。
  Z4 落盘：写 `输出/_scratch/r265_constructability.json` 并回读断言逐字相等（含两项候选：
     「两态齐备」（同一项目既有窗口内又有窗口外的目标 ⇒ 屏面甲乙两趟用同一夹具）与
     「只有窗口外」；候选为空就如实写空数组，不猜 pid）。
天花板（跑前写死）：①全部是**本地被跟踪库的副本**种群，线上分母未测（`check_cloud_drift.py`
  自轮 248 起连不上）；②`intent.topic` 是历史存档值，本轮不重跑意图抽取，所以"这个项目当时真被
  跳转到过没有"不在这个读数里；③retrieve 的 `k` 用产品默认 8（`_mentor_kwargs:327`），不是拍的。
退出码：0 读数成立／2 尺子、只读自证或牙不过／3 分母不足地板（分布不充当读数）。
用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r265_jump_constructability.py
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
TRK = REPO / "data" / "yanban.db"
SCR = ROOT / "输出" / "_scratch"
COPY = SCR / "r265s3_copy.db"
OUT = SCR / "r265_constructability.json"
PANEL_LIMIT = 40          # router.py:485 的默认 limit（UI 调用不带 limit）
RECALL_K = 8              # dialogue_manager.py:327
USED_HEAD = 5             # dialogue_manager.py:384 的 [:5]
PROJECT_FLOOR = 10


def bail(msg: str) -> None:
    print("判读：" + msg + " ⇒ S3_RC=2", flush=True)
    sys.exit(2)


st0 = os.stat(TRK)
sha0 = hashlib.sha256(TRK.read_bytes()).hexdigest()[:16]

if COPY.exists():
    COPY.unlink()
src = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
dst = sqlite3.connect(str(COPY))
src.backup(dst)
src.close()
dst.close()

sys.path.insert(0, str(REPO))
import companion.db as db_module                       # noqa: E402

db_module.DB_PATH = COPY                               # 🔴 早于任何产品函数
db_module._CONN = None

from companion.api import router                       # noqa: E402
from companion.conversation import dialogue_manager as dm   # noqa: E402
from companion.memory import retriever                 # noqa: E402

rc = sqlite3.connect("file:" + COPY.as_posix() + "?mode=ro", uri=True)
rc.row_factory = sqlite3.Row
n_projects_auth = rc.execute("SELECT COUNT(*) c FROM projects").fetchone()["c"]
projects = [r["id"] for r in rc.execute("SELECT id FROM projects ORDER BY id")]
if not projects:
    bail("Z0 副本里没有项目")


def window_sql(pid: str) -> list:
    return [int(r["id"]) for r in rc.execute(
        "SELECT id FROM events WHERE project_id=? ORDER BY id DESC LIMIT ?", (pid, PANEL_LIMIT))]


def targets(pid: str, topic: str) -> list:
    """跳转按钮的落点集合＝_used_memory 的口径（带 id 的那些、截前 5）。"""
    items = retriever.retrieve(pid, topic, k=RECALL_K)
    return [int(m["id"]) for m in items[:USED_HEAD] if isinstance(m.get("id"), int)]


rows, no_intent, empty_topic, face_mismatch, ev40 = [], 0, 0, [], 0
for pid in projects:
    intent = dm.load_intent(pid)
    if intent is None:
        no_intent += 1                              # 路由这一条会 404（router.py:488-489），不混进分母
        continue
    topic = intent.topic or ""
    if not topic:
        empty_topic += 1
    win_route = [int(m["id"]) for m in router.list_memories(pid)["memories"]]
    win_sql = window_sql(pid)
    if win_route != win_sql:
        face_mismatch.append(pid)
    tg = targets(pid, topic)
    n_ev = rc.execute("SELECT COUNT(*) c FROM events WHERE project_id=?", (pid,)).fetchone()["c"]
    if n_ev > PANEL_LIMIT:
        ev40 += 1
    rows.append({"pid": pid, "topic": topic[:60], "events": n_ev, "window": len(win_route),
                 "targets": tg, "inside": [t for t in tg if t in set(win_route)],
                 "outside": [t for t in tg if t not in set(win_route)]})

if len(rows) + no_intent != n_projects_auth:
    bail("Z2 丁 被数过的项目 %d（+无 intent %d）≠ 权威项目数 %d ⇒ 扫描漏条目，所有『没有 X』作废"
         % (len(rows), no_intent, n_projects_auth))
if face_mismatch:
    bail("Z2 甲 面语义对账不过：%d 个项目路由与复刻 SQL 的窗口 id 列不等，例 %s"
         % (len(face_mismatch), face_mismatch[:3]))

with_t = [r for r in rows if r["targets"]]
all_in = [r for r in with_t if not r["outside"]]
any_out = [r for r in with_t if r["outside"]]
both = [r for r in any_out if r["inside"]]
n_tgt = sum(len(r["targets"]) for r in with_t)
n_out = sum(len(r["outside"]) for r in with_t)
if not with_t:
    bail("Z2 甲/乙 种群上一个跳转目标都没有 ⇒ 尺子没开火，这一份分布不说明任何事")
if not all_in:
    bail("Z2 乙 没有任何一个项目的目标全在窗口内 ⇒ 『走得通』不可达，比率缺正向那一半")

payload = {
    "population_projects": n_projects_auth, "projects_scanned": len(rows),
    "projects_without_intent_row": no_intent,
    "projects_with_intent_topic_empty": empty_topic,
    "projects_over_panel_limit": ev40,
    "projects_with_targets": len(with_t), "targets_total": n_tgt, "targets_outside": n_out,
    "rate_projects_all_inside": [len(all_in), len(with_t)],
    "rate_projects_any_outside": [len(any_out), len(with_t)],
    "candidates_two_state": [r["pid"] for r in both][:12],
    "candidates_only_outside": [r["pid"] for r in any_out if not r["inside"]][:12],
    "detail": rows,
    "provenance": {
        "generator": "输出/scripts/probe_r265_jump_constructability.py",
        "copy": str(COPY), "tracked_sha16_before": sha0,
        "rulers": "窗口＝router.list_memories 与复刻 SQL（ORDER BY id DESC LIMIT 40）双向对账；"
                  "目标＝retriever.retrieve(pid, intent.topic, k=8)[:5] 里带 id 的那些",
    },
}
blob = json.dumps(payload, ensure_ascii=False, indent=2)
OUT.write_text(blob, "utf-8")
back = json.loads(OUT.read_text("utf-8"))
if back["rate_projects_any_outside"] != payload["rate_projects_any_outside"]:
    bail("Z4 回读与内存值不等")

st1 = os.stat(TRK)
sha1 = hashlib.sha256(TRK.read_bytes()).hexdigest()[:16]
if sha1 != sha0 or st1.st_mtime_ns != st0.st_mtime_ns:
    bail("Z0 被跟踪库跑后被改动：sha %s→%s" % (sha0, sha1))

print("种群 %d 项目（有 intent 且被扫到 %d｜topic 为空 %d｜事件数>40 的 %d）"
      % (n_projects_auth, len(rows), empty_topic, ev40))
print("有跳转目标的项目 %d｜目标总数 %d｜其中落在窗口外 %d" % (len(with_t), n_tgt, n_out))
print("全在窗口内（走得通）%d/%d｜含窗口外目标（缺失态可达）%d/%d"
      % (len(all_in), len(with_t), len(any_out), len(with_t)))
print("两态齐备（同一项目既有内又有外）%d 个｜只有窗口外 %d 个"
      % (len(both), len([r for r in any_out if not r["inside"]])))
print("candidates_two_state = %s" % payload["candidates_two_state"][:6])
print("被跟踪库 sha16 %s｜mtime_ns %d → %d（逐字相等＝只读）" % (sha1, st0.st_mtime_ns, st1.st_mtime_ns))
print("落盘 %s" % OUT)

if len(with_t) < PROJECT_FLOOR:
    print("判读：Z3 地板不过（有目标的项目只有 %d 份＜%d）⇒ 这份分布不充当读数，S3_RC=3"
          % (len(with_t), PROJECT_FLOOR))
    sys.exit(3)
if not any_out:
    # 🔴 首跑更正：预登记的丙写的是「至少一个项目有目标落在窗口外，否则 RC=2」，但首跑落笔时只接了
    #    甲/乙/丁三条 bail（留档 输出/_logs/r265_s3_probe.log 那次 RC=0），而读数恰好就落在丙的「否则」
    #    分支上（含窗口外目标 0/16）。这不是"尺子坏了"而是"这一支在种群上根本没有对象"⇒ 按预登记的
    #    后果走，并给它一个独立退出码（照未决 24 的三态口径）：分布照样成立（明细已落 json），
    #    但屏面那一腿不许读成"0%"，只能记"未自然构造"。
    print("判读：Z2 丙 种群上没有任何一个项目的跳转目标落在窗口外（0/%d）⇒ 缺失态在本地不可自然构造；"
          "走得通 %d/%d 这一半仍成立，屏面那一腿记『未自然构造』，S3_RC=3" % (len(with_t), len(all_in), len(with_t)))
    sys.exit(3)
print("判读：Z0–Z4 全过 ⇒ S3_RC=0 读数成立")
sys.exit(0)
