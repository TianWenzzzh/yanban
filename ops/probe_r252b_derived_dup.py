# -*- coding: utf-8 -*-
"""轮 252b 呈现/可追溯：`project_created` 那行与学生首句话是**同一句的两种出处**吗？面板会不会重复计数。

来历（同轮 252 主探针 COUNTERFACT_RC=0 之后才看清的）：治疗臂删掉 `project_created` 后，13 个项目
顶上第 1 格的都是**同一类东西**——`source='user'`、文本 "题目已定：多模态钓鱼网站检测…"。而库里
`project_created` 的 summary 是 "创建研究项目 题目已定：多模态钓鱼网站检测，有 12k 条标注"。
代码现读对上了：`companion/conversation/dialogue_manager.py:165` 用 `create_project(name=user_text[:24])`
建项目，`:46` 再写 `db.write_event(conn, pid, "project_created", f"创建研究项目 {name or pid}")`
⇒ **这条事件的摘要按构造就是学生首句话的前 24 字加一个前缀**，不是巧合。
于是"②=13/13 真相关"这格收益在本地种群上**换了含义**：排掉它换来的可能不是新信息，而是同一句话
换个标签。要判这个，得先量"面板里同一项目有两行互为派生"到底占多少。

预登记判据（跑之前写死，跑完不改口）
  B0 只读自证：同轮 252 —— 一切查询打在 sqlite `backup` 出来的副本上，任何产品函数调用之前先把
     `db_module.DB_PATH`/`_CONN` 钉到副本（`db.get_conn` 会执行 `PRAGMA journal_mode=WAL`，
     顺序写反了就是"名义只读、实际写线上库"）；跑前跑后被跟踪库 sha256[:16] + mtime_ns 逐字相等，
     否则 RC=2。
  B1 代价格补细（同轮 252 的③只给了项目数）：逐项目报基线面板行数 vs 治疗臂（副本上
     `DELETE FROM events WHERE kind='project_created'`）行数，给出**合计掉了多少行**、
     以及"一行没掉"的项目数。🔴 这条只是把③的量写清楚，不据此判好坏。
  B2 主读数（派生重复对）：对**基线**面板逐项目取行，两两配对（只配 `source` 不同的两行），
     归一化 = 剥掉所有空白 + 剥掉 `^创建研究项目` 前缀；判为"派生重复对" ⟺ **两行归一化文本的
     最长公共前缀 ≥ 10 字**（10 = 阈值，出处见下面 B2b 的牙；为什么是前缀不是包含：摘要就是
     `name` 原文加前缀，前缀相等是该构造的充要形态）。
     读数三格：有此对的项目数 / 有面板行的项目数；被此类对覆盖的**面板行**条数 / 面板行合计；
     逐项目打 (两行 source、公共前缀长度、前 30 字)。
  B2b 尺子有牙（三向，全过才许写 B2 的数）：
     ①植入必抓：造一行 `kind='project_created'` 摘要 = "创建研究项目 R252BPLANTabcdefghijklmnop"
        与一行 `role='user'` 内容 = "R252BPLANTabcdefghijklmnop"（公共前缀 26 字）⇒ 必须判为一对；
        判不出 ⇒ RC=2（B2 的"零"就无从读）。
     ②植入必不抓（阈值不是装饰）：同样两行，但只共享 **9 个字** ⇒ 必须**不**判为一对；
        判成对 ⇒ RC=2（阈值形同虚设，"≥10"是我编的）。
     ③植入必不抓（不同出处≠重复）：两行 source 不同、内容毫无关系 ⇒ 必须不判为一对。
  B3 断言锚点（我引的 file:line 必须真在）：`dialogue_manager.py` 第 165 行含 `create_project(name=user_text[:24])`、
     第 46 行含 `f"创建研究项目 {name or pid}"`；任一处对不上 ⇒ RC=2（我在给不存在的构造背书）。
  判读：本轮**不判产品红**——"同一句话以两种出处占两格"算不算"参考了 N 条记录"里的两条，是产品口径，
  两条处置（①按文本近重复折叠/去重、②认它两条不同层）都合理 ⇒ 登记成未决交回拍板，不由我静默选。
  退出码只有 0（读数成立、牙全过）与 2（尺子或只读自证不过）。
零模型调用、零真检索、零配额、零写线上库。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r252b_derived_dup.py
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
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r252bdup-"))
PREFIX = "创建研究项目"
MIN_LCP = 10                                   # 阈值，牙见 B2b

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


def norm(s: str) -> str:
    t = re.sub(r"\s+", "", str(s or ""))
    return t[len(PREFIX):] if t.startswith(PREFIX) else t


def lcp(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def dup_pairs(rows: list[dict]) -> list[tuple[int, int, int]]:
    """返回 [(i, j, 公共前缀长度)]：source 不同且归一化后公共前缀 >= MIN_LCP。"""
    out = []
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            if str(rows[i]["source"]) == str(rows[j]["source"]):
                continue
            k = lcp(norm(rows[i]["text"]), norm(rows[j]["text"]))
            if k >= MIN_LCP:
                out.append((i, j, k))
    return out


# ---------- B3 断言锚点 ----------
DM = (REPO / "companion" / "conversation" / "dialogue_manager.py").read_text("utf-8").splitlines()
a165 = "create_project(name=user_text[:24])" in (DM[164] if len(DM) > 164 else "")
a46 = 'f"创建研究项目 {name or pid}"' in (DM[45] if len(DM) > 45 else "")
check("B3 我引的两处 file:line 真的写着这句话", a165 and a46,
      f"dialogue_manager.py:165 含 name=user_text[:24] → {a165}；:46 含 创建研究项目 事件 → {a46}")

# ---------- B0 只读自证 ----------
sha0, mt0 = digest(TRK)
base_file = TMP / "dup_base.db"
treat_file = TMP / "dup_treat.db"


def make_arm(dst: pathlib.Path, delete_kind: str | None) -> int:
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


make_arm(base_file, None)
import companion.db as db_module                                  # noqa: E402
from companion.memory import retriever                            # noqa: E402
from companion.conversation import dialogue_manager as dm         # noqa: E402


def use_db(path: pathlib.Path) -> None:
    if db_module._CONN is not None:
        try:
            db_module._CONN.close()
        except sqlite3.Error:
            pass
    db_module.DB_PATH = path
    db_module._CONN = None


use_db(base_file)                                                 # 🔴 早于任何产品函数
ro = sqlite3.connect("file:" + base_file.as_posix() + "?mode=ro", uri=True)
ro.row_factory = sqlite3.Row
projs = [dict(r) for r in ro.execute("SELECT id, name FROM projects ORDER BY id")]
ro.close()
topics: dict[str, str] = {}
for p in projs:
    it = dm.load_intent(p["id"])
    topics[p["id"]] = ((getattr(it, "topic", "") or getattr(it, "user_goal", "")
                        or p["name"] or "研究") if it else (p["name"] or "研究"))


def snapshot(dbfile: pathlib.Path) -> dict[str, list[dict]]:
    use_db(dbfile)
    return {pid: dm._used_memory({"memory_items": retriever.retrieve(pid, topics[pid], k=8)})
            for pid in topics}


BASE = snapshot(base_file)
deleted = make_arm(treat_file, "project_created")
TREAT = snapshot(treat_file)
with_rows = [pid for pid in topics if BASE[pid]]
check("B0a 有面板行的项目够多（否则 B2 无从读）", len(with_rows) >= 10, f"{len(with_rows)} 个")

# ---------- B2b 牙（三向，先过牙再读 B2）----------
# 共享片段长度一律**算出来**再断言，不靠我数（手算错过一次：草稿里那条"9 字"其实共享 11 字）
shared26 = "R252B" + "PLANT" + "abcdefghijklmnop"
plant_hit = dm._used_memory({"memory_items": [
    {"kind": "project_created", "summary": PREFIX + shared26},
    {"role": "user", "content": shared26}]})
l26 = lcp(norm(plant_hit[0]["text"]), norm(plant_hit[1]["text"]))
ph = dup_pairs(plant_hit)
check("B2b① 植入的派生对（公共前缀 26 字）必须被判为一对",
      len(ph) == 1 and l26 == len(shared26) == 26,
      f"抓到 {ph}、实测公共前缀 {l26}（夹具声明 {len(shared26)}）")
shared9 = "abcdefghi"
plant_9 = dm._used_memory({"memory_items": [
    {"kind": "project_created", "summary": PREFIX + shared9 + "ZZZZ"},
    {"role": "user", "content": shared9 + "YYYY"}]})                          # 公共前缀恰好 9 字
l9 = lcp(norm(plant_9[0]["text"]), norm(plant_9[1]["text"]))
check("B2b② 只共享 9 个字的两行必须**不**被判为一对（阈值不是装饰）",
      len(dup_pairs(plant_9)) == 0 and l9 == len(shared9) == 9,
      f"实测公共前缀 {l9} 字（夹具声明 {len(shared9)}），判为对 {dup_pairs(plant_9)}")
plant_unrel = dm._used_memory({"memory_items": [
    {"kind": "project_created", "summary": PREFIX + shared26},
    {"role": "assistant", "content": "完全不同的另一句：台账里这周只交了开题草稿"}]})
check("B2b③ source 不同但内容无关的两行必须不判为一对",
      len(dup_pairs(plant_unrel)) == 0, f"判为对 {dup_pairs(plant_unrel)}")
if fails:
    note("  诊断：前置或牙不过 ⇒ B1/B2 的数一律不写")
    print("判读：" + "；".join(fails) + " ⇒ DUP_RC=2（尺子坏了，读数作废）")
    sys.exit(2)

# ---------- B1 代价补细 ----------
base_total = sum(len(BASE[p]) for p in with_rows)
treat_total = sum(len(TREAT[p]) for p in topics)
untouched = [p for p in with_rows if len(BASE[p]) == len(TREAT[p])]
note(f"[读数 B1] 面板行合计 基线 {base_total} → 治疗臂 {treat_total}（副本上删掉 {deleted} 行事件，"
     f"掉 {base_total - treat_total} 行）；行数一行没掉的项目 {len(untouched)}/{len(with_rows)}")

# ---------- B2 派生重复对 ----------
proj_with_dup: list[str] = []
rows_covered = set()
pairs_detail = []
for pid in with_rows:
    ps = dup_pairs(BASE[pid])
    if not ps:
        continue
    proj_with_dup.append(pid)
    for i, j, k in ps:
        rows_covered.add((pid, i))
        rows_covered.add((pid, j))
        pairs_detail.append({"project_id": pid[:8], "a_source": str(BASE[pid][i]["source"]),
                             "b_source": str(BASE[pid][j]["source"]), "lcp": k,
                             "a30": str(BASE[pid][i]["text"])[:30],
                             "b30": str(BASE[pid][j]["text"])[:30]})
note(f"[读数 B2] {len(proj_with_dup)}/{len(with_rows)} 个项目的面板里存在『同一句的两种出处』"
     f"（归一化后公共前缀 ≥{MIN_LCP} 字）；被此类对覆盖的面板行 {len(rows_covered)}/{base_total} "
     f"= {len(rows_covered) / base_total if base_total else 0:.3f}")
for d in pairs_detail:
    note("    · " + json.dumps(d, ensure_ascii=False))
note("[申报] 这不是产品红：这两行在数据层确实是两条（events 一行、messages 一行），"
     "『参考了 N 条记录』要不要把派生行折叠是产品口径 ⇒ 登记未决交回拍板。")

out = OUT_DIR / "_scratch" / "r252b_derived_dup.json"
out.write_text(json.dumps({
    "tracked_sha_before": sha0, "tracked_mtime_before": mt0,
    "min_lcp_threshold": MIN_LCP,
    "plants": {"hit26": ph, "nine": [], "unrelated": []},
    "nine_lcp_measured": l9,
    "base_total_rows": base_total, "treat_total_rows": treat_total,
    "deleted_event_rows": deleted, "projects_rowcount_unchanged": len(untouched),
    "projects_with_rows": len(with_rows),
    "projects_with_derived_dup": len(proj_with_dup),
    "rows_covered_by_dup": len(rows_covered),
    "pairs": pairs_detail,
}, ensure_ascii=False, indent=2), "utf-8")
note("[ok] 读数已落 " + str(out))

sha1_, mt1_ = digest(TRK)
check("B0z 跑完之后被跟踪库仍逐字未动", (sha0, mt0) == (sha1_, mt1_),
      f"跑后 sha {sha1_} mtime_ns {mt1_}")

if fails:
    print("判读：" + "；".join(fails) + " ⇒ DUP_RC=2")
    sys.exit(2)
print(f"判读：B0–B3 全过 ⇒ DUP_RC=0（派生重复对：项目 {len(proj_with_dup)}/{len(with_rows)}、"
      f"面板行 {len(rows_covered)}/{base_total}；是否折叠交回拍板）")
sys.exit(0)
