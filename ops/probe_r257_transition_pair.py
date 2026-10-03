# -*- coding: utf-8 -*-
"""轮 257 可追溯：那两行逐字相同的 `SEARCH → SCREEN` 是不是**同一次动作**造出来的。

出处＝轮 256 之后 v16 接棒件 §2 的预登记派工（逐字照走）。零模型调用；只在 1 处花真配额（H5 一次检索，
前置供给门本轮单独跑过并现读其判定行：`输出/_logs/r257_supply.log`，活源 3 个）。零写被跟踪库。

先读过的产品事实（现读，不是凭记忆）：
  `state_change` 唯一写事件处＝`companion/conversation/dialogue_manager.py:81-95` 的 `transition()`，
  开头 `if cur is target or not can_transition(cur, target): return cur` ⇒ 同态/非法**不留事件**；
  所以"两行同文"必然是**两次被接受的转移**。写 `SEARCH → SCREEN` 的只有一处：`run_search` 体内
  `:302 transition(SCREEN if papers else DELIVER, "候选论文待筛选")`；写 `X → SEARCH` 的只有
  `:265 transition(SEARCH, "多源检索")`——两句同在 `run_search`（`:237` 起）体内，中间是检索本体。
  转移表 `companion/conversation/state_machine.py:22-31`：`SCREEN` 的后继含 `SEARCH`（注释自陈是为
  "换词再查"补的回退），而 `SCREEN → FORMULATE` 不在表里 ⇒ 第二次调用只写两条、不写 FORMULATE 那条。

预登记判据（跑前写死，跑完不改口；要改只能改**测量**并把理由写在这里）
  H0 只读自证：两份 `sqlite3.backup` 副本（MEAS 测量臂／PLANT 植入臂），**任何产品函数之前**先钉
     `db_module.DB_PATH`/`_CONN`（`db.py:106-112` 的 `get_conn` 会 `PRAGMA journal_mode=WAL`）；
     被跟踪库 sha256[:16]＋mtime_ns 跑前跑后逐字相等，否则 RC=2。
     H0b 配额前置：现读 `输出/_logs/r257_supply.log` 的判定行（含"允许起跑"或 RC=0）且 mtime 年龄 ≤40 分钟；
     不过 ⇒ H5 这颗牙**不做**并如实写"未做＋原因"（这是前置不满足，不是产品问题，也不许拿读码冒充实测）。
  H1 交错重建（MEAS，纯只读 SQL）：取所有"同一条 `SEARCH → SCREEN（候选论文待筛选）` 出现 ≥2 次"的项目，
     把该项目的 `events` 与 `messages`（列名用 PRAGMA 现读，不猜 join 键）排开；报**两行之间有没有 role='user'
     消息**，并把"与第二条同秒的 events 条数"单列成**顺序不可判**档——不许拿 id 序冒充时间序。
  H2 表的事实（零写、纯函数）：`can_transition(SCREEN, SEARCH)` 必须 True、`can_transition(SCREEN, FORMULATE)`
     必须 False（它解释为什么序列里没有 `SCREEN → FORMULATE` 行）、正向对照 `can_transition(FORMULATE, SEARCH)`
     必须 True。三条各管一头，缺一不算牙。
  H3 reason 归因（纯文本、零产品）：`多源检索` 与 `候选论文待筛选` 各**恰好 1 次作为 `transition(...)` 的实参**
     出现（扫 `transition(` 调用点及其续行），且这两处按 `^def ` 边界推出的所属函数名相同。
     🔴 首跑判据形态是我写错的（那次 `TRANS_RC=2`）：我原来要求"串在全树只出现 1 次"，实测 `多源检索` 全树 4 处
     ——另外 3 处是模块 docstring、流程图标签、规划路由里的**散文**，散文不写事件。改的是**测量形态**、不是放宽
     实质：收窄成"作为 `transition` 实参 1 次"，同时把全树原始出现次数如实申报（`h3_raw_counts`），并新增 H3b 把
     "写事件的地方只有一处"这条**前提**单独钉住——散文能不能写事件不再靠嘴说。
  H3b 写点唯一（前提，纯文本）：`"state_change"` 作为 `db.write_event(...)` 的 kind 实参在 `companion/` 全树
     必须**恰好 1 处**；读数处（标签、映射表）出现多少次都只申报不判。不过 ⇒ RC=2（我把"谁写了这两行"归到
     `transition` 就是编的）。
  H4 负向对照（PLANT，零检索）：`dm.set_state(pid, SCREEN)` 后调 `dm.run_search(turn, no_search=True)` ⇒
     `state_change` 条数必须**一条都不多**（`:253-258` 早退分支不写）。不成立 ⇒ 写点不在我以为的地方，RC=2。
  H5 正对照（PLANT，1 次真检索）：状态钉成 SCREEN、记下事件基线 ⇒ `dm.run_search(turn)` 一次 ⇒
     新增 `state_change` 必须**恰 2 条**：第 1 条逐字 `SCREEN → SEARCH（多源检索）`；第 2 条只能是
     `SEARCH → SCREEN（候选论文待筛选）`（papers 非空）或 `SEARCH → DELIVER（这轮没有可交付的论文）`
     （papers 空那一支）——两支都算"一次调用写了倒退＋前进"，但**只有前者**才复现"与旧行同文"，
     所以 `h5_same_text_reproduced` 单独一旗，并把 papers 数一起报出来。构造 `turn` 所需键**先现读源码里
     `turn[...]` 的取法**（H3 末尾打印）；缺键 KeyError ⇒ loud 判 RC=2，不猜。
  H6 全库普查（申报，不判、不设阈值）：17 项目里 `state_change` 的**乒乓对**（相邻两条恰好 `X → Y`＋`Y → X`）
     共几对、涉及几项目；同文重复组几组。这一格给拍板的人看规模。
  H7 读数落 `输出/_scratch/r257_transition_pair.json`。
  🔴 判线（预登记，不自行改）：**H1（两行之间没有新 user 消息）∧ H3（两处 reason 同属一个函数体）**
     成立，或 **H5 一次调用写出那两行**成立 ⇒ **登记未决 42 交拍板**（两条处置：①`:264-265` 只在当前态
     早于目标时才请求推进，即"不倒退"；②认它忠实反映"又搜了一次"，倒退那行也留着）；
     🔴 **不许自己改 `transition`/`run_search`、不许加幂等键**。都不成立 ⇒ 只报"两次真动作"，
     并把未决 41 处置①的措辞按实测加强（不新开条目）。
RC：0 读数成立／2 尺子、只读自证、归因或某颗牙不过。🔴 本轮**没有产品红判据**（"同一句计两次"算不算缺陷是口径）。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r257_transition_pair.py
"""
from __future__ import annotations

