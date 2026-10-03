# -*- coding: utf-8 -*-
"""轮 256 可追溯＋呈现：第三条面 `GET /memory/{pid}/all` 在同一句话上算几条。

出处＝轮 255 之后 v15 接棒件 §2 的预登记派工（逐字照走）。零模型调用、零真检索、零写被跟踪库。

先读过的产品事实（不是猜的，落在这里以免下一场重读）：
  `companion/api/router.py:484-500` `list_memories`：只查 `events`（`ORDER BY id DESC LIMIT ?`，默认 40、
  上限 200，`:492-493`），`text = summary[:200]`（`:495`），`blocked = any(b in summary ...)`（`:496`，
  **不剥空白**），返回 `total = len(out)`（`:500`，所以它不是全量条数）；**整段没有任何去重**。
  对照：检索侧对显式笔记去重＋封顶两条（`retriever.py:16` `MAX_NOTES=2`、`:70-82`、`:84-95`，键是剥空白前 40 字），
  注入侧那两处截 160。⇒ 同一句"是不是同一条／这一条多长"在本产品里已有 40／160／200 三种键长，这条面是第四种。
  写入侧另有两道：`add_memory_note` 截 `[:200]`（`:473`）、`block_memory` 与 `unblock_memory` 截 `[:160]`
  （`:444`/`:460`）⇒ "200 字"这一道在写读两侧各下一次，读数要能分辨（F6 的申报格）。
  这条面对外的名字是工具 `list_project_memories`（`companion/api/tools.py:42`）；我在 `code/yanban` 下按
  `--include=*.html --include=*.js` 没搜到前端消费者 ⇒ **本轮只说"接口与工具面返回什么"，不说"面板上看见什么"**。

预登记判据（跑之前写死，跑完不改口；要改只能改**测量**并把改动与理由写在这里）
  F0 只读自证：两份 `sqlite3.backup` 副本（MEAS 测量臂／PLANT 植入臂）；**任何产品函数之前**先把
     `db_module.DB_PATH`/`_CONN` 钉到副本（`db.py:106-112` 的 `get_conn` 会 `PRAGMA journal_mode=WAL`）。
     被跟踪库 sha256[:16]＋mtime_ns 跑前跑后逐字相等，否则 RC=2。植入只允许打在 PLANT。
  F1 可达性先于读数：逐项目调产品函数 `router.list_memories(pid)`。🔴 **404 与零行分开报**（它先过
     `load_intent`，`:487-489`）。牙 F1a：每一个 404 都必须落在 `dm.load_intent(pid) is None` 上，
     且每一个"没 404"的项目都必须 `load_intent` 非 None——**对不上说明我把 404 的成因读错了**（RC=2）。
     另打一次轮 255 那个不在 `projects` 表里的伪 id，只申报状态、不进分母。
  F2 读法对账（我对这条面的模型必须成立，否则后面全是空谈）：
     F2a 每个项目 `total == len(memories)`（`:500` 就是 `len(out)`）；
     F2b 每个项目 `len(memories) == min(该项目 events 真数, 40)`（只查 events、无过滤、无去重）。
     任一不等 ⇒ RC=2：这条面还有我读漏的一道机制，正确动作是回去读代码而不是放宽判据。
  F3 同文重复度（真种群，主读数）：逐项目对返回行做 **Counter 按重数**配平，两把尺分开报——
     ①本面自己的键（整条 `ws(text)`，≤200 字）；②借检索侧那颗键（`ws(text)[:40]`）。
     各报「有 ≥2 条同文的项目数」与「最重那组出现几次」。🔴 两把尺的数**不许合并成一句**（键不同形）。
  F4 截断痕迹（真种群）：只读 SQL 现读该面列出的那批行的 `summary` 原文长度 vs 返回的 `len(text)`，
     报「原文 >200 而返回恰 200（＝被这一道切掉）」的行数、返回行里长度恰好 200 的行数、以及本批原文最长。
     另申报注入侧那两处是 160（口径差，**不相减**）。
  F5 牙甲 同文双记（打在 PLANT，走产品函数）：某项目里那句植入文本基线 n 次 ⇒ `router.add_memory_note`
     连打两次 ⇒ 计数必须 n+2（n+1 就等于这条面有去重，我这格作废 RC=2 并回去读代码）；
     随后按 `add_memory_note` 自己返回的 id 逐条 `router.delete_memory_note` ⇒ 计数回 n 且 events 数回基线
     （反向对照：证明植入没留幽灵，而不是"删什么都行"）。
  F6 牙乙 截断（PLANT）：用产品自己的 `db.write_event` 落一条 >200 字 summary ⇒ 该面那行长度必须恰好 200；
     同法落一条 199 字 ⇒ 必须恰好 199（"200 是产品那道的，不是我的键"）。夹具长度**算出来再断言**。
     🔴 申报：`add_memory_note` 路径自己先截 200（`:473`），所以这一道必须用 `write_event` 才测得动。
  F7 牙丙 截窗（PLANT）：给某项目补不同文笔记到 events 真数 >40 ⇒ 返回行数必须恰好 40 且 **<** 真数；
     再逐条删回 ≤40 ⇒ 返回行数必须**等于**真数。两向都成立才算一颗牙（只测"截了"＝半颗）。
  F8 牙丁 blocklist 口径（PLANT，三态布尔）：拿一条含内部空格的笔记，`router.block_memory` 挡它 ⇒
     那行 `blocked` 必须 True；撤销后必须 False；换"把空格去掉"的那串去挡 ⇒ 必须 False。
     这只证"本面比的是不剥空白的逐字子串"（与轮 254 N3② 在注入侧量到的机制**分开记**，不判谁对）。
  F9 读数落 `输出/_scratch/r256_list_surface.json`。
  🔴 判线（预登记，不自行改）：真种群里 F3① 有 ≥1 个项目同文 ≥2，或 F2 显示确有项目被 40 截掉
     ⇒ **登记新未决交拍板**（两条处置：①该面按文本去重计数；②认它忠实反映 events、把 `total` 改名 `returned`）。
     只有植入才出得来 ⇒ 记「机制成立、本种群未触发」并收窄措辞。**不许自己动 router。**
RC：0 读数成立／2 尺子、只读自证、读法对账或某颗牙不过。🔴 本轮**没有产品红判据**（同轮 252b–255：
   "重复算不算缺陷"是口径，交拍板）。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r256_list_surface.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import sqlite3
import sys
import tempfile
from collections import Counter

REPO = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban")
sys.path.insert(0, str(REPO))
TRK = REPO / "data" / "yanban.db"
OUT_DIR = REPO.parent.parent / "输出"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r256ls-"))
MEAS = TMP / "measure.db"
PLANT = TMP / "plant.db"
DUP = "R256DUP7 同一句话记两遍"
LONG = "R256LONG7 " + "长句回环" * 48            # 202 字，>200
SHORT = "R256SHORT7 " + "短句回环" * 47           # 199 字（F6 里现算并断言）
SPACED = "R256SPACED7 含 空 格 的 笔 记"
UNSPACED = "R256SPACED7 含空格的笔记"
LIMIT_DEFAULT = 40                                # router.py:485 的默认 limit
PSEUDO = "t-memory-cap"                           # 轮 255 量到的、不在 projects 表里的伪 id
fails: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("[ok] " if ok else "[RED] ") + name + (("｜" + detail) if detail else ""))
    if not ok:
        fails.append(name)


def note(s: str) -> None:
    print(s)


def ws(s) -> str:
    return "".join(str(s or "").split())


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
check("F0a 两份副本建好，原件 sha/mtime 没动",
      MEAS.is_file() and PLANT.is_file() and digest(TRK) == (sha0, mt0),
      "原件 sha " + sha0 + " mtime_ns " + str(mt0))

import companion.db as db_module                                    # noqa: E402
import companion.api.router as api_router                           # noqa: E402
from companion.conversation import dialogue_manager as dm           # noqa: E402
from fastapi import HTTPException                                   # noqa: E402


def use_db(path: pathlib.Path) -> None:
    if db_module._CONN is not None:
        try:
            db_module._CONN.close()
        except sqlite3.Error:
            pass
    db_module.DB_PATH = path
    db_module._CONN = None


def count_events(pid: str) -> int:
    return int(db_module.get_conn().execute(
        "SELECT count(*) FROM events WHERE project_id=?", (pid,)).fetchone()[0])


def list_out(pid: str) -> dict:
    return api_router.list_memories(pid)


def list_rows(pid: str) -> list[dict]:
    return list_out(pid)["memories"]


def text_count(pid: str, want: str) -> int:
    w = ws(want)
    return sum(1 for m in list_rows(pid) if ws(m["text"]) == w)


# ---------- F1 可达性（测量臂，只读） ----------
use_db(MEAS)                                                      # 🔴 早于任何产品函数
con = sqlite3.connect("file:" + MEAS.as_posix() + "?mode=ro", uri=True)
pids = [r[0] for r in con.execute("SELECT id FROM projects ORDER BY id")]
pseudo_in_projects = con.execute("SELECT 1 FROM projects WHERE id=?", (PSEUDO,)).fetchone() is not None
con.close()
note("[申报 F1] 伪 id " + PSEUDO + " 在 projects 表里=" + str(pseudo_in_projects))

mem: dict[str, list[dict]] = {}
notfound: list[str] = []
for p in pids:
    try:
        mem[p] = list_rows(p)
    except HTTPException as exc:
        mem[p] = []
        if exc.status_code == 404:
            notfound.append(p)
        else:
            check("F1 出现非 404 的 HTTPException（我这条面的读法没料到这一支）", False,
                  p + " status=" + str(exc.status_code))
pseudo_status: str
try:
    list_rows(PSEUDO)
    pseudo_status = "返回行（没抛 404）"
except HTTPException as exc:
    pseudo_status = "HTTP " + str(exc.status_code)

reach = [p for p in pids if p not in notfound]
wrong_404 = [p for p in notfound if dm.load_intent(p) is not None]
wrong_ok = [p for p in reach if dm.load_intent(p) is None]
check("F1a 牙：每个 404 都落在 load_intent 为 None 上、每个可达项目 load_intent 都非 None",
      not wrong_404 and not wrong_ok,
      "404 但 intent 在=" + str(wrong_404[:3]) + " 可达但 intent 没了=" + str(wrong_ok[:3]))
note("[读数 F1] 项目 " + str(len(pids)) + " 个｜404 的 " + str(len(notfound)) + " 个｜可达且零行的 " +
     str(sum(1 for p in reach if not mem[p])) + " 个（404 与零行分开数）")
note("[申报 F1] 伪 id " + PSEUDO + " 打过去：" + pseudo_status + "（不进分母）")

# ---------- F2 读法对账 ----------
bad_a: list[str] = []
bad_b: list[tuple] = []
ev_count: dict[str, int] = {}
for p in reach:
    out = list_out(p)
    ev_count[p] = count_events(p)
    if out["total"] != len(out["memories"]):
        bad_a.append(p)
    if len(out["memories"]) != min(ev_count[p], LIMIT_DEFAULT):
        bad_b.append((p, len(out["memories"]), ev_count[p]))
check("F2a 每个项目 total==len(memories)（:500 就是 len(out)）", not bad_a, "违例 " + str(bad_a[:4]))
check("F2b 每个项目 返回行数==min(events 真数, 40)（只查 events、无过滤无去重）", not bad_b,
      "违例 " + str(bad_b[:4]))
truncated_real = [p for p in reach if ev_count[p] > LIMIT_DEFAULT]
note("[读数 F2] 真种群里 events 数被 40 截掉的项目 " + str(len(truncated_real)) + " 个｜events 真数最大 " +
     str(max(ev_count.values()) if ev_count else 0) + "（0 个＝这一格在本种群没触发，只由 F7 植入证明机制在）")

# ---------- F3 同文重复度（两把尺分开报） ----------
per_whole: dict[str, int] = {}
per_40: dict[str, int] = {}
for p in reach:
    whole = Counter(ws(m["text"]) for m in mem[p])
    k40 = Counter(ws(m["text"])[:40] for m in mem[p])
    per_whole[p] = max(whole.values()) if whole else 0
    per_40[p] = max(k40.values()) if k40 else 0
hit_whole = [p for p in reach if per_whole[p] >= 2]
hit_40 = [p for p in reach if per_40[p] >= 2]
note("[读数 F3①本面键（整条 ws(text)，≤200）] 有 ≥2 条同文的项目 " + str(len(hit_whole)) + "/" + str(len(reach)) +
     "｜最重一组 " + str(max(per_whole.values()) if per_whole else 0) + " 次")
note("[读数 F3②借检索侧那颗键（ws[:40]）] 有 ≥2 条同文的项目 " + str(len(hit_40)) + "/" + str(len(reach)) +
     "｜最重一组 " + str(max(per_40.values()) if per_40 else 0) + " 次（两把尺键不同形，不相减不合并）")

# ---------- F4 截断痕迹（真种群，只量这条面列出的那批行） ----------
con2 = sqlite3.connect("file:" + MEAS.as_posix() + "?mode=ro", uri=True)
listed_ids = [m["id"] for p in reach for m in mem[p]]
raw_by_id: dict[int, str] = {}
if listed_ids:
    q = ",".join("?" * len(listed_ids))
    for i, s in con2.execute("SELECT id, summary FROM events WHERE id IN (" + q + ")", listed_ids):
        raw_by_id[int(i)] = s
con2.close()
at200_rows = sum(1 for p in reach for m in mem[p] if len(m["text"]) == 200)
cut_rows = sum(1 for p in reach for m in mem[p]
               if len(m["text"]) == 200 and len(raw_by_id.get(int(m["id"]), "")) > 200)
note("[读数 F4] 这条面列出的行共 " + str(sum(len(mem[p]) for p in reach)) + " 行｜长度恰好 200 的 " + str(at200_rows) +
     " 行｜其中原文（SQL 现读）>200＝被这一道切掉的 " + str(cut_rows) + " 行｜本批原文最长 " +
     str(max((len(v) for v in raw_by_id.values()), default=0)) + " 字（注入/面板那两处截 160，另一道口径，不相减）")

# ---------- 植入臂（F5–F8 全打在 PLANT） ----------
use_db(PLANT)
target = min(reach, key=lambda p: count_events(p))
base_ev = count_events(target)

n0 = text_count(target, DUP)
id_a = int(api_router.add_memory_note(target, {"text": DUP})["id"])
id_b = int(api_router.add_memory_note(target, {"text": DUP})["id"])
n2 = text_count(target, DUP)
api_router.delete_memory_note(target, id_a)
api_router.delete_memory_note(target, id_b)
n3 = text_count(target, DUP)
back_ev = count_events(target)
check("F5甲 同文双记：加两条 ⇒ 计数 n→n+2（不是 n+1）；逐条删 ⇒ 回 n 且 events 回基线",
      n2 == n0 + 2 and n3 == n0 and back_ev == base_ev,
      "n0=" + str(n0) + " n2=" + str(n2) + " n3=" + str(n3) + " events " + str(base_ev) + "→" + str(back_ev))

len_long, len_short = len(LONG), len(SHORT)
conn = db_module.get_conn()
id_long = int(db_module.write_event(conn, target, "user_note", LONG, {"explicit": True}))
id_short = int(db_module.write_event(conn, target, "user_note", SHORT, {"explicit": True}))
conn.commit()
got_long = next((m for m in list_rows(target) if m["id"] == id_long), None)
got_short = next((m for m in list_rows(target) if m["id"] == id_short), None)
note("[申报 F6] 夹具原文长度 长=" + str(len_long) + " 短=" + str(len_short) + "（算出来再断言，不手填）")
check("F6乙 截断：原文 >200 ⇒ 该面那行恰好 200；原文 199 ⇒ 原样不截",
      len_long > 200 and len_short == 199 and got_long is not None and len(got_long["text"]) == 200 and
      got_short is not None and len(got_short["text"]) == 199,
      "长行 len=" + str(len(got_long["text"]) if got_long else -1) +
      " 短行 len=" + str(len(got_short["text"]) if got_short else -1))

api_router.delete_memory_note(target, id_short)
planted_extra: list[int] = []
conn = db_module.get_conn()
while count_events(target) <= LIMIT_DEFAULT:
    txt = "R256PAD7 第 " + str(len(planted_extra) + 1) + " 条不同的补位笔记"
    planted_extra.append(int(db_module.write_event(conn, target, "user_note", txt, {"explicit": True})))
conn.commit()
true_n, got_n = count_events(target), len(list_rows(target))
check("F7丙 截窗：events >40 ⇒ 返回恰好 40 且小于真数",
      true_n > LIMIT_DEFAULT and got_n == LIMIT_DEFAULT,
      "真数=" + str(true_n) + " 返回=" + str(got_n))
conn = db_module.get_conn()
for i in planted_extra:
    conn.execute("DELETE FROM events WHERE id=? AND project_id=?", (i, target))
conn.commit()
true_n2, got_n2 = count_events(target), len(list_rows(target))
check("F7丙反向 撤到 ≤40 ⇒ 返回行数必须等于真数（只测截了不测不截＝半颗牙）",
      true_n2 <= LIMIT_DEFAULT and got_n2 == true_n2,
      "真数=" + str(true_n2) + " 返回=" + str(got_n2))


def blocked_of(mid: int) -> bool:
    rows = [m for m in list_rows(target) if m["id"] == mid]
    if len(rows) != 1:
        raise RuntimeError("植入的那行在列表面上取到 " + str(len(rows)) + " 条（应恰好 1）")
    return bool(rows[0]["blocked"])


id_sp = int(api_router.add_memory_note(target, {"text": SPACED})["id"])
api_router.block_memory(target, {"text": SPACED})
b_spaced = blocked_of(id_sp)
api_router.unblock_memory(target, {"text": SPACED})
b_none = blocked_of(id_sp)
api_router.block_memory(target, {"text": UNSPACED})
b_unspaced = blocked_of(id_sp)
api_router.unblock_memory(target, {"text": UNSPACED})
check("F8丁 blocklist 口径：逐字含空格 ⇒ True；撤销 ⇒ False；换成剥掉空格那串 ⇒ 仍 False（本面不剥空白）",
      b_spaced and not b_none and not b_unspaced,
      "逐字=" + str(b_spaced) + " 撤销后=" + str(b_none) + " 剥空格去挡=" + str(b_unspaced))
conn = db_module.get_conn()
conn.execute("DELETE FROM events WHERE id=? AND project_id=?", (id_sp, target))
conn.execute("DELETE FROM events WHERE id=? AND project_id=?", (id_long, target))
conn.commit()
note("[申报 F8] `add_memory_note` 只返回 id、没有别的写副作用；F8 用了两次调用（一次为拿 id 的那条已删），"
     "所以这里断言的是同一行的三态布尔，不依赖笔记条数")
note("[申报 F8] `block_memory`/`unblock_memory` 自己把片段截到 [:160]（router.py:444/460）⇒ 这条面"
     "「挡没挡」比的是 events 原文，而它返回的 text 已是 [:200] 的截断形（同一条内容两处口径）")

check("F0z 跑完之后被跟踪库仍逐字未动（sha 与 mtime_ns 都相等）", digest(TRK) == (sha0, mt0),
      "跑后 sha " + digest(TRK)[0])

register_new_open_item = bool(hit_whole) or bool(truncated_real)
data = {
    "projects": len(pids), "http_404": len(notfound),
    "zero_row_projects": int(sum(1 for p in reach if not mem[p])),
    "pseudo_id": PSEUDO, "pseudo_status": pseudo_status,
    "pseudo_in_projects": pseudo_in_projects,
    "events_max_true": max(ev_count.values()) if ev_count else 0,
    "projects_over_limit": len(truncated_real),
    "dup_ge2_projects_whole_key": len(hit_whole),
    "dup_ge2_projects_40_key": len(hit_40),
    "heaviest_whole_key": max(per_whole.values()) if per_whole else 0,
    "heaviest_40_key": max(per_40.values()) if per_40 else 0,
    "listed_rows": int(sum(len(mem[p]) for p in reach)),
    "rows_at_200": at200_rows, "rows_cut_at_200": cut_rows,
    "raw_longest": max((len(v) for v in raw_by_id.values()), default=0),
    "teeth": {"dup": [n0, n2, n3, base_ev, back_ev],
              "trunc": [len_long, len_short,
                        len(got_long["text"]) if got_long else None,
                        len(got_short["text"]) if got_short else None],
              "window": [true_n, got_n, true_n2, got_n2],
              "blocklist_bools": [b_spaced, b_none, b_unspaced],
              "target_project": target},
    "register_new_open_item": register_new_open_item,
}
out_path = OUT_DIR / "_scratch" / "r256_list_surface.json"
out_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
check("F9 读数已落 " + str(out_path), out_path.is_file() and out_path.stat().st_size > 0)

if fails:
    print("判读：尺子／只读自证／牙不过 " + str(len(fails)) + " 条 ⇒ LIST_RC=2｜" + "、".join(fails))
    sys.exit(2)
print("判读：F0–F9 全过 ⇒ LIST_RC=0（404 " + str(len(notfound)) + "｜同文 ≥2 的项目 本面键 " +
      str(len(hit_whole)) + "／40 字键 " + str(len(hit_40)) + "｜被 40 截掉的项目 " + str(len(truncated_real)) +
      "｜登记新未决=" + str(register_new_open_item) + "）")
sys.exit(0)
