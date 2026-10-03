# 轮 264 工装：只读重建 `输出/_scratch/r257_transition_pair.json`。
#
# 为什么要重建：2026-10-03 21:29→21:51 之间用户手工清理了 `输出/_scratch/`（整目录）与
# `输出/_logs/`（全部内容）。夹具服务 `ui_state_pair_server_r259.py:94` 现读那份 json 的
# `pair_projects` 当 TARGET，文件没了就跑不起来。
# 不用 `probe_r257_transition_pair.py` 原支：它的 H0b 前置要 `输出/_logs/r257_supply.log`
# 且 mtime 年龄 ≤40 分钟（那次跑的供给日志也一起没了），且它会花真检索配额。本支是纯 SQL 只读。
#
# 判据（跑前写死）：
#   P0 只读自证：连接用 `mode=ro` URI；被跟踪库 sha256[:16] 与 mtime_ns 跑前跑后逐字相等。
#   P1 面语义逐字复刻产品路由 `companion/api/router.py:487-493`：
#      `SELECT id, kind, summary FROM events WHERE project_id=? ORDER BY id DESC LIMIT 40`
#      （UI 的 `MemoryPanel.tsx:26` 不带 limit ⇒ 走默认 40），text 取 `summary[:200]`，
#      分组键 = (kind, text)，只认 kind == "state_change" 且组内恰好 2 行的项目。
#   P2 牙（三颗，缺一即 RC=2）：
#      甲 正向对照：全库 `state_change` 行总数 > 0（等于 0 说明我连的表/键名是错的，分布作废）；
#      乙 分辨力对照：至少存在一个项目**没有**重复组（否则"分组==种群"是尺子没分辨力）；
#      丙 组形自证：每个候选项目里那两行的 `id` 必须不同且 `created_at` 不同（同 id 两次=我把一行读成两行）。
#   P3 落盘：写 json（含 provenance 与逐组明细），并回读断言 `pair_projects` 与内存值逐字相等。
# 退出码：0 读数成立 / 2 尺子、只读自证或牙不过。
import hashlib
import json
import sqlite3
import sys
import time

ROOT = "E:/AIC智能体迁移包"
TRK = ROOT + "/code/yanban/data/yanban.db"
OUT = ROOT + "/输出/_scratch/r257_transition_pair.json"
KIND = "state_change"
LIMIT = 40                     # router.py:487 的默认 limit
TEXT_CUT = 200                 # router.py:494 的 summary[:200]

st0 = __import__("os").stat(TRK)
sha0 = hashlib.sha256(open(TRK, "rb").read()).hexdigest()[:16]


def bail(msg):
    print("判读：" + msg + " ⇒ PAIR_RC=2")
    sys.exit(2)


con = sqlite3.connect("file:" + TRK.replace("\\", "/") + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row

projects = [r["id"] for r in con.execute("SELECT id FROM projects ORDER BY id")]
if not projects:
    bail("P0 库里没有项目，无从分组")

all_sc = con.execute("SELECT COUNT(*) c FROM events WHERE kind=?", (KIND,)).fetchone()["c"]
if all_sc <= 0:                                    # 牙甲：正向对照
    bail("P2 甲 全库 state_change 行数 == 0 ⇒ 表名/键名读错，分组作废")

pair_projects, detail, no_dup_projects = [], {}, []
for pid in projects:
    rows = con.execute(
        "SELECT id, kind, summary, created_at FROM events WHERE project_id=? "
        "ORDER BY id DESC LIMIT ?", (pid, LIMIT)).fetchall()
    groups = {}
    for r in rows:
        if r["kind"] != KIND:
            continue
        groups.setdefault(r["summary"][:TEXT_CUT], []).append(r)
    dups = {t: rs for t, rs in groups.items() if len(rs) == 2}
    if dups:
        pair_projects.append(pid)
        for t, rs in dups.items():
            ids = sorted(x["id"] for x in rs)
            cts = [x["created_at"] for x in rs]
            if len(set(ids)) != 2 or len(set(cts)) != 2:      # 牙丙：组形自证
                bail("P2 丙 项目 %s 的『两行』其实是同一行：ids=%s created_at=%s" % (pid, ids, cts))
            detail[pid] = detail.get(pid, []) + [
                {"text": t, "ids": ids, "created_at": cts}]
    elif groups:
        no_dup_projects.append(pid)

if len(pair_projects) == 0:
    bail("P1 分组后没有任何项目出现两行同文 state_change（种群=%d）⇒ 与轮 256 记录不符，不猜 pid"
         % len(projects))
if not no_dup_projects:                                    # 牙乙：分辨力对照
    bail("P2 乙 每个项目都有重复组 ⇒ 尺子没分辨力（分组把全种群吞了）")

payload = {
    "pair_projects": pair_projects,
    "population_projects": len(projects),
    "state_change_rows_total": all_sc,
    "dup_groups_per_project": detail,
    "provenance": {
        "rederived_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "why": "原文件随 2026-10-03 用户手工清理 输出/_scratch 一起丢失；本份由只读 SQL 重建",
        "ruler": "复刻 router.py:487-494 的面语义（ORDER BY id DESC LIMIT 40、summary[:200]、kind==state_change）",
        "tracked_db_sha16": sha0,
        "generator": "输出/scripts/probe_r264_pair_rederive.py",
    },
}
blob = json.dumps(payload, ensure_ascii=False, indent=2)
open(OUT, "w", encoding="utf-8", newline="\n").write(blob)
back = json.loads(open(OUT, encoding="utf-8").read())
if back["pair_projects"] != pair_projects:                 # P3 回读自证
    bail("P3 回读的 pair_projects 与内存值不等")

st1 = __import__("os").stat(TRK)
sha1 = hashlib.sha256(open(TRK, "rb").read()).hexdigest()[:16]
if sha1 != sha0 or st1.st_mtime_ns != st0.st_mtime_ns:
    bail("P0 被跟踪库跑后被改动：sha %s→%s" % (sha0, sha1))

print("种群 %d 个项目｜全库 state_change 行 %d｜重复组项目 %d 个（无重复组的项目 %d 个）"
      % (len(projects), all_sc, len(pair_projects), len(no_dup_projects)))
print("pair_projects = %s" % pair_projects)
for pid in pair_projects:
    for g in detail[pid]:
        print("  %s｜ids=%s｜created_at=%s｜text=%s" % (pid[:8], g["ids"], g["created_at"], g["text"][:40]))
print("被跟踪库 sha16 %s｜mtime_ns %d → %d（逐字相等＝只读）" % (sha1, st0.st_mtime_ns, st1.st_mtime_ns))
print("落盘 %s" % OUT)
print("判读：P0–P3 全过 ⇒ PAIR_RC=0")
sys.exit(0)