import hashlib
import inspect
import json
import pathlib
import re
import sqlite3
import sys
import tempfile
import time

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))
TRK = REPO / "data" / "yanban.db"
OUT_DIR = REPO.parent.parent / "输出"
SUPPLY = OUT_DIR / "_logs" / "r257_supply.log"
MAIN = OUT_DIR / "_scratch" / "r256_list_surface.json"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r257tp-"))
MEAS = TMP / "measure.db"
PLANT = TMP / "plant.db"
PAIR_TEXT = "SEARCH → SCREEN（候选论文待筛选）"
BACK_TEXT = "SCREEN → SEARCH（多源检索）"
DELIVER_TEXT = "SEARCH → DELIVER（这轮没有可交付的论文）"
REASON_BACK = "多源检索"
REASON_FWD = "候选论文待筛选"
fails: list[str] = []
h4_ok: bool | None = None


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("[ok] " if ok else "[RED] ") + name + (("｜" + detail) if detail else ""))
    if not ok:
        fails.append(name)


def note(s: str) -> None:
    print(s)


def strip_reason(summary: str) -> str:
    return summary.split("（")[0]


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
check("H0a 两份副本建好，原件 sha/mtime 没动",
      MEAS.is_file() and PLANT.is_file() and digest(TRK) == (sha0, mt0),
      "原件 sha " + sha0 + " mtime_ns " + str(mt0))

