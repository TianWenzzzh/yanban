# -*- coding: utf-8 -*-
"""轮 254 可追溯：把轮 253 那句「面板 58 行 vs 注入 53 行，两个数不许相减」换成**逐行归因**。

轮 253 我自己在 docs 里立了一格天花板：两条路取到的记忆行不是一个分母（面板 58 / 注入 53），
"少 5 行"没归因之前就没资格解释。本轮补它。

两条路（都走产品自己的函数，不自己拼）：
  甲＝轮 252b 那条：`retriever.retrieve(pid, 我那份带回退的 topic, k=8)` → `dialogue_manager._used_memory`；
  乙＝轮 253 那条：**不给** `turn["memory_items"]`，让 `_mentor_kwargs`（`companion/conversation/dialogue_manager.py:326-341`）
       自己 `retrieve(pid, intent.topic or "", k=8)` → 过滤 → `[:5]`，再读它键出来的那批。

预登记判据（跑之前写死，跑完不改口）
  N0 只读自证：`sqlite3.backup` 现场复制副本；任何产品函数调用之前先把
     `db_module.DB_PATH`/`_CONN` 钉到副本（`companion/db.py:106-112` 的 `get_conn` 会执行
     `PRAGMA journal_mode=WAL`，`_mentor_kwargs` 还会经 `commitments.apply_student_report` 写库）。
     跑前跑后被跟踪库 sha256[:16]+st_mtime_ns 逐字相等，否则 RC=2。
     🔴 改口（首跑记录，见 输出/_logs/r254_gap_attribution.log 第一次 RC=2）：原写"两份副本、植入臂补插消息"。
        首跑三颗牙全红，逐条读代码后查明两颗是**我的量法错**（①②见下），第三颗（③的补插）依赖 TF-IDF
        真把补插行检索进来才成立 ⇒ 换成"真实种群里 注入==候选[:5] 且 候选>5"，它比植入更强（不打桩、
        用的就是这份种群），反向对照换成"存在一个候选 ≤5 的项目上注入==候选"（证明截窗不是恒开火）。
        补插既然删掉，第二份副本没有对象 ⇒ 只剩一份；这不影响被跟踪库的只读自证。
  N1 取路可复现：甲合计行数必须逐字复现 `r252b_derived_dup.json` 记的 58，乙必须逐字复现
     `r253_inject_dup.json` 记的 53 ⇒ 任一不等就 RC=2（说明这两条路本身变了，归因没有意义）。
     行身份 = (source, 归一化后文本前 60 字)，归一化＝剥掉所有空白（甲侧 `.strip()[:160]`、
     乙侧原文，前 60 字对得上；这点在 N3d 用正/负对照各测一次，不靠我说"对得上"）。
  N2 主读数：甲有乙无的行逐行归因到四道机制之一——
       ①`_just_said`（该行文本是当前这句的子串，`dialogue_manager.py:332-336`）
       ②blocklist（`intent.extra["memory_blocklist"]` 命中，`:337-339`）
       ③`[:5]` 截窗（`:340`，retrieve 给 k=8、注入只留 5 条）
       ④候选集不同形（该行**根本不在**乙那次 `retrieve(pid, intent.topic or "", k=8)` 的输出里
         ⇒ 甲乙的 query 不同形，不是被滤掉的）
     🔴 **未归因行数必须 == 0** 才写这份归因；有未归因 ⇒ RC=2（还有第五道机制没读到，正确动作是去读代码）。
     🔴 另一向也报：**乙有甲无**的行数（只数一边会把"两路本来就取到不同东西"读成"注入被滤掉"）。
  N3 牙（每道机制都要开火，逐条两向）：
     N3a ①：`_just_said` 的比较关系实测在 `:334-335`——`t = 剥空白的整行文本`，判 `t in now`（now＝剥空白的
         本轮这句）。所以植入 **user_text 必须是整行原文，不能截断**（首跑我截了 [:40]，行长 >40 时 `t in now`
         必假 ⇒ 那是我的量法错，不是机制不存在）。反向对照的"回来"用的无关句要**先断言不含该行文本**，
         否则"回来"是恒真。
     N3b ②：blocklist 实测在 `:339`——`b in (summary or content)`，**逐字子串、不剥空白**。首跑我先剥了空白
         再取 12 字，命中不了原文 ⇒ 改成从原文里正则取一段连续 12 个非空白字符，并先断言 `frag in 原文`。
     N3c ③：见 N0 的改口——用真实种群里"注入序列 == 候选序列的前缀 且 候选更长"证明是截窗（若中间被 ①②
         滤掉过，前缀等式就会破），再用"存在候选 ≤5 且注入 == 候选"的项目证明截窗不恒开火。
     N3d 成员判定不恒假：同一行在"它确实在"的列表里必判在、在"它确实不在"的列表里必判不在。
     任一不过 ⇒ RC=2（那道的"机制在"只是我说的）。
  N4 申报：②/③ 的**行数可以为 0**（本地 blocklist 全空、候选常常 ≤5）；0 不等于机制坏——机制由 N3 证明，
     本轮只报"这份种群真流量里它开火几次"。
  N5 读数落 `输出/_scratch/r254_gap_attribution.json`。
零模型调用、零真检索（TF-IDF 在本地算）、零配额、零写被跟踪库。
RC：0 读数成立／2 尺子、只读自证或未归因格不过。🔴 本轮**没有产品红判据**：这是对我自己两层分母的对账，
   两路行数不同本身不是缺陷（缺陷要另立判据，见未决 39/37）。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r254_gap_attribution.py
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
PREV_252B = OUT_DIR / "_scratch" / "r252b_derived_dup.json"
PREV_253 = OUT_DIR / "_scratch" / "r253_inject_dup.json"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r254gap-"))
MEAS = TMP / "measure.db"          # 副本（产品仍会往这份写 ledger，但绝不碰原件）

USER_UNRELATED = "这一步我还没定，先说说你建议我下一步做什么？"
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


def make_copy(dst: pathlib.Path) -> None:
    src = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
    con = sqlite3.connect(str(dst))
    src.backup(con)
    src.close()
    con.close()


def norm60(s: str) -> str:
    return re.sub(r"\s+", "", str(s or ""))[:60]


def ws(s: str) -> str:
    return "".join(str(s or "").split())


def ident(source: str, text: str):
    """行身份。🔴 首跑用 `ws(text)[:60]`，N3a 的牙因此判红：这批 assistant 内容开头是同一串
    `[MOCK-LLM]system='你是「研伴」…`，**60 字根本不够区分两条不同的行** ⇒ "被挡"看起来没发生
    （其实那行的这一份被挡了，另一份同前缀的还在）。改用 160 字：甲侧 `_used_memory` 是
    `.strip()[:160]`、乙侧注入行是 `[:160]`（`dialogue_manager.py:344` / `:383`），两层本来就
    在同一处截断，所以 160 字这一刀跨层可比；不唯一由 N1d 逐项目数出来，不靠我相信。"""
    return (str(source), ws(str(text)[:160]))


# ---------- N0 ----------
sha0, mt0 = digest(TRK)
make_copy(MEAS)
check("N0a 副本建好，原件 sha/mtime 没动",
      MEAS.is_file() and digest(TRK) == (sha0, mt0),
      "原件 sha " + sha0 + " mtime_ns " + str(mt0))

import companion.db as db_module                                   # noqa: E402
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


use_db(MEAS)                                                       # 🔴 早于任何产品函数
con = sqlite3.connect("file:" + MEAS.as_posix() + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
pids = [r["id"] for r in con.execute("SELECT id FROM projects ORDER BY id")]
names = {r["id"]: r["name"] for r in con.execute("SELECT id, name FROM projects")}
n_msg_pre = con.execute("SELECT count(*) FROM messages").fetchone()[0]
con.close()
topics: dict[str, str] = {}
for p in pids:
    it = dm.load_intent(p)
    topics[p] = ((getattr(it, "topic", "") or getattr(it, "user_goal", "")
                  or names.get(p) or "研究") if it else (names.get(p) or "研究"))


def path_a(p: str):
    """甲＝轮 252b 那条路。"""
    rows = dm._used_memory({"memory_items": retriever.retrieve(p, topics[p], k=8)})
    return [(str(r["source"]), str(r["text"])) for r in rows]


def path_b(p: str, user_text: str = USER_UNRELATED, blocklist=None, fresh: bool = True):
    """乙＝轮 253 那条路：不给 memory_items，让产品自己取＋滤＋截。返回 (行身份列表, 候选列表)。"""
    intent = dm.load_intent(p)
    if intent is None:
        return [], []
    intent.extra = dict(intent.extra or {})
    if blocklist is None:
        intent.extra.setdefault("memory_blocklist", [])
    else:
        intent.extra["memory_blocklist"] = list(blocklist)
    turn = {"project_id": p, "intent": intent, "papers": [], "history": [], "gaps": [], "plan": None}
    if not fresh:
        turn.pop("memory_items", None)
    dm._mentor_kwargs(turn, user_text)
    items = turn.get("memory_items") or []
    cands = retriever.retrieve(p, intent.topic or "", k=8)
    return ([(str(m.get("kind") or m.get("role") or "?"),
              str(m.get("summary") or m.get("content") or "")) for m in items],
            [(str(m.get("kind") or m.get("role") or "?"),
              str(m.get("summary") or m.get("content") or "")) for m in cands])


A = {p: path_a(p) for p in pids}
B_items, B_cands = {}, {}
for p in pids:
    bi, bc = path_b(p)
    B_items[p], B_cands[p] = bi, bc
a_rows = sum(len(v) for v in A.values())
b_rows = sum(len(v) for v in B_items.values())
cand_rows = sum(len(v) for v in B_cands.values())

# ---------- N1 两条路各自复现上一轮读数 ----------
prev252 = json.loads(PREV_252B.read_text("utf-8"))
prev253 = json.loads(PREV_253.read_text("utf-8"))
check("N1a 甲路复现轮 252b 的面板行合计", a_rows == prev252["base_total_rows"],
      f"本轮甲 {a_rows} vs 轮252b {prev252['base_total_rows']}")
check("N1b 乙路复现轮 253 的注入行合计", b_rows == prev253["inject_rows_total"],
      f"本轮乙 {b_rows} vs 轮253 {prev253['inject_rows_total']}")
check("N1c 乙路候选数申报（候选合计 ≥ 注入合计，截窗上限才成立）", cand_rows >= b_rows,
      f"候选合计 {cand_rows} vs 注入合计 {b_rows}（截窗最多拿掉 {cand_rows - b_rows} 行）")
# N1d 行身份唯一性：跨层只能按文本比（messages 那侧 retrieve 不返回 id），所以"键撞了"必须先数出来。
#     不唯一 ⇒ 一切『在/不在』判定作废（一条被挡的行会被另一条同键的行掩盖成"没被挡"）。
dup_a = sum(len(A[p]) - len({ident(s, t) for s, t in A[p]}) for p in pids)
dup_b = sum(len(B_items[p]) - len({ident(s, t) for s, t in B_items[p]}) for p in pids)
check("N1d 行身份在甲侧、乙侧各自唯一（不唯一＝这条尺分辨不出两条不同的行，归因作废）",
      dup_a == 0 and dup_b == 0, f"甲侧重复 {dup_a} 处／乙侧重叠 {dup_b} 处")
if fails:
    note("  诊断：两条路本身对不上旧读数 ⇒ 归因一律不写")
    print("判读：" + "；".join(fails) + " ⇒ GAP_RC=2")
    sys.exit(2)

# ---------- N3 牙（先过牙，再写归因）----------
# 挑一个乙里行数 ≥2 的项目做牙（牙只能打在"确实在窗口里"的行上，否则"被挡"是恒真的）
probe_p = max(B_items, key=lambda p: len(B_items[p]))
b0 = {ident(s, t) for s, t in B_items[probe_p]}

# 🔴 牙的目标行要 ② 用得上：② 比的是**不剥空白**的逐字子串（:339），所以原文里得有连续 12 个非空白字符
tgt = next(((s, t) for s, t in B_items[probe_p] if re.search(r"\S{12}", t)), None)
check("N3p 目标行选得到：乙里存在含连续 12 个非空白字符的行（② 的牙才有对象）", tgt is not None,
      f"probe_p 注入行数={len(B_items[probe_p])}")
if tgt is None:
    print("判读：N3p ⇒ GAP_RC=2（牙没有可打的对象，归因作废）")
    sys.exit(2)
tgt_src, tgt_txt = tgt
check("N3d① 成员判定正向对照：乙里那行确实被认出来在乙",
      ident(tgt_src, tgt_txt) in b0, f"{tgt_src}/{norm60(tgt_txt)[:16]}")
check("N3d② 成员判定反向对照：一个不存在的身份必判不在",
      ident("project_created", "R254NOTAREALROW 不存在的那一行") not in b0)
check("N3d③ 无关句里不含目标行（否则下面『换回无关句⇒该行回来』是恒真）",
      ws(tgt_txt) not in ws(USER_UNRELATED), f"ws(目标行) 前 24={ws(tgt_txt)[:24]!r}")
# ① _just_said：比的是**剥空白后的整行文本 in 剥空白后的本轮这句**（:334-335）⇒ user_text 必须给整行原文
# 🔴 判定用**逐字整行元组的条数**，不用 ident 集合：identity 是文本前缀，撞了就会把"另一条同前缀的行还在"
#    读成"这行没被挡"（首跑 N3a 假红的真因）。
bi1, _c1 = path_b(probe_p, user_text=tgt_txt)
hit1 = bi1.count((tgt_src, tgt_txt)) == 0
bi1b, _c1b = path_b(probe_p, user_text=USER_UNRELATED)
back1 = bi1b.count((tgt_src, tgt_txt)) >= 1
check("N3a 机制①`_just_said` 两向：user_text 用该行整行原文 ⇒ 必被挡；换回无关句 ⇒ 必回来",
      hit1 and back1, f"被挡={hit1} 回来={back1}｜挡后该行条数={bi1.count((tgt_src, tgt_txt))}")
# ② blocklist：片段从**原文**里正则取（不剥空白），并先自证它是原文的逐字子串
frag = re.search(r"\S{12}", tgt_txt).group(0)
check("N3d④ 片段确为原文逐字子串（否则『塞进 blocklist⇒被挡』测的不是这个机制）", frag in tgt_txt,
      f"片段={frag!r}")
bi3, _c3 = path_b(probe_p, blocklist=[frag])
hit2 = bi3.count((tgt_src, tgt_txt)) == 0
bi4, _c4 = path_b(probe_p, blocklist=[])
back2 = bi4.count((tgt_src, tgt_txt)) >= 1
check("N3b 机制②blocklist 两向：塞进逐字片段 ⇒ 必被挡；清空 ⇒ 必回来", hit2 and back2,
      f"片段={frag!r} 被挡={hit2} 清空后回来={back2}")
# ③ [:5] 截窗：正向＝"注入序列逐条 == 候选序列的前 5 条 且 候选更长"（中间若被 ①② 滤过，前缀等式就破，
#    所以少掉的只能来自 [:5]）；反向＝存在"候选 ≤5 且 注入 == 候选"的项目（截窗不恒开火）
fire = [p for p in pids if len(B_cands[p]) > 5 and B_items[p] == B_cands[p][:5]]
calm = [p for p in pids if 0 < len(B_cands[p]) <= 5 and B_items[p] == B_cands[p]]
check("N3c 机制③`[:5]` 两向：有『候选>5 且 注入==候选[:5]』的项目＋有『候选≤5 且 注入==候选』的项目",
      bool(fire) and bool(calm),
      f"咬人 {len(fire)} 个／不咬 {len(calm)} 个｜逐项目(候选:注入)="
      + ",".join(f"{len(B_cands[p])}:{len(B_items[p])}" for p in pids))
if fails:
    note("  诊断：某道机制没证明 ⇒ 那道的行数一律不写（只写没牙的那句）")
    print("判读：" + "；".join(fails) + " ⇒ GAP_RC=2（尺子坏了，归因作废）")
    sys.exit(2)

# ---------- N2 逐行归因 ----------
from collections import Counter

a_only: list[dict] = []
b_only_n = 0
for p in pids:
    ak = Counter(ident(s, t) for s, t in A[p])
    bk = Counter(ident(s, t) for s, t in B_items[p])
    ck = {ident(s, t) for s, t in B_cands[p]}
    b_only_n += sum((bk - ak).values())      # 按重数，不按集合（集合会把重复行吞成一条）
    matched: Counter = Counter()
    for src, txt in A[p]:
        idt = ident(src, txt)
        if matched[idt] < bk[idt]:
            matched[idt] += 1                # 这一份在乙里还有对应行 ⇒ 不算"甲有乙无"
            continue
        if idt not in ck:
            mech = "④候选集不同形（query 不同）"
        elif ws(txt) and ws(txt) in ws(USER_UNRELATED):
            mech = "①_just_said"
        elif any(b and b in txt for b in ((dm.load_intent(p).extra or {}).get("memory_blocklist") or [])):
            mech = "②blocklist"
        elif len(B_items[p]) >= 5 and B_items[p] == B_cands[p][:len(B_items[p])]:
            # 注入就是候选的前缀且已顶到 5 ⇒ 只能来自 [:5]（中间被滤过则前缀等式不成立）
            mech = "③[:5] 截窗"
        else:
            mech = "未归因"
        a_only.append({"project_id": p[:8], "source": src, "mech": mech, "text36": str(txt)[:36]})
by_mech: dict[str, int] = {}
for r in a_only:
    by_mech[r["mech"]] = by_mech.get(r["mech"], 0) + 1
unatt = [r for r in a_only if r["mech"] == "未归因"]
note(f"[读数 N2] 甲有乙无的行 {len(a_only)} 行（甲合计 {a_rows}、乙合计 {b_rows}，差值 {a_rows - b_rows}）")
note("           逐道：" + json.dumps(by_mech, ensure_ascii=False, sort_keys=True))
note(f"[读数 N2'] 另一向：乙有甲无的行 {b_only_n} 行（只数一边会把两路不同形读成『注入被滤掉』）")
for r in a_only:
    note("    · " + json.dumps(r, ensure_ascii=False))
check("N2a 未归因行数必须为 0（有未归因＝还有第五道机制没读到 ⇒ 去读代码，不放宽判据）",
      not unatt, f"未归因 {len(unatt)} 行 {[r['text36'][:20] for r in unatt[:3]]}")
check("N2b 归因合计与差值自洽：Σ归因 == 甲有乙无的行数", len(a_only) == a_rows - b_rows + b_only_n,
      f"归因 {len(a_only)} vs (甲-乙)差 {a_rows - b_rows} + 乙独有 {b_only_n}")

out = OUT_DIR / "_scratch" / "r254_gap_attribution.json"
out.write_text(json.dumps({
    "tracked_sha_before": sha0, "tracked_mtime_before": mt0,
    "a_rows": a_rows, "b_rows": b_rows, "candidate_rows": cand_rows,
    "reproduced_252b": prev252["base_total_rows"], "reproduced_253": prev253["inject_rows_total"],
    "a_only_rows": len(a_only), "b_only_rows": b_only_n,
    "by_mech": by_mech, "unattributed": len(unatt), "detail": a_only,
    "teeth": {"just_said_block_and_release": [hit1, back1], "blocklist": [hit2, back2],
              "blocklist_frag": frag, "cap_fire_projects": len(fire),
              "cap_calm_projects": len(calm), "target_row": [tgt_src, norm60(tgt_txt)],
              "messages_rows_on_copy": n_msg_pre},
}, ensure_ascii=False, indent=2), "utf-8")
note("[ok] N5 读数已落 " + str(out))

sha1_, mt1_ = digest(TRK)
check("N0z 跑完之后被跟踪库仍逐字未动（sha 与 mtime_ns 都相等）",
      (sha0, mt0) == (sha1_, mt1_), f"跑后 sha {sha1_} mtime_ns {mt1_}")

if fails:
    print("判读：" + "；".join(fails) + " ⇒ GAP_RC=2")
    sys.exit(2)
print(f"判读：N0–N3 全过、未归因 0 ⇒ GAP_RC=0（甲有乙无 {len(a_only)} 行，"
      f"逐道 {json.dumps(by_mech, ensure_ascii=False)}；乙有甲无 {b_only_n} 行）")
sys.exit(0)
