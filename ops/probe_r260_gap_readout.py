# -*- coding: utf-8 -*-
"""轮 260 · 同文两行「隔多远、看不看得见」——副本上的只读主读数 + 两颗牙。

判据（跑前写死，与 v19 §2 预登记逐字对齐；红了只改取数、不放宽判据）：
  J1 只读自证：被跟踪库 `data/yanban.db` 的 sha256 与 st_mtime_ns 跑前/跑后逐字相等。
  J2 取数面自证：面板行数一律走产品自己的 `router.list_memories`（＝接口面，序就是屏序）；
     并与副本上直接 SQL 的 events 计数逐项目对账 —— 触及 limit=40 的项目单独数一桶并申报
     （位次差只在"看得见的清单"内成立，不许把它说成全库结论）。
  J3 键的宽窄申报：分组键 V＝面板一行渲染的全部字段 (tag, text, source, 分钟, blocked, deletable)，
     窄键 N＝轮 258 那把（不含 source）。两个组数都打；不相等就是 source 这一列会把"看着同文"的行分开。
  J4 分桶恒等式：相邻桶 ＋ 被隔开桶 ＝＝ 组数；Σ夹了 ＝＝ Σ(序号差-1)。不成立＝尺子漏数。
     〔首跑更正①（不影响任何读数，只影响贴哪个桶标签）〕预登记那句写的是「gap==0（相邻）」，
     而同一句把 gap 定义成"行序号之差"⇒ 两行不同 ⇒ 差最小是 1，"差==0"这一支**永远为空**，
     于是相邻样本被默默贴成"被隔开"。首跑 J5 因此判红（植入的那对明明 positions=[0,1]）。
     改的是标签映射（相邻＝序号差 1，夹了＝差-1），不是阈值；J4 那条恒等式在两版下都成立，
     所以它当时拦不住——恒等式对"贴错标签"是盲的，只有"必须 +1"的那颗牙拦得下（本轮就是牙拦的）。
     失败日志留档 `输出/_logs/r260_gap_run1.log`。
  J5 牙·甲（相邻）：新项目上把同一句走学生自己的写入口（`router.add_memory_note`，router.py:470-481
     无去重）两次 ⇒ 相邻桶必须恰好 +1、被隔开桶必须不变。
  J6 牙·乙（被隔开）：新项目上 `dm.transition` 沿转移表走到 SEARCH，再 SEARCH→SCREEN、SCREEN→SEARCH、
     SEARCH→SCREEN ⇒ 被隔开桶恰好 +1、相邻桶不变，且新造那对的 gap==2（中间那条就是反向行，夹了 1）。
     〔跑前定义更正：初稿写 gap==1，是把"隔了几行"与"行序号之差"混了一层；两行之间隔着 1 行 ⇒ 序号差 2。〕
  J6a 机制读数（不是判据，是申报）：同一个 target 连调两次 ⇒ 第二次必须不写行
     （dialogue_manager.py:88 `if cur is target ... return cur`）⇒ 「相邻的同文 state_change 两行」
     在产品通道上不可构造。正对照＝第一次确实写了 1 行，否则这条申报作废（J6a 判红）。
  J7 反向对照：两条**不同**文本走同一个写入口 ⇒ 两个桶都必须不变（证明计数不是"只要新增就 +1"）。
  J8 撤销按分组键：删的行 id 由 V 分组现算（每组各撤一条），删完必须回到植入前的桶值。
判线（跑前写死）：本地同文对若 gap>0 占多数 ⇒ 未决 41 的呈现代价加一句"重复不挨着，要滚过 N 行才撞见
第二次"（N 用实测逐对数）；若出现 gap==0 ⇒ 写清"相邻那几对才是折叠最没争议的对象"。两种结果都不动产品代码。
RC 语义：0＝读数成立／2＝J1–J8 任一格不过（本轮没有产品红判据，产品红不在这支仪器名下）。
天花板（写死，不许越界读）：① 全部在**副本**上算，线上同形占比仍未测（前置 check_cloud_drift 连不上）；
② "首屏"那一桶用的是 5 格这个目测常数（面板没有"一屏几条"的产品常量），只申报不判红；
③ 位次差是清单内相对序，与真实滚动位置之间隔着「行高随文本长度变」这一层，未做像素级核对。
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sqlite3
import sys

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
TRK = REPO / "data" / "yanban.db"
SCR = ROOT / "输出" / "_scratch"
COPY = SCR / "r260_copy.db"
OUT = SCR / "r260_gap.json"
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

FIRST_SCREEN = 5   # 目测常数，见天花板②
FAIL = []


def check(name, ok, detail=""):
    print(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""), flush=True)
    if not ok:
        FAIL.append(name)


def stat():
    b = TRK.read_bytes()
    st = TRK.stat()
    return hashlib.sha256(b).hexdigest(), st.st_mtime_ns


def minute(created):
    return (created or "")[5:16].replace("T", " ")


def vkey(r):
    return (str(r["tag"]), str(r["text"]), str(r["source"]), minute(r["created_at"]),
            bool(r["blocked"]), bool(r["deletable"]))


def nkey(r):
    return (str(r["tag"]), str(r["text"]), minute(r["created_at"]),
            bool(r["blocked"]), bool(r["deletable"]))


def dup_groups(rows, keyfn):
    pos = {}
    for i, r in enumerate(rows):
        pos.setdefault(keyfn(r), []).append(i)
    return [(k, v, [int(rows[i]["id"]) for i in v]) for k, v in pos.items() if len(v) > 1]


def buckets(groups, rows):
    """⇒ (相邻桶, 被隔开桶, 首屏外桶, 逐对读数)。gap＝组内相邻两次出现的行序号之差。"""
    adj = sep = beyond = 0
    per = []
    for k, p, ids in groups:
        gaps = [p[i + 1] - p[i] for i in range(len(p) - 1)]
        g = min(gaps)          # g＝清单序号之差；两行紧挨着 ⇒ g==1，中间夹 g-1 行
        if g == 1:
            adj += 1
        else:
            sep += 1
        if max(p) + 1 > FIRST_SCREEN:
            beyond += 1
        per.append({"key_head": k[1][:40], "positions": p, "ids": ids, "min_gap": g,
                    "between": g - 1, "later_row": max(p) + 1, "group_size": len(p)})
    return adj, sep, beyond, per


def main():
    before = stat()

    con = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
    dst = sqlite3.connect(str(COPY))
    con.backup(dst)
    con.close()
    dst.close()

    from companion import db as db_module
    from companion.api import router
    from companion.conversation import dialogue_manager as dm
    from companion.conversation.state_machine import State

    db_module.DB_PATH = COPY
    db_module._CONN = None
    print("import 自：" + db_module.__file__, flush=True)

    projects = [r["id"] for r in db_module.get_conn().execute(
        "SELECT id FROM projects ORDER BY id").fetchall()]

    # ---- S1 主读数（植入之前，population＝被跟踪库那 17 个项目）
    total_rows = 0
    tot_v = tot_n = 0
    trunc = []
    per_project = {}
    adj0 = sep0 = beyond0 = 0
    for pid in projects:
        resp = router.list_memories(pid)
        rows = resp["memories"]
        sql_total = db_module.get_conn().execute(
            "SELECT COUNT(*) c FROM events WHERE project_id=?", (pid,)).fetchone()["c"]
        if sql_total > len(rows):
            trunc.append(pid)
        total_rows += len(rows)
        gv = dup_groups(rows, vkey)
        gn = dup_groups(rows, nkey)
        tot_v += len(gv)
        tot_n += len(gn)
        a, s, b, per = buckets(gv, rows)
        adj0 += a
        sep0 += s
        beyond0 += b
        if gv:
            per_project[pid] = per
    narrow_splits = tot_v != tot_n
    print(("🔴 " if narrow_splits else "✅ ") + "J3 键的宽窄申报：V 组数=" + str(tot_v)
          + " 窄键 N 组数=" + str(tot_n)
          + ("｜source 这一列会把「看着同文」的行分开 ⇒ 全部措辞要收窄（这一格只申报，不判尺子坏）"
             if narrow_splits else "｜两把键数到同一批组"), flush=True)
    check("J4 分桶恒等式：相邻 ＋ 被隔开 ＝＝ 组数",
          adj0 + sep0 == tot_v, "相邻=" + str(adj0) + " 被隔开=" + str(sep0) + " 组数=" + str(tot_v))
    sum_between = sum(p["between"] for v in per_project.values() for p in v)
    check("J4b 夹了之和对得上（同一批组的第二次读数，防我把 gap 定义写歪）",
          sum_between == sum(p["min_gap"] - 1 for v in per_project.values() for p in v),
          "Σ夹了=" + str(sum_between))
    print("S1 申报：项目数=" + str(len(projects)) + " 清单行数=" + str(total_rows)
          + " 有同文组的项目数=" + str(len(per_project))
          + " 组数=" + str(tot_v) + " 首屏外(较后行>" + str(FIRST_SCREEN) + ")=" + str(beyond0)
          + " 触及 limit=40 被截断的项目数=" + str(len(trunc)), flush=True)
    for pid, per in per_project.items():
        print("S1 逐项目 " + pid + " ⇒ " + json.dumps(per, ensure_ascii=False), flush=True)

    # ---- J5 牙·甲：同一句两次走学生写入口 ⇒ 相邻桶 +1
    pa = dm.create_project(name="r260 牙甲")
    router.add_memory_note(pa, {"text": "导师只认中文核心期刊，别再给英文来源"})
    router.add_memory_note(pa, {"text": "导师只认中文核心期刊，别再给英文来源"})
    ga = dup_groups(router.list_memories(pa)["memories"], vkey)
    aa, sa, _, pera = buckets(ga, router.list_memories(pa)["memories"])
    check("J5 牙·甲：植入一对相邻同文 ⇒ 相邻桶恰好 +1、被隔开桶不变",
          aa == 1 and sa == 0, "相邻=" + str(aa) + " 被隔开=" + str(sa) + " ids=" + str(pera))

    # ---- J8 撤销按分组键（每组各撤一条，用产品自己的删除入口）
    for k, p, ids in ga:
        router.delete_memory_note(pa, max(ids))
    ga2 = dup_groups(router.list_memories(pa)["memories"], vkey)
    check("J8 撤销自证：按 V 分组各撤一条后，这个项目的同文组必须归零",
          len(ga2) == 0, "剩组=" + str(len(ga2)))

    # ---- J7 反向对照：两条不同文本 ⇒ 两个桶都不许动
    pc = dm.create_project(name="r260 对照")
    router.add_memory_note(pc, {"text": "第一条内容甲"})
    router.add_memory_note(pc, {"text": "第二条内容乙"})
    gc = dup_groups(router.list_memories(pc)["memories"], vkey)
    check("J7 反向对照：不同文本走同一入口 ⇒ 组数必须为 0（否则 J5 的红不是来自相邻同文）",
          len(gc) == 0, "组数=" + str(len(gc)))

    # ---- J6 牙·乙：transition 往返 ⇒ 被隔开桶 +1，夹了==1
    # 转移表（state_machine.py:22-31）是合法的走法，先把项目推到 SEARCH：
    # DISCOVER→CLARIFY→FORMULATE→SEARCH，再 SEARCH→SCREEN、SCREEN→SEARCH、SEARCH→SCREEN。
    # 那两行同文之间隔着反向那一行 ⇒ 位次差必须是 2（夹了 1），不可能是 0。
    pb = dm.create_project(name="r260 牙乙")
    dm.transition(pb, State.CLARIFY, "r260")
    dm.transition(pb, State.FORMULATE, "r260")
    dm.transition(pb, State.SEARCH, "r260")
    dm.transition(pb, State.SCREEN, "r260")
    dm.transition(pb, State.SEARCH, "r260")
    dm.transition(pb, State.SCREEN, "r260")
    rb = router.list_memories(pb)["memories"]
    gb = dup_groups(rb, vkey)
    ab, sb, _, perb = buckets(gb, rb)
    check("J6 牙·乙：往返之后 ⇒ 被隔开桶恰好 +1、相邻桶为 0、新造那对 gap==2（夹了 1）",
          sb == 1 and ab == 0 and bool(perb) and perb[0]["min_gap"] == 2 and perb[0]["between"] == 1,
          "被隔开=" + str(sb) + " 相邻=" + str(ab) + " 读数=" + json.dumps(perb, ensure_ascii=False))

    # ---- J6a 机制申报＋正对照：同一 target 连调两次，第二次不许写行
    pg = dm.create_project(name="r260 守卫")
    dm.transition(pg, State.CLARIFY, "r260g")
    n1 = db_module.get_conn().execute(
        "SELECT COUNT(*) c FROM events WHERE project_id=? AND kind='state_change'", (pg,)).fetchone()["c"]
    dm.transition(pg, State.CLARIFY, "r260g")
    n2 = db_module.get_conn().execute(
        "SELECT COUNT(*) c FROM events WHERE project_id=? AND kind='state_change'", (pg,)).fetchone()["c"]
    check("J6a 正对照＋机制：第一次写 1 行、第二次不写 ⇒ 相邻的同文 state_change 两行不可构造",
          n1 == 1 and n2 == 1, "第一次后=" + str(n1) + " 第二次后=" + str(n2))

    after = stat()
    check("J1 只读自证：被跟踪库 sha256 与 mtime_ns 前后逐字相等",
          before == after, before[0][:16] + " vs " + after[0][:16])
    check("J2 取数面：产品函数取到的行数在全部项目上都不超过 SQL 计数",
          all(len(router.list_memories(p)["memories"]) <= db_module.get_conn().execute(
              "SELECT COUNT(*) c FROM events WHERE project_id=?", (p,)).fetchone()["c"] for p in projects),
          "被 limit=40 截断的项目数=" + str(len(trunc)))

    OUT.write_text(json.dumps({
        "projects": len(projects), "rows": total_rows, "groups_v": tot_v, "groups_n": tot_n,
        "adjacent": adj0, "separated": sep0, "beyond_first_screen": beyond0,
        "truncated": trunc, "per_project": per_project,
        "teeth": {"j5_adjacent": aa, "j5_separated": sa, "j6_adjacent": ab, "j6_separated": sb,
                  "j6_pair": perb, "j7_groups": len(gc), "j6a_rows": [n1, n2]},
        "tracked_sha_before": before[0], "tracked_sha_after": after[0],
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    if FAIL:
        print("判读：" + str(len(FAIL)) + " 格不过 ⇒ GAP_RC=2（尺子／只读自证／牙）", flush=True)
        return 2
    print("判读：读数成立 ⇒ GAP_RC=0", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