import companion.db as db_module                                       # noqa: E402
import companion.conversation.dialogue_manager as dm                   # noqa: E402
from companion.conversation.state_machine import State, can_transition  # noqa: E402

prev = json.loads(MAIN.read_text(encoding="utf-8"))
note("[申报 H0] 上一轮读数里的键（对账用，不抄数值）：" + "、".join(sorted(prev)[:8]))


def use_db(path: pathlib.Path) -> None:
    if db_module._CONN is not None:
        try:
            db_module._CONN.close()
        except sqlite3.Error:
            pass
    db_module.DB_PATH = path
    db_module._CONN = None


def state_events(con, pid: str) -> list[tuple]:
    return list(con.execute("SELECT id, summary, created_at FROM events WHERE project_id=? "
                            "AND kind='state_change' ORDER BY id", (pid,)))


# ---------- H1 交错重建（MEAS，只读） ----------
use_db(MEAS)                                                          # 🔴 早于任何产品函数
con = sqlite3.connect("file:" + MEAS.as_posix() + "?mode=ro", uri=True)
mcols = [r[1] for r in con.execute("PRAGMA table_info(messages)")]
msg_sql = ("SELECT id, role, created_at FROM messages WHERE project_id=? ORDER BY id"
           if "project_id" in mcols else
           "SELECT m.id, m.role, m.created_at FROM messages m JOIN conversations c "
           "ON m.conversation_id=c.id WHERE c.project_id=? ORDER BY m.id")
note("[申报 H1] messages 列=" + ",".join(mcols) + "｜取数 SQL 走 " +
     ("messages.project_id" if "project_id" in mcols else "conversations 联接"))
pids_dup = [r[0] for r in con.execute(
    "SELECT project_id FROM events WHERE kind='state_change' AND summary=? "
    "GROUP BY project_id HAVING count(*) >= 2 ORDER BY project_id", (PAIR_TEXT,))]
pair_rows = []
for pid in pids_dup:
    ev = state_events(con, pid)
    idx = [n for n, e in enumerate(ev) if e[1] == PAIR_TEXT]
    if len(idx) < 2:
        continue
    first, second = ev[idx[0]], ev[idx[1]]
    msgs = list(con.execute(msg_sql, (pid,)))
    between = [m for m in msgs if first[2] <= m[2] <= second[2]]
    pair_rows.append({
        "project": pid, "first_id": first[0], "second_id": second[0],
        "first_at": first[2], "second_at": second[2],
        "events_between": len([e for e in ev if first[0] < e[0] < second[0]]),
        "msgs_between": len(between),
        "user_msgs_between": sum(1 for m in between if m[1] == "user"),
        "second_same_second_events": sum(1 for e in ev if e[2] == second[2]),
    })
note("[读数 H1] 有 ≥2 条同文 `SEARCH → SCREEN` 的项目 " + str(len(pids_dup)) + " 个")
for r in pair_rows:
    note("    pid=" + r["project"] + " 两行 id=" + str(r["first_id"]) + "/" + str(r["second_id"]) +
         " 时刻 " + str(r["first_at"]) + "→" + str(r["second_at"]) +
         "｜两行之间 events " + str(r["events_between"]) + " 条、messages " + str(r["msgs_between"]) +
         " 条（其中 user " + str(r["user_msgs_between"]) + " 条）｜与第二条同秒的 state_change " +
         str(r["second_same_second_events"]) + " 条")
no_user_between = bool(pair_rows) and all(r["user_msgs_between"] == 0 for r in pair_rows)
amb = sum(1 for r in pair_rows if r["second_same_second_events"] > 1)
note("[读数 H1] 两行之间**没有新 user 消息**的项目 " +
     str(sum(1 for r in pair_rows if r["user_msgs_between"] == 0)) + "/" + str(len(pair_rows)) +
     "｜同秒需靠 id 定序（＝顺序不可判档）的项目 " + str(amb) + " 个")

