# -*- coding: utf-8 -*-
"""轮 253 可追溯/呈现：同一把派生尺挪到**注入侧**——模型看到的 `memory_ctx` 里是不是也塞了同一句话两遍。

为什么做：轮 252 的「17/17 项目、34/58 行互为派生」量的都是**面板**那一层（`_used_memory`，
`companion/conversation/dialogue_manager.py:378`）；未决 39 的处置①写着「只动面板」，
这句话值不值，取决于注入侧（模型真看到的那串）有没有同一件事。

现读来的取数链（不是猜的）：`_mentor_kwargs` 在 `dialogue_manager.py:343-345` 把
`turn["memory_items"]` 拼成 `memory_ctx = "\\n".join(f"- [{kind or role or '?'}] {text[:160]}")`，
并在 `:364` 以键 `"memory_ctx"` 返回 ⇒ 注入行的形态是产品定的，不是我造的；正文阶段
`mentor.build_prompt`（`companion/conversation/mentor.py:308-309`）整段塞入，规划阶段
`mentor.plan_prompt`（`:504`）只带 `memory_ctx[:400]`。

预登记判据（跑之前写死，跑完不改口）
  K0 只读自证：`sqlite3.backup` 现场复制一份副本；**任何产品函数调用之前**先把
     `db_module.DB_PATH`/`_CONN` 钉到副本（`companion/db.py:106-112` 的 `get_conn` 会执行
     `PRAGMA journal_mode=WAL`，而 `_mentor_kwargs` 还会经 `commitments.apply_student_report` 写库
     ⇒ 顺序反了就是写被跟踪库）。跑前跑后对**原件**算 sha256[:16] + st_mtime_ns 断言逐字相等，
     不等 ⇒ RC=2（碰了线上库＝本轮作废）。
  K1 尺子是复用不是新造：`norm/lcp/配对规则`与轮 252b 同形——**同一条"两行 source 不同"的条件也带上**
     （换了配对条件就不是同一把尺）。先用它**重算面板侧**，必须逐字复现
     `输出/_scratch/r252b_derived_dup.json` 记的四个数（有面板行的项目数 / 面板行合计 /
     有派生对的项目数 / 被覆盖行数）⇒ 否则 RC=2（复现不了就说明这把尺与上次不是同一把，
     注入侧的数也就无从对照）。再跑 252b 三向植入：26 字派生对必抓、只共享 9 字必不抓（阈值不是装饰）、
     无关两行必不抓。
  K2 注入侧取数：逐项目取 `dm.load_intent(pid)` 当 `turn["intent"]`（不造 intent），
     **不给** `turn["memory_items"]` ⇒ 让产品自己 `retrieve` + 过滤（`_just_said`/blocklist）+ 截 5 条，
     再读 `kw["memory_ctx"]`，按 `^- [` 切行。USER 用一句与库内存量都不同的新问句
     （否则 `_just_said` 会把学生刚说的那句滤掉，量的就不是真实入窗口）。
     🔴 断言逐项目 `len(注入行) == len(turn["memory_items"])` ——不等 ⇒ RC=2（我切的不是那条注入串）。
  K3 主读数三格（**不许合并成一句**）：①含派生对的项目数 / 注入行 ≥2 的项目数；
     ②被派生对覆盖的注入行条数 / 注入行合计；③这些对里含 `project_created` 的对数 / 不含它的对数
     （后者 >0 ⇒ 光改写入侧的 `project_created` 不够，还有别的派生源）。
     另**申报**一格：不看 source 的配对（同出处近重复也算）有多少对——两把尺分开报，不合成一个数。
     判读方向**不预设**：①>0 ⇒ 未决 39 的折叠**不该只做在面板层**（「只动面板」会留一份真开销）；
     ①==0 ⇒ 明确写「轮 252 那格只影响呈现、不影响模型看到的东西」，处置①的代价随之变小。
  K4 比对敏感性：取一条真有派生对的项目，把注入串里其中一行改一个字符 ⇒ 原来那一对必须消失
     （判"不同"）；仍判同一对 ⇒ RC=2（这条"有/没有"是恒真的，读数不作数）。
  K5 申报（不判）：`memory_ctx[:400]` 那档（规划阶段）里含几行、被截掉几行 ⇒ 只写数值，
     🔴 不许推成"模型因此没看见"（正文档整段塞，两档不同形是未决 37 申报过的既有差异）。
  K6 读数落 `输出/_scratch/r253_inject_dup.json`。
零模型调用、零真检索（TF-IDF 在本地算）、零配额、零写被跟踪库。
RC：0 读数成立／2 尺子或只读自证不过。🔴 **本轮没有产品红判据**（"同一句算不算两条"是产品口径，
   三条处置都合理 ⇒ 交回拍板，不由我静默选）。
用法：cd E:/AIC智能体迁移包 && PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/probe_r253_inject_dup.py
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
PREV = OUT_DIR / "_scratch" / "r252b_derived_dup.json"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="r253inj-"))
COPY = TMP / "injcopy.db"
USER = "这一步我还没定，先说说你建议我下一步做什么？"   # 与库内存量都不同的新问句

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


# ---------- 尺子：与轮 252b 同一份实现（连"两行 source 不同"这个条件一起）----------
PREFIX = "创建研究项目"
MIN_LCP = 10


def norm(s: str) -> str:
    t = re.sub(r"\s+", "", str(s or ""))
    return t[len(PREFIX):] if t.startswith(PREFIX) else t


def lcp(a: str, b: str) -> int:
    n = min(len(a), len(b))
    i = 0
    while i < n and a[i] == b[i]:
        i += 1
    return i


def pair_scan(texts: list[str], sources: list[str] | None) -> list[tuple[int, int, int]]:
    out = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if sources is not None and str(sources[i]) == str(sources[j]):
                continue                                   # ← 252b 的原条件
            k = lcp(norm(texts[i]), norm(texts[j]))
            if k >= MIN_LCP:
                out.append((i, j, k))
    return out


def src_of(line: str) -> str:
    m = re.match(r"^- \[([^\]]*)\]", line)
    return m.group(1) if m else "?"


def body_of(line: str) -> str:
    return line[line.find("]") + 2:] if "]" in line else line


# ---------- K0 ----------
sha0, mt0 = digest(TRK)
src = sqlite3.connect("file:" + TRK.as_posix() + "?mode=ro", uri=True)
dst = sqlite3.connect(str(COPY))
src.backup(dst)
dst.close()
src.close()
check("K0a 只读复制建好，原件 sha/mtime 没动", COPY.is_file() and digest(TRK) == (sha0, mt0),
      "原件 sha " + sha0 + " mtime_ns " + str(mt0))

import companion.db as db_module                                  # noqa: E402
db_module.DB_PATH = COPY                                          # 🔴 早于任何产品函数
db_module._CONN = None
from companion.conversation import dialogue_manager as dm         # noqa: E402
from companion.memory import retriever                            # noqa: E402

check("K0b 产品函数取得到（import 的是仓内那一份）",
      hasattr(dm, "_mentor_kwargs") and hasattr(retriever, "retrieve"), str(getattr(dm, "__file__", "?")))

# ---------- K1 面板侧必须逐字复现轮 252b ----------
prev = json.loads(PREV.read_text("utf-8"))
con = sqlite3.connect("file:" + COPY.as_posix() + "?mode=ro", uri=True)
con.row_factory = sqlite3.Row
pids = [r["id"] for r in con.execute("SELECT id, name FROM projects ORDER BY id")]
names = {r["id"]: r["name"] for r in con.execute("SELECT id, name FROM projects")}
con.close()
topics: dict[str, str] = {}
for p in pids:
    it = dm.load_intent(p)
    topics[p] = ((getattr(it, "topic", "") or getattr(it, "user_goal", "")
                  or names.get(p) or "研究") if it else (names.get(p) or "研究"))


def panel_side() -> tuple[int, int, int, int]:
    projs = tot = dup_projs = 0
    covered: set[tuple[str, int]] = set()
    for p in pids:
        rows = dm._used_memory({"memory_items": retriever.retrieve(p, topics[p], k=8)})
        if not rows:
            continue
        projs += 1
        tot += len(rows)
        ps = pair_scan([str(r["text"]) for r in rows], [str(r["source"]) for r in rows])
        if ps:
            dup_projs += 1
        for i, j, _k in ps:
            covered.add((p, i))
            covered.add((p, j))
    return projs, tot, dup_projs, len(covered)


quad_new = panel_side()
quad_old = (prev["projects_with_rows"], prev["base_total_rows"],
            prev["projects_with_derived_dup"], prev["rows_covered_by_dup"])
check("K1a 面板侧四个数逐字复现轮 252b（尺子是复用不是新造）", quad_new == quad_old,
      f"轮252b {quad_old} vs 本轮 {quad_new}")
shared26 = "R253B" + "PLANT" + "abcdefghijklmnop"
p26 = [PREFIX + shared26, shared26]
check("K1b 植入 26 字派生对必抓",
      len(pair_scan(p26, ["project_created", "user"])) == 1
      and lcp(norm(p26[0]), norm(p26[1])) == len(shared26),
      f"len(shared26)={len(shared26)} 实测 lcp={lcp(norm(p26[0]), norm(p26[1]))}")
shared9 = "abcdefghi"
p9 = [PREFIX + shared9 + "ZZZZ", shared9 + "YYYY"]
check("K1c 只共享 9 字必不抓（阈值不是装饰）",
      len(pair_scan(p9, ["project_created", "user"])) == 0 and lcp(norm(p9[0]), norm(p9[1])) == len(shared9),
      f"实测 lcp={lcp(norm(p9[0]), norm(p9[1]))}（夹具声明 {len(shared9)}）")
check("K1d 无关两行必不抓",
      len(pair_scan([PREFIX + shared26, "完全不同的另一句：台账里这周只交了开题草稿"],
                    ["project_created", "assistant"])) == 0)
check("K1e 同一 source 的两行**不**配（252b 的原条件还在，别悄悄放宽成另一把尺）",
      len(pair_scan([PREFIX + shared26, PREFIX + shared26 + "后缀"], ["user", "user"])) == 0)
if fails:
    note("  诊断：前置或尺子不过 ⇒ 注入侧的数一律不写")
    print("判读：" + "；".join(fails) + " ⇒ INJECT_RC=2（仪器/尺子坏了）")
    sys.exit(2)

# ---------- K2 注入侧：走产品自己的 _mentor_kwargs ----------
per: dict[str, dict] = {}
bad_align: list[str] = []
for p in pids:
    intent = dm.load_intent(p)
    if intent is None:
        continue
    intent.extra = dict(intent.extra or {})
    intent.extra.setdefault("memory_blocklist", [])
    turn = {"project_id": p, "intent": intent, "papers": [], "history": [], "gaps": [], "plan": None}
    kw = dm._mentor_kwargs(turn, USER)
    ctx = kw.get("memory_ctx") or ""
    lines = [l for l in ctx.split("\n") if l.startswith("- [")]
    if len(lines) != len(turn.get("memory_items") or []):
        bad_align.append(p)
    per[p] = {"lines": lines, "n_items": len(turn.get("memory_items") or []), "chars": len(ctx)}
inj_total = sum(len(v["lines"]) for v in per.values())
note(f"[申报] K2 走通 {len(per)} 个项目的 `_mentor_kwargs`；注入行合计 {inj_total} 行；"
     f"注入串为空的项目 {sum(1 for v in per.values() if not v['lines'])} 个")
check("K2b 逐项目 len(注入行)==len(turn[memory_items])（切的就是那条注入串）",
      not bad_align, f"对不上的项目 {bad_align[:3]} 共 {len(bad_align)} 个")

# ---------- K3 主读数三格 ----------
elig = [p for p, v in per.items() if len(v["lines"]) >= 2]
dup_projs: list[str] = []
covered: set[tuple[str, int]] = set()
pc_pairs = other_pairs = allsrc_pairs = 0
detail: list[dict] = []
for p in elig:
    ls = per[p]["lines"]
    texts = [body_of(l) for l in ls]
    srcs = [src_of(l) for l in ls]
    ps = pair_scan(texts, srcs)
    allsrc_pairs += len(pair_scan(texts, None))
    if not ps:
        continue
    dup_projs.append(p)
    for i, j, k in ps:
        covered.add((p, i))
        covered.add((p, j))
        if "project_created" in (srcs[i], srcs[j]):
            pc_pairs += 1
        else:
            other_pairs += 1
        detail.append({"project_id": p[:8], "lcp": k, "src_a": srcs[i], "src_b": srcs[j],
                       "a36": texts[i][:36], "b36": texts[j][:36]})
note(f"[读数①] 注入侧含派生对的项目 {len(dup_projs)}/{len(elig)}（分母＝注入行 ≥2 的项目，"
     f"全库 {len(per)} 个项目里另有 {len(per) - len(elig)} 个不足 2 行）")
note(f"[读数②] 被派生对覆盖的注入行 {len(covered)}/{inj_total}"
     f"（= {len(covered) / inj_total if inj_total else 0:.3f}）")
note(f"[读数③] 这些对里含 project_created 的 {pc_pairs} 对、不含它的 {other_pairs} 对"
     f"（后者 >0 ⇒ 只改写入侧的 project_created 不够，还有别的派生源）")
note(f"[申报] 不看 source 的同出处近重复另有 {allsrc_pairs} 对（与①②那把尺分开报，不合成一个数）")
for d in detail[:12]:
    note("    · " + json.dumps(d, ensure_ascii=False))
if len(detail) > 12:
    note(f"    …（共 {len(detail)} 对，其余同 JSON）")

# ---------- K4 比对敏感性 ----------
if dup_projs:
    p0 = dup_projs[0]
    ls = per[p0]["lines"]
    t0 = [body_of(l) for l in ls]
    s0 = [src_of(l) for l in ls]
    before = pair_scan(t0, s0)
    t1 = list(t0)
    ii = before[0][0]
    t1[ii] = t1[ii][:6] + "≠" + t1[ii][7:]
    after = {(i, j) for i, j, _k in pair_scan(t1, s0)}
    gone = all((i, j) not in after for i, j, _k in before)
    check("K4 把其中一行改一个字符 ⇒ 原来那一对必须消失（证明 K3 的有/无不是恒真）", gone,
          f"改前 {len(before)} 对 → 改后 {len(after)} 对")
else:
    check("K4 没有真派生对可比 ⇒ 敏感性无从自证（①为 0 时这条必须显式红，别静默跳过）", False,
          "dup_projs 为空，此时②③也不该有数")

# ---------- K5 申报：规划档 [:400] ----------
over400 = sum(1 for v in per.values() if v["chars"] > 400)
cut_rows = 0
for v in per.values():
    if not v["lines"]:
        continue
    cut_rows += len(v["lines"]) - len("\n".join(v["lines"])[:400].split("\n"))
note(f"[申报 K5] memory_ctx 超过 400 字的项目 {over400}/{len(per)}；按规划档 `memory_ctx[:400]`"
     f"切，落在窗口外被截掉的行合计 {cut_rows} 行（正文档整段塞；两档不同形是未决 37 申报过的既有差异，"
     f"这里只写数值，不推成『模型因此没看见』）")

out = OUT_DIR / "_scratch" / "r253_inject_dup.json"
out.write_text(json.dumps({
    "tracked_sha_before": sha0, "tracked_mtime_before": mt0,
    "panel_quad_this_round": quad_new, "panel_quad_round252b": quad_old,
    "projects_routed": len(per), "inject_rows_total": inj_total,
    "projects_eligible_ge2_rows": len(elig), "projects_with_inject_dup": len(dup_projs),
    "rows_covered_by_inject_dup": len(covered),
    "pairs_with_project_created": pc_pairs, "pairs_without_project_created": other_pairs,
    "same_source_pairs_declared": allsrc_pairs,
    "pairs_detail": detail, "align_bad": bad_align,
    "ctx_over_400_chars": over400, "rows_cut_by_400_window": cut_rows,
}, ensure_ascii=False, indent=2), "utf-8")
note("[ok] K6 读数已落 " + str(out))

sha1_, mt1_ = digest(TRK)
check("K0z 跑完之后被跟踪库仍逐字未动（sha 与 mtime_ns 都相等）",
      (sha0, mt0) == (sha1_, mt1_), f"跑后 sha {sha1_} mtime_ns {mt1_}")

if fails:
    print("判读：" + "；".join(fails) + " ⇒ INJECT_RC=2（尺子或只读自证坏了，读数作废）")
    sys.exit(2)
print(f"判读：K0–K4 全过 ⇒ INJECT_RC=0（注入侧含派生对的项目 {len(dup_projs)}/{len(elig)}、"
      f"覆盖行 {len(covered)}/{inj_total}、含 pc 的对 {pc_pairs}／不含 {other_pairs}）")
sys.exit(0)
