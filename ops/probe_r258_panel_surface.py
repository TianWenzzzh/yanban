# -*- coding: utf-8 -*-
"""轮 258 可追溯＋呈现：面板（`MemoryPanel.tsx`）把「同文两行」画成什么样——先证渲染层，再数可见字段。

出处＝v17 接棒件 §2 预登记的轮 258 Step 1（逐字照走）。零模型调用、**零配额**（只走产品入口
`dm.create_project`/`dm.set_state`/`dm.transition` ＋只读 SQL）；只在 `sqlite3.backup` 的两份副本上跑
（MEAS 测量臂／PLANT 植入臂）。只读自证比前几轮加严一层：主库 sha256[:16]＋`st_mtime_ns` 跑前后逐字相等，
**并且**五张表（events/messages/conversations/projects/research_intents）的行数跑前后逐一相等；
WAL/SHM 旁文件的字节机制不由本项目控制 ⇒ 只申报不判。
本轮**没有产品红判据**（"两行该不该折叠"是口径，交拍板；🔴 不许自己改 `MemoryPanel.tsx`/`router.py`/`total` 语义）。

先读过的产品/前端事实（现读，跑前写死）：
  `companion/api/router.py:484-500` `GET /memory/{pid}/all`：`SELECT id,kind,summary,detail_json,created_at
  FROM events WHERE project_id=? ORDER BY id DESC LIMIT ?`（默认 40、上限 200），每行 `text=summary[:200]`、
  `blocked=any(b in summary)`、`source=source_label(...)`、`tag=source_tag(...)`、`deletable=kind=="user_note"`、
  `total=len(out)`。
  `webui/src/pages/MemoryPanel.tsx`：`:26` 打这颗端点；`:29` `const ms: Mem[] = d.memories || []`；`:31` `onCount?.(ms.length)`；
  `:140` 标题句「系统记得的 {items.length} 条」；`:150` 空态守卫 `items.length === 0`；`:154` 清单盒子 `max-h-[46vh]`＋`overflow-y-auto`；
  `:155` `items.map(m => (`；`:156` `key={m.id}`；`:163` `{m.tag}`；`:165` `{m.text}`；
  `:167` `data-testid={`mem-source-${m.id}`}`；`:168` `出处：{m.source || "无出处记录"}`；
  `:179` `{(m.created_at || "").slice(5, 16).replace("T", " ")}` ⇒ **屏上时间只到分钟**；
  `:13` 注释自陈「身份只认库里那行 id：文本相同是巧合，不是同一条」；`:145-148`「这条不在当前清单里…最近 40 条之内」。

预登记判据（跑前写死；红了只能改**测量**并把理由写在这里，判据实质不许放宽）
  P1 **渲染层形状先证**（纯文本、零产品调用；🔴 先剥注释再判形状，且 `m.id` 那条只管 `return (` 之后的渲染段）：
     a) 剥注释后 `items.map(` 恰好 1 处且落在渲染段内；b) 渲染段内没有 `items.filter(`/`items.slice(`/`items.sort(`
     （＝前端不折叠、不切片、不重排）；c) 标题句「系统记得的 {items.length} 条」恰 1 处、空态守卫那处另计
     （两处各司其职，都在场才算读通）；d) 文本槽 `{m.text}`、标签槽 `{m.tag}`、出处槽「出处：」＋`m.source` 都在场；
     e) 时间槽含 `slice(5, 16)`（分钟粒度）；f) `key={m.id}` 恰 1 处，且渲染段内每一处 `m.id` 都待在
     `key=`/`data-testid=`/`focusId`/`ref=` 上下文里 ⇒ **没有任何一行把 id 当文字画出来**。
     任一条不成立 ⇒ RC=2，后续读数全部不报（＝我对渲染层的叙述是编的）。
  P2 **两面同库对账**（MEAS，只读）：①接口面＝`api_router.list_memories(pid)["memories"]`；②面板面＝按 P1 读到的
     规则**逐字复算**（`js_minute()` 照 `:179`），每行可见字段＝`(tag, text, 分钟串, blocked, deletable)`，
     🔴 **不含 `id`**（id 不上屏）；③注入候选池＝`retriever.retrieve(pid, intent.topic or "", k=8)`
     （轮 254 已改口：这是候选池不是面板 ⇒ 只申报、不相减）。判据：逐项目 `面板面行数 == 接口面行数`；
     并数"面板面上**可见字段逐字相同**的两行"共几组、涉及几个项目；种群行数全为 0 时按"空集恒真"判 RC=2。
  P3 **那两个同文项目**（id 现读 `输出/_scratch/r257_transition_pair.json` 的 `pair_projects`，不手抄）：
     逐行列出可见字段＋面板标题句会写的"N 条"，并单独报"两行除顺序外有没有任何可区分的可见字段"。
  P4 **牙（两向，PLANT 植入臂）**：`dm.create_project("default", …)` 建新项目（它同时落 projects/research_intents/
     一条 `project_created`）⇒ 基线行数 N0、不可区分对 D0 必须是 0；`dm.set_state(NEW, State.SCREEN)` 后连走**两轮**
     `transition(SEARCH,"多源检索")`＋`transition(SCREEN,"候选论文待筛选")` ⇒ 断言① 行数＝N0+4（精确）；
     断言② 不可区分对严格大于 D0（尺子会动；同分钟⇒+2、跨分钟⇒+1 都算动，分钟串逐条打印不藏）。
     乙 各撤一条（副本 SQL DELETE，🔴 这是副本不是线上；`delete_memory_note` 只认 `user_note`，`:503-515`）：
     🔴 **撤哪两条**由"可见字段重复组"决定——每组撤组内 id 最大的一条。不写"按 id 倒序数第 2、第 4 条"：
     位置切片会把同一个组整个撤空、把另一个组原样留下，于是行数照样回 N0+2 而重复对没消（＝牙撤错了地方，
     不是产品红了）。断言：组数恰好 2 且每组 2 行 ⇒ 行数回到 N0+2 且不可区分对回到 D0。两向缺一 ⇒ RC=2。
  P5 **申报（不判、不设阈值）**：同文对分两档——"同分钟（屏上除顺序外无可区分）"与"跨分钟（时间戳可区分）"；
     并报同文对的 `tag`/`source`/`blocked` 是否也相同（全同⇒折不折叠对读者没有信息差别）。
  🔴 **判线（预登记）**：P1 全过（前端无折叠）**且** P3/P5 里存在"同分钟且可见字段逐字相同"的两行
     ⇒ 未决 41 的呈现代价从"看起来重复"升级为**"学生在面板上拿到两行除顺序外完全不可区分的记录"**；
     据此**只改措辞、不新开未决、不动前端**。若全部跨分钟 ⇒ 收窄为"时间戳可区分，但文本重复"；
     若 P1 发现前端已有折叠/切片 ⇒ 未决 41 处置②改成"面上已部分存在、缺的是 ×N 标注"（口径更正）。
  P6 读数落 `输出/_scratch/r258_panel_surface.json`。
跑前的两处测量形态修正（前两遍 `PANEL_RC=2` 都留档：`输出/_logs/r258_panel_surface_run1.out`、`..._run2.out`；
实质一条没放宽）：
  ① P1c 原写"items.length 恰好 1 次"⇒实测 2 次（`:140` 标题句与 `:150` 空态守卫都合法）；改成"标题句 1 处
     ＋空态守卫 1 处"（更强，不是更松）。
  ② P1f 原写"`{m.id}` 不出现"⇒误伤 DELETE 请求 URL 里的 `${m.id}`，而 `:13` 那句 HTML 注释里也含被比字样。
     改成「先剥注释＋只管 `return (` 之后的渲染段」，并把新发现的事实写进申报：行 id 以
     `data-testid="mem-source-<id>"` 露在 DOM 里（人眼看不见，但出图腿可按它逐行认领）。
  ③ 第三遍（`输出/_logs/r258_panel_surface_run3.out`）P1–P3、P4甲①②、P0z、P6 全过，只有 **P4乙** 红：
     我把"各撤一条"实现成了"按 id 倒序取第 2、第 4 条"，而这两条恰好是**同一个**重复组
     （两轮转移写出 `SCREEN→SEARCH` ×2 与 `SEARCH→SCREEN` ×2 两个组）⇒ 一个组被撤空、另一个组两条都留着，
     于是行数 5→3 判对、不可区分对却剩 1。红的是**牙的选址**不是产品。修正＝按可见字段重复组选行、每组撤组内
     id 最大的一条，并加一条前置断言"恰好 2 个组、每组 2 行"（否则撤完的比对没有意义）。判据实质（行数回
     N0+2 且重复对回 D0）一字没松。
天花板（不等跑完补）：本地 17 个项目里这两例是不是真流量未定；云端同形占比未测（前置
  `输出/scripts/check_cloud_drift.py` 连得上）；🔴 本探针只到"源码＋接口复算"，**不等于目视**——
  "人眼真看见两行"由本轮第二腿（本地静态夹具＋CDP 出图，两档宽度亲眼看）负责，图没看过就写"未看"。
RC：0 读数成立／2 尺子、只读自证或某颗牙不过。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r258_panel_surface.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import sys
import pathlib
from collections import Counter

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
TRK = REPO / "data" / "yanban.db"
SCR = ROOT / "输出" / "_scratch"
MEAS = SCR / "r258_measure.db"
PLANT = SCR / "r258_plant.db"
PANEL = REPO / "webui" / "src" / "pages" / "MemoryPanel.tsx"
LOGF = ROOT / "输出" / "_logs" / "r258_panel_surface.log"
LOG: list[str] = []
FAILS: list[str] = []
DATA: dict = {}


def note(s: str) -> None:
    LOG.append(s)
    print(s, flush=True)


def check(name: str, ok: bool, detail: str = "") -> None:
    note(("[ok] " if ok else "[RED] ") + name + ("｜" + detail if detail else ""))
    if not ok:
        FAILS.append(name)


def js_minute(s: str) -> str:
    """逐字照 MemoryPanel.tsx:179 的 slice(5, 16).replace('T', ' ')。"""
    return (s or "")[5:16].replace("T", " ")


def strip_js(s: str) -> str:
    """剥块注释、HTML 注释（JSX 注释本体是 HTML 注释）、以及非 URL 的行内 `//`。"""
    s = re.sub(r"/\*.*?\*/", "", s, flags=re.S)
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"(?<![:\w])//[^\n]*", "", s)
    return s


def digest(p: pathlib.Path) -> tuple:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16], p.stat().st_mtime_ns


def row_counts(path: pathlib.Path) -> dict:
    con = sqlite3.connect("file:" + path.as_posix() + "?mode=ro", uri=True)
    out = {t: con.execute("SELECT count(*) FROM " + t).fetchone()[0]
           for t in ("events", "messages", "conversations", "projects", "research_intents")}
    con.close()
    return out


def make_copy(dst: pathlib.Path) -> None:
    src = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
    con = sqlite3.connect(str(dst))
    src.backup(con)
    src.close()
    con.close()


def side_state() -> dict:
    out = {}
    for p in (TRK.with_name(TRK.name + "-wal"), TRK.with_name(TRK.name + "-shm")):
        out[p.name] = digest(p)[0] + "/" + str(p.stat().st_size) if p.exists() else None
    return out


sha0, mt0 = digest(TRK)
cnt0 = row_counts(TRK)
side0 = side_state()
make_copy(MEAS)
make_copy(PLANT)
check("P0a 两份副本建好，原件 sha/mtime 没动",
      MEAS.is_file() and PLANT.is_file() and digest(TRK) == (sha0, mt0),
      "原件 sha " + sha0 + " mtime_ns " + str(mt0))
note("[申报 P0a] 旁文件跑前状态 " + json.dumps(side0, ensure_ascii=False))

# ---------------- P1 渲染层形状先证（纯文本，零产品调用） ----------------
src = PANEL.read_text("utf-8")
S = strip_js(src)
slines = S.split("\n")
PATS = ("items.map(", "items.length", "{m.text}", "{m.tag}", "出处：", "m.source",
        "slice(5, 16)", "key={m.id}", "d.memories || []", "max-h-[46vh]", "mem-source-")
shits = {pat: [n + 1 for n, ln in enumerate(slines) if pat in ln] for pat in PATS}
for k in PATS:
    note("[申报 P1] 剥注释后 " + repr(k) + " 命中行 " + str(shits[k]))
JSX0 = next((n + 1 for n in range(len(slines)) if slines[n].lstrip().startswith("return (")), 0)
RENDER = "\n".join(slines[JSX0 - 1:]) if JSX0 else ""
note("[申报 P1] `return (` 起于剥注释后第 " + str(JSX0) + " 行｜渲染段字符数 " + str(len(RENDER)))
check("P1a 清单就一趟 `items.map(`（剥注释后恰好 1 处且在渲染段内）",
      len(shits["items.map("]) == 1 and shits["items.map("][0] >= JSX0,
      "命中行 " + str(shits["items.map("]))
check("P1b 渲染段内不折叠、不切片、不重排（items.filter|slice|sort 各 0 次）",
      not any(w in RENDER for w in ("items.filter(", "items.slice(", "items.sort(")),
      "渲染段字符数 " + str(len(RENDER)))
title_hit = [n for n in shits["items.length"] if "系统记得的" in slines[n - 1]]
empty_hit = [n for n in shits["items.length"] if "=== 0" in slines[n - 1]]
check("P1c 标题句「系统记得的 {items.length} 条」恰 1 处，空态守卫另 1 处（两处各司其职）",
      len(title_hit) == 1 and len(empty_hit) == 1,
      "标题行 " + str(title_hit) + "｜空态行 " + str(empty_hit) +
      "｜全部命中 " + str(shits["items.length"]))
check("P1d 文本槽 {m.text}／标签槽 {m.tag}／出处槽「出处：」＋m.source 都在场",
      len(shits["{m.text}"]) == 1 and len(shits["{m.tag}"]) == 1 and
      len(shits["出处："]) == 1 and shits["m.source"],
      "text " + str(shits["{m.text}"]) + " tag " + str(shits["{m.tag}"]) +
      " 出处 " + str(shits["出处："]) + " m.source " + str(shits["m.source"]))
check("P1e 时间槽含 slice(5, 16)（分钟粒度⇒同分钟的两行时间戳逐字相同）",
      len(shits["slice(5, 16)"]) == 1, "命中行 " + str(shits["slice(5, 16)"]))
id_lines = [(n + 1, slines[n].strip()[:110]) for n in range(len(slines)) if "m.id" in slines[n]]
for n, txt in id_lines:
    note("[申报 P1f] 剥注释后含 m.id 的行 " + str(n) +
         ("（return 之前＝请求路径，不是渲染面）" if n < JSX0 else "") + "：" + txt)
CTX = ("key=", "data-testid=", "focusId", "ref=", "m.id ===")
bad_id = [(n, t) for n, t in id_lines if n >= JSX0 and not any(c in t for c in CTX)]
check("P1f key={m.id} 恰 1 处，且渲染段内每一处 m.id 都待在属性/条件表达式里（没有一行把 id 当文字画出来）",
      len(shits["key={m.id}"]) == 1 and not bad_id and JSX0 > 0,
      "key 行 " + str(shits["key={m.id}"]) + "｜渲染段内把 id 当文字的行 " + str(bad_id))
note("[申报 P1f] 新事实（给出图腿当硬键）：行 id 以 data-testid=\"mem-source-<id>\" 露在 DOM 里"
     "（人眼看不见，屏面仪器可按它逐行认领）；另一处 m.id 在 DELETE 请求 URL 里")
if FAILS:
    note("判读：P1 不过 ⇒ 渲染层叙述不成立，整份读数作废")
    print("判读：尺子／渲染层形状不过 ⇒ PANEL_RC=2｜" + "、".join(FAILS), flush=True)
    LOGF.write_text("\n".join(LOG) + "\n", "utf-8")
    sys.exit(2)

sys.path.insert(0, str(REPO))                                       # 🔴 早于任何 companion import
import companion.db as db_module                                     # noqa: E402
import companion.conversation.dialogue_manager as dm                  # noqa: E402
from companion.api import router as api_router                        # noqa: E402
from companion.conversation.state_machine import State                # noqa: E402
from companion.memory import retriever                               # noqa: E402


def use_db(path: pathlib.Path) -> None:
    if db_module._CONN is not None:
        try:
            db_module._CONN.close()
        except sqlite3.Error:
            pass
    db_module.DB_PATH = path
    db_module._CONN = None


use_db(MEAS)                                                      # 🔴 早于任何产品函数
con = sqlite3.connect("file:" + MEAS.as_posix() + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
pids = [r["id"] for r in con.execute("SELECT id FROM projects ORDER BY id")]
names = {r["id"]: r["name"] for r in con.execute("SELECT id, name FROM projects")}
con.close()
DATA["projects"] = len(pids)
note("[读数 P2-种群] 项目 " + str(len(pids)) + " 个（id 现读副本 projects 表）")

pair_projects = json.loads((SCR / "r257_transition_pair.json").read_text("utf-8")).get("pair_projects") or []
check("P3 前置：轮 257 那两个同文项目现读自 json 且都在本种群",
      bool(pair_projects) and all(p in pids for p in pair_projects), str(pair_projects))


def surfaces(pid: str) -> dict:
    api = api_router.list_memories(pid)
    rows = api["memories"]
    vis = [(str(r["tag"]), str(r["text"]), js_minute(str(r["created_at"])),
            bool(r["blocked"]), bool(r["deletable"])) for r in rows]
    c = Counter(vis)
    return {"rows": rows, "n_api": len(rows), "n_panel": len(vis), "total_field": api["total"],
            "dup_groups": {k: v for k, v in c.items() if v > 1},
            "dup_pairs": sum(v - 1 for v in c.values() if v > 1)}


per_pid: dict = {}
for p in pids:
    s = surfaces(p)
    it = dm.load_intent(p)
    cand = retriever.retrieve(p, (getattr(it, "topic", "") or "") if it else "", k=8)
    per_pid[p] = {"接口面行数": s["n_api"], "面板面行数": s["n_panel"], "total字段": s["total_field"],
                  "不可区分对": s["dup_pairs"], "注入候选池行数": len(cand)}
    note("[读数 P2] pid=" + p + " 名称=" + str(names.get(p, "")) + "｜接口面 " + str(s["n_api"]) +
         " 行｜面板面 " + str(s["n_panel"]) + " 行｜total=" + str(s["total_field"]) +
         "｜不可区分对=" + str(s["dup_pairs"]) + "｜注入候选池 " + str(len(cand)) + " 行（不同域，不相减）")

mismatch = [p for p in pids if per_pid[p]["接口面行数"] != per_pid[p]["面板面行数"]]
check("P2甲 逐项目「面板面行数 == 接口面行数」（前端确实一折叠都不做）",
      not mismatch, "不符 " + str(len(mismatch)) + " 个：" + str(mismatch[:3]))
n_api_sum = sum(v["接口面行数"] for v in per_pid.values())
n_inj_sum = sum(v["注入候选池行数"] for v in per_pid.values())
n_pid_dup = sum(1 for p in pids if per_pid[p]["不可区分对"] > 0)
tot_dup = sum(per_pid[p]["不可区分对"] for p in pids)
check("P2乙 分母非零（否则" + '"' + "不可区分对=0" + '"' + "只是空集恒真）", n_api_sum > 0,
      "接口面行数总和 " + str(n_api_sum))
note("[读数 P2] 可见字段逐字相同的两行：合计 " + str(tot_dup) + " 对，分布在 " + str(n_pid_dup) + "/" +
     str(len(pids)) + " 个项目｜注入候选池总和 " + str(n_inj_sum))

# ---------------- P3 那两个同文项目的逐行可见字段 ----------------
pair_detail: dict = {}
for p in pair_projects:
    s = surfaces(p)
    ids_of_dups = [r["id"] for r in s["rows"]
                   if (str(r["tag"]), str(r["text"]), js_minute(str(r["created_at"])),
                       bool(r["blocked"]), bool(r["deletable"])) in s["dup_groups"]]
    pair_detail[p] = {"project_name": names.get(p, ""), "接口面行数": s["n_api"],
                      "面板标题句": "系统记得的 " + str(s["n_panel"]) + " 条",
                      "不可区分组": [list(k) for k in s["dup_groups"]],
                      "共享同一可见字段的行id": ids_of_dups}
    note("[读数 P3] pid=" + p + " 名称=" + str(names.get(p, "")) + "｜接口面 " + str(s["n_api"]) +
         " 行｜面板标题句「系统记得的 " + str(s["n_panel"]) + " 条」｜不可区分组 " + str(len(s["dup_groups"])))
    for k, v in s["dup_groups"].items():
        note("    出现 " + str(v) + " 次的可见行：tag=" + repr(k[0]) + " text=" + repr(k[1][:70]) +
             " 分钟串=" + repr(k[2]) + " blocked=" + str(k[3]) + " deletable=" + str(k[4]) +
             "｜行 id " + str(pair_detail[p]["共享同一可见字段的行id"]) + "（id 不上屏）")
check("P3乙 至少一个同文项目的两行**含分钟串在内**逐字相同（屏上除顺序外无可区分）",
      any(v["不可区分组"] for v in pair_detail.values()),
      "组数：" + str({p: len(v["不可区分组"]) for p, v in pair_detail.items()}))
DATA["pair_detail"] = pair_detail

# ---------------- P5 同分钟／跨分钟分档申报（不判） ----------------
minute_split: dict = {}
for p in pids:
    s = surfaces(p)
    grp: dict = {}
    for r in s["rows"]:
        grp.setdefault((str(r["tag"]), str(r["text"]), bool(r["blocked"])), []).append(
            js_minute(str(r["created_at"])))
    same_min = sum(1 for k, v in grp.items() if len(v) > 1 and len(set(v)) == 1)
    diff_min = sum(1 for k, v in grp.items() if len(v) > 1 and len(set(v)) > 1)
    if same_min or diff_min:
        minute_split[p] = {"同分钟组（屏上不可区分）": same_min, "跨分钟组（时间戳可区分）": diff_min}
note("[申报 P5] 按 (tag,text,blocked) 归组后的两档分布 " + json.dumps(minute_split, ensure_ascii=False))
DATA["minute_split"] = minute_split

# ---------------- P4 牙（两向，PLANT 植入臂，零检索） ----------------
use_db(PLANT)
NEW = dm.create_project("default", "轮 258 植入臂项目")
check("P4 前置：新项目用产品入口建成（load_intent 不为 None ⇒ 该面不 404）",
      dm.load_intent(NEW) is not None, "pid " + NEW)


def vis_of(pid: str) -> tuple:
    s = surfaces(pid)
    mins = [js_minute(str(r["created_at"])) for r in s["rows"]
            if (str(r["tag"]), str(r["text"]), js_minute(str(r["created_at"])),
                bool(r["blocked"]), bool(r["deletable"])) in s["dup_groups"]]
    return s["n_api"], s["dup_pairs"], mins


def dup_id_groups(pid: str) -> list:
    """可见字段逐字相同的行按组返回其库内 id（组内相同 ⇒ 撤哪一条对面板一样，但必须每组各撤一条）。"""
    s = surfaces(pid)
    grp: dict = {}
    for r in s["rows"]:
        k = (str(r["tag"]), str(r["text"]), js_minute(str(r["created_at"])),
             bool(r["blocked"]), bool(r["deletable"]))
        if k in s["dup_groups"]:
            grp.setdefault(k, []).append(int(r["id"]))
    return list(grp.values())


base_n, base_dup, _ = vis_of(NEW)
check("P4基线 新项目不可区分对必须是 0（否则牙的起点就是脏的）",
      base_dup == 0, "基线 行数 " + str(base_n) + "｜不可区分对 " + str(base_dup))
dm.set_state(NEW, State.SCREEN)
for _ in range(2):
    dm.transition(NEW, State.SEARCH, "多源检索")
    dm.transition(NEW, State.SCREEN, "候选论文待筛选")
n2, d2, mins2 = vis_of(NEW)
check("P4甲① 两轮真转移 ⇒ 接口面行数精确 +4", n2 == base_n + 4,
      "行数 " + str(base_n) + "→" + str(n2))
note("[申报 P4甲] 参与重复的行的分钟串 " + json.dumps(mins2, ensure_ascii=False))
check("P4甲② 尺子会动：不可区分对严格大于基线（同分钟⇒+2、跨分钟⇒+1 都算动）",
      d2 > base_dup, "不可区分对 " + str(base_dup) + "→" + str(d2))
pc = sqlite3.connect("file:" + PLANT.as_posix() + "?mode=rw", uri=True)
groups = dup_id_groups(NEW)
to_del = [max(g) for g in groups]
note("[申报 P4乙] 可见字段重复组（组内 id 升序）" + json.dumps([sorted(g) for g in groups]) +
     "｜每组撤组内最大 id ⇒ 撤 " + str(to_del))
check("P4乙 前置：牙真的造出了 2 个重复组、每组恰好 2 行（否则'各撤一条'没有可比对象）",
      len(groups) == 2 and all(len(g) == 2 for g in groups),
      "组数 " + str(len(groups)) + "｜每组行数 " + str([len(g) for g in groups]))
pc.execute("DELETE FROM events WHERE id IN (" + ",".join("?" * len(to_del)) + ")", to_del)
pc.commit()
pc.close()
n3, d3, _ = vis_of(NEW)
check("P4乙 各撤一条（副本 SQL DELETE，按重复组选行）⇒ 行数回 base+2 且不可区分对回基线 0",
      n3 == base_n + 2 and d3 == base_dup,
      "行数 " + str(n3) + "（base " + str(base_n) + "）｜不可区分对 " + str(d3) +
      "（base " + str(base_dup) + "）｜撤掉的行 id " + str(to_del) + "（🔴 副本不是线上）")
DATA["plant"] = {"pid": NEW, "base": [base_n, base_dup], "after4": [n2, d2],
                 "after_delete": [n3, d3], "minutes_after4": mins2, "deleted_ids": to_del}

sha1, mt1 = digest(TRK)
cnt1 = row_counts(TRK)
side1 = side_state()
check("P0z 跑完之后被跟踪库仍逐字未动（sha 与 mtime_ns 都相等）", (sha1, mt1) == (sha0, mt0),
      "跑后 sha " + sha1)
check("P0z+ 加严一层：被跟踪库五张表行数跑前后逐一相等", cnt0 == cnt1,
      "跑前 " + json.dumps(cnt0, ensure_ascii=False) + "｜跑后 " + json.dumps(cnt1, ensure_ascii=False))
note("[申报 P0z] WAL/SHM 旁文件跑前后 " + json.dumps(side1, ensure_ascii=False) +
     "（旁文件字节不由本项目控制 ⇒ 只申报不判，主库不变由上面两条判）")

DATA["per_pid"] = per_pid
DATA["totals"] = {"dup_pairs": tot_dup, "dup_projects": n_pid_dup, "api_rows": n_api_sum,
                  "inject_rows": n_inj_sum, "counts_before": cnt0, "counts_after": cnt1}
DATA["fails"] = FAILS
out = SCR / "r258_panel_surface.json"
out.write_text(json.dumps(DATA, ensure_ascii=False, indent=2), "utf-8")
check("P6 读数已落盘", out.is_file(), str(out))

if FAILS:
    print("判读：尺子／渲染层形状／牙不过 " + str(len(FAILS)) + " 条 ⇒ PANEL_RC=2｜" + "、".join(FAILS),
          flush=True)
    LOG.append("判读：尺子／牙不过 ⇒ PANEL_RC=2｜" + "、".join(FAILS))
    rc = 2
else:
    print("判读：P1–P6 全过 ⇒ PANEL_RC=0（项目 " + str(len(pids)) + " 个｜不可区分对 " + str(tot_dup) +
          " 分布在 " + str(n_pid_dup) + " 个项目｜植入臂两轮真转移⇒行数 +4、不可区分对 " + str(base_dup) +
          "→" + str(d2) + "、各撤一条⇒回 " + str(d3) + "｜前端无折叠无切片⇒呈现代价按判线落点写）", flush=True)
    LOG.append("判读：P1–P6 全过 ⇒ PANEL_RC=0")
    rc = 0
LOGF.write_text("\n".join(LOG) + "\n", "utf-8")
sys.exit(rc)