# ---------- H2 转移表的事实 ----------
t_ss = can_transition(State.SCREEN, State.SEARCH)
t_sf = can_transition(State.SCREEN, State.FORMULATE)
t_fs = can_transition(State.FORMULATE, State.SEARCH)
check("H2 表的事实：SCREEN→SEARCH 合法、SCREEN→FORMULATE 不合法、FORMULATE→SEARCH 合法（反向对照）",
      t_ss and not t_sf and t_fs,
      "S→S=" + str(t_ss) + " S→F=" + str(t_sf) + " F→S=" + str(t_fs))

# ---------- H3 reason 归因（纯文本、零产品） ----------
CALL_RE = re.compile(r"\btransition\(")
WE_RE = re.compile(r"\bwrite_event\(")


def call_spans(text: str):
    """按括号配对抠出每一条 `transition(...)` 的完整调用文本（含跨行实参）。

    🔴 这是第二次改测量形态（两次都是我的尺子，不是产品）：第一版数"串在全树出现几次"（把散文算进来），
    第二版用"本行＋两条续行"当窗口（把**上一条调用**的续行也算进来 ⇒ `:264` 那条 FORMULATE 调用被误记成
    带了"多源检索"）。正解是配对到闭合括号、按整条调用判断。
    """
    for m in re.finditer(r"\btransition\(", text):
        i = text.index("(", m.start())
        depth, j = 0, i
        while j < len(text):
            if text[j] == "(":
                depth += 1
            elif text[j] == ")":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        yield text[:m.start()].count("\n") + 1, text[m.start():j + 1]


def rel(p: pathlib.Path) -> str:
    return p.relative_to(REPO).as_posix()


def owner_of(relpath: str, lineno: int) -> str:
    lines = (REPO / relpath).read_text("utf-8", errors="replace").split("\n")
    for n in range(min(lineno, len(lines)), 0, -1):
        m = re.match(r"def (\w+)", lines[n - 1])
        if m:
            return m.group(1)
    return "?"


hits: dict[str, list[tuple[str, int]]] = {REASON_BACK: [], REASON_FWD: []}   # 作为 transition 实参
raw: dict[str, int] = {REASON_BACK: 0, REASON_FWD: 0}                        # 全树原始次数（申报）
state_raw = 0
writers: list[tuple[str, int]] = []                                          # H3b：state_change 的写点
for f in sorted((REPO / "companion").rglob("*.py")):
    text = f.read_text("utf-8", errors="replace")
    lines = text.split("\n")
    for n, line in enumerate(lines, 1):
        for key in hits:
            raw[key] += line.count(key)
        state_raw += line.count("state_change")
        if WE_RE.search(line) and '"state_change"' in "\n".join(lines[n - 1:n + 2]):
            writers.append((rel(f), n))
    for n, call in call_spans(text):
        for key in hits:
            if key in call:
                hits[key].append((rel(f), n))
owners = {k: [(p, owner_of(p, n)) for p, n in v] for k, v in hits.items()}
funcs = {o[1] for v in owners.values() for o in v}
check("H3 reason 归因：两个 reason 串各恰好 1 次作为 transition 实参，且同属一个函数体",
      all(len(v) == 1 for v in hits.values()) and len(funcs) == 1,
      "调用点 " + json.dumps(hits, ensure_ascii=True) + "｜函数 " + json.dumps(owners, ensure_ascii=True) +
      "｜全树原始次数 " + json.dumps(raw, ensure_ascii=True))
check("H3b 写点唯一：`\"state_change\"` 作为 write_event 的 kind 实参全树恰好 1 处",
      len(writers) == 1,
      "写点 " + json.dumps(writers, ensure_ascii=True) + "｜`state_change` 字面全树出现 " + str(state_raw) +
      " 次（其余是读侧标签，只申报不判）")
rs = inspect.getsource(dm.run_search)
ln_back = next(n for n, l in enumerate(rs.split("\n"), 1) if REASON_BACK in l)
ln_fwd = next(n for n, l in enumerate(rs.split("\n"), 1) if REASON_FWD in l)
reads = sorted(set(re.findall(r'turn\["(\w+)"\]', rs)))
note("[申报 H3] 两句在 `run_search` 体内的行偏移：倒退=" + str(ln_back) + " 前进=" + str(ln_fwd) +
     "（差 " + str(ln_fwd - ln_back) + " 行，中间是检索本体，没有用户交互点）｜读到的 turn 键：" +
     "、".join(reads))

# ---------- 植入臂（H4/H5） ----------
use_db(PLANT)
con_p = sqlite3.connect("file:" + PLANT.as_posix() + "?mode=ro", uri=True)
pids = [r[0] for r in con_p.execute("SELECT id FROM projects ORDER BY id")]
con_p.close()
tpid = next((p for p in pids_dup if p in pids), pids[0])


def sc_ids() -> list[int]:
    c = sqlite3.connect(str(PLANT))
    ids = [r[0] for r in c.execute("SELECT id FROM events WHERE project_id=? AND kind='state_change'",
                                   (tpid,))]
    c.close()
    return ids


dm.set_state(tpid, State.SCREEN)
base_ids = sc_ids()
turn = {"project_id": tpid, "intent": dm.load_intent(tpid), "still_clarifying": False}
try:
    dm.run_search(turn, no_search=True)
    after_ns = sc_ids()
    h4_ok = set(after_ns) == set(base_ids)
    check("H4 反向对照：不检索那次调用一条 state_change 都不许多出来", h4_ok,
          "基线 " + str(len(base_ids)) + " 条 ⇒ 之后 " + str(len(after_ns)) + " 条")
except KeyError as exc:
    h4_ok = False
    check("H4 反向对照（turn 缺键＝我的构造不成立）", False, "KeyError " + str(exc))

# ---------- H5 一次真检索 ----------
supply_txt = SUPPLY.read_text("utf-8", errors="replace") if SUPPLY.is_file() else ""
supply_ok = ("允许起跑" in supply_txt) or ("RC=0" in supply_txt)
supply_age = (time.time() - SUPPLY.stat().st_mtime) / 60 if SUPPLY.is_file() else 9e9
check("H0b 配额前置：本轮供给门判定行在场且新鲜（≤40 分钟）", supply_ok and supply_age <= 40,
      "日志年龄 " + str(round(supply_age, 1)) + " 分钟")
h5_done = False
h5_new: list[str] = []
h5_dup = False
SKIP_SEARCH = "--skip-search" in sys.argv             # 自检模式：不花配额、读数另落一份文件
if SKIP_SEARCH:
    note("[申报 H5] --skip-search：这颗牙本轮不做（先验 H3 的尺子，别把配额花在可能没修对的判据上）")
elif supply_ok and supply_age <= 40:
    dm.set_state(tpid, State.SCREEN)
    base2 = set(sc_ids())
    turn = {"project_id": tpid, "intent": dm.load_intent(tpid), "still_clarifying": False}
    try:
        out_turn = dm.run_search(turn)
        c = sqlite3.connect(str(PLANT))
        after2 = state_events(c, tpid)
        c.close()
        h5_new = [s for i, s, _a in after2 if i not in base2]
        h5_dup = (len(h5_new) == 2 and h5_new[0] == BACK_TEXT and h5_new[1] == PAIR_TEXT)
        check("H5 正对照：一次 run_search ⇒ 新增恰 2 条（倒退＋前进），第 1 条逐字＝倒退文本",
              len(h5_new) == 2 and h5_new[0] == BACK_TEXT and h5_new[1] in (PAIR_TEXT, DELIVER_TEXT),
              "新增 " + json.dumps(h5_new, ensure_ascii=True) + "｜papers=" +
              str(len(out_turn.get("papers") or [])))
        h5_done = True
    except KeyError as exc:
        check("H5 正对照（turn 缺键＝构造不成立）", False, "KeyError " + str(exc))
else:
    note("[申报 H5] 供给门不过或日志过期 ⇒ 这颗牙**未做**；结论只到读码＋既有事件序列一致，不写成实测复现")

# ---------- H6 全库乒乓对普查（申报） ----------
con = sqlite3.connect("file:" + MEAS.as_posix() + "?mode=ro", uri=True)
all_pids = [r[0] for r in con.execute("SELECT id FROM projects ORDER BY id")]
pingpong, pp_projects, same_text_groups = 0, set(), 0
for pid in all_pids:
    ev = state_events(con, pid)
    ends = [strip_reason(s).split(" → ") for _i, s, _a in ev]
    for a in range(len(ends) - 1):
        x1, y1 = ends[a]
        x2, y2 = ends[a + 1]
        if y1 == x2 and x1 == y2:
            pingpong += 1
            pp_projects.add(pid)
    seen: dict[str, int] = {}
    for _i, s, _a in ev:
        seen[s] = seen.get(s, 0) + 1
    same_text_groups += sum(1 for v in seen.values() if v >= 2)
con.close()
note("[读数 H6 申报] 全库 state_change 相邻两条恰成 `X → Y`＋`Y → X` 的乒乓对 " + str(pingpong) +
     " 对，涉及 " + str(len(pp_projects)) + " 个项目｜同文重复组 " + str(same_text_groups) +
     " 组（不设阈值，给拍板的人看规模）")

check("H0z 跑完之后被跟踪库仍逐字未动（sha 与 mtime_ns 都相等）", digest(TRK) == (sha0, mt0),
      "跑后 sha " + digest(TRK)[0])

h3_ok = all(len(v) == 1 for v in hits.values()) and len(funcs) == 1 and len(writers) == 1
register_new_open_item = (bool(pids_dup) and no_user_between and h3_ok) or h5_dup
data = {
    "pair_projects": pids_dup, "h1": pair_rows, "h1_no_user_between": no_user_between,
    "h1_same_second_ambiguous": amb,
    "h2": {"screen_to_search": t_ss, "screen_to_formulate": t_sf, "formulate_to_search": t_fs},
    "h3_call_sites": hits, "h3_raw_counts": raw, "h3_owners": owners,
    "h3_writer_sites": writers, "h3_state_change_literal_total": state_raw,
    "h3_offset_in_run_search": [ln_back, ln_fwd],
    "h3_turn_keys_read": reads,
    "h4_zero_events_on_no_search": h4_ok,
    "h5_done": h5_done, "h5_new_rows": h5_new, "h5_same_text_reproduced": h5_dup,
    "h6_pingpong": pingpong, "h6_pingpong_projects": len(pp_projects),
    "h6_same_text_groups": same_text_groups,
    "target_project": tpid,
    "supply_log_age_min": round(supply_age, 1) if SUPPLY.is_file() else None,
    "register_new_open_item": bool(register_new_open_item),
}
out_path = OUT_DIR / "_scratch" / ("r257_transition_pair_selftest.json" if SKIP_SEARCH
                                   else "r257_transition_pair.json")
out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
check("H7 读数已落 " + str(out_path), out_path.is_file() and out_path.stat().st_size > 0)

if fails:
    print("判读：尺子／只读自证／牙不过 " + str(len(fails)) + " 条 ⇒ TRANS_RC=2｜" + "、".join(fails))
    sys.exit(2)
print("判读：H0–H7 全过 ⇒ TRANS_RC=0（同文行项目 " + str(len(pids_dup)) + " 个｜两行之间无 user 消息=" +
      str(no_user_between) + "｜一次调用写出同文两行=" + str(h5_dup) + "｜乒乓对 " + str(pingpong) + " 对/" +
      str(len(pp_projects)) + " 项目｜登记未决 42=" + str(bool(register_new_open_item)) + "）")
sys.exit(0)
