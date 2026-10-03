# -*- coding: utf-8 -*-
"""轮 274 · S1+S2：把归因尺从「面内红」换成「这枚植入造成的红」，并给每条面外承重断言出盘上原文。

跑法：PYTHONUTF8=1 python -u 输出/scripts/probe_r274_causal_attribution.py
      纯只读：吃 r272/r273 的存档＋A 族 .py 的 ast，不跑 pytest、不碰 mentor.py、零配额。

判据（跑前写死，出处＝v33「轮 274 的 Step 1」S1/S2；红了只改取数、不放宽判据）：
  P0 存档齐形：键 12／方向侧 24＝2×键数；基线 12 条全绿（`targeted` 与 `file` 都为空）；
     轮 272 日志里「等价改写对照不红」行数＝12；轮 273 补跑的侧集是轮 272 侧集的子集。
  P1 因果口径：**该趟红集 − 基线红集**；本探针只在 P0 证明「基线全绿＋对照不红」时把整条红集
     归因给该枚植入（对照红了就不许这样归因 ⇒ 那一枚作废并申报）。逐侧两个量：面内红条数（三面名单内）、
     面外承重红条数（名单内之外、且归因成立）。
  P2 两个分母并列、不许互相替换：面内口径 两侧都红／只一侧／两侧都无；因果口径同三档；
     再量「**只被面外拦住**」的侧集与键集＝这把 ast 三面尺低估覆盖的幅度。
  P3 恒等式：因果三档相加＝12；侧数 2×两侧都＋只一侧＝24；面内合计＝45、无关合计＝90（与轮 272 存档逐值相等，
     复算错就红）。
  P4 面外承重断言出原文：每条面外红函数名回 A 族取该函数体内**每一条 assert** 的 file:line＋逐字语句；
     同时申报它为什么不在三面名单（函数名 ∉ r271 的 keyface/predface/aliasface；且 assert 行内不含键名字面、
     不含 preds[键] 的谓词名——若 assert 行里真出现该谓词名却没被算进谓词面，那是**口径漂**，判红并点名）。
     🔴 某条面外红取不到任何 assert 原文 ⇒ RC=2（不许拿函数名代替语句）。
  P5 三颗牙：甲＝拿一个不存在的函数名走同一个定位器，必须返回 0 条并标 missing（否则定位器恒真）；
     乙＝已知面外红那条必须取到 ≥1 条语句原文；丙＝已知面内那条必须被分类成「面内」而不是「面外」。
  P6 只读自证：mentor.py＋两份 docs＋A 族全部 .py 的 sha256 跑前跑后逐字相等；r272_*/r273_* 读数文件没被改过。

判线（跑前写死）：因果口径若给某键的某一侧「只有面外红」⇒ 三面尺对该侧结构性失效，未决 47 的措辞要改成
「被键名面之外的断言拦住」并附 P4 的语句原文；若某侧两档都空 ⇒ 那一侧仍是「跑过仍未拦」，逐条点名。
🔴 两种结果都不动产品代码、不补用例、不加闸门。

RC 语义：0＝读数成立／2＝P0–P6 任一格不过（含面外红取不到语句原文）／3＝面外承重红 <3 条（样本太小，
这份「三面尺低估覆盖」不充当读数）。
"""
from __future__ import annotations

import ast
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path("E:/AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
OUT = ROOT / "输出"
G2 = json.loads((OUT / "_scratch" / "r272_gate_bites.json").read_text(encoding="utf-8"))
F3 = json.loads((OUT / "_scratch" / "r273_fill_D.json").read_text(encoding="utf-8"))
R1 = json.loads((OUT / "_scratch" / "r271_rule_assert_face.json").read_text(encoding="utf-8"))
LOG2 = (OUT / "_logs" / "r272_s2_run2.log").read_text(encoding="utf-8", errors="replace")
FAIL, SAY = [], []


def chk(name, ok, detail=""):
    print(("OK " if ok else "🔴 ") + name + ("｜" + detail if detail else ""), flush=True)
    if not ok:
        FAIL.append(name)


def say(s):
    print(s, flush=True)
    SAY.append(s)


# 跑前快照（只读自证的「前」必须在动手之前取，否则这条判据是装饰）
WATCH = [REPO / "companion" / "conversation" / "mentor.py", REPO / "docs" / "RUNTIME_STATE.md",
         REPO / "docs" / "UNDERMIND_BORROW.md"] + sorted(
        p for d in ("tests", "tests2") for p in (REPO / d).rglob("*.py") if p.is_file())
SNAP = {str(p): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest()) for p in WATCH if p.exists()}
ARCH = sorted((OUT / "_scratch").glob("r27[23]_*.json")) + sorted((OUT / "_logs").glob("r27[23]_*"))
ARCH_H = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in ARCH}


def asserts_of(fn):
    """函数体内的 assert 节点；不钻进嵌套的 def/class（那里的断言不承重外层用例）。"""
    out = []

    def rec(node):
        for c in ast.iter_child_nodes(node):
            if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                continue
            if isinstance(c, ast.Assert):
                out.append(c)
            rec(c)

    for st in fn.body:
        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if isinstance(st, ast.Assert):
            out.append(st)
        rec(st)
    return out


KEYS = sorted(G2["keys"])
N = len(KEYS)
ROWS = {(r["key"], r["side"]): r for r in G2["rows"]}
SIDES = sorted(ROWS)
NCTRL = len(re.findall("等价改写对照不红", LOG2))
chk("P0 存档齐形：键 12／侧 24／基线 12 条全绿／对照不红 12 行",
    N == 12 and len(ROWS) == 24 and NCTRL == 12
    and len(G2["baseline"]) == N and all(not v["targeted"] and not v["file"] for v in G2["baseline"].values()),
    "键 %d｜侧 %d｜对照 %d｜基线 %d" % (N, len(ROWS), NCTRL, len(G2["baseline"])))
FILL_SIDES = sorted((r["key"], r["side"]) for r in F3["rows"] if r["side"] != "等价改写")
chk("P0 轮 273 补跑的侧集 ⊆ 轮 272 的 24 侧（补的是同一批植入的另一半，不是新一枚）",
    all(s in ROWS for s in FILL_SIDES), "补 %s" % (FILL_SIDES,))

# ---- 把轮 273 的跨文件补跑并进同一侧的红集（并集，不替换） ----
RED = {(k, s): (sorted(set(ROWS[(k, s)]["own_red"]) | set(ROWS[(k, s)]["alias_red"])),
               sorted(set(ROWS[(k, s)]["unrelated"]))) for (k, s) in SIDES}
FILL_ADD = {}
for r in F3["rows"]:
    if r["side"] == "等价改写":
        continue
    key = (r["key"], r["side"])
    own = {x for pf in r["per_file"] for x in pf["own"] + pf["own_w"]}
    unl = {x for pf in r["per_file"] for x in pf["unrel"]}
    FILL_ADD[key] = (sorted(own - set(RED[key][0])), sorted(unl - set(RED[key][1])))
    RED[key] = (sorted(set(RED[key][0]) | own), sorted(set(RED[key][1]) | unl))
face_red = sum(len(v[0]) for v in RED.values())
out_red = sum(len(v[1]) for v in RED.values())
G_face = sum(len(set(x["own_red"]) | set(x["alias_red"])) for x in ROWS.values())
G_unrel = sum(len(x["unrelated"]) for x in ROWS.values())
chk("P3 恒等式（补跑前）：面内红合计＝轮 272 存档 45、无关红合计＝90", face_red - sum(
    len(a) for a, b in FILL_ADD.values()) == G_face and out_red - sum(
    len(b) for a, b in FILL_ADD.values()) == G_unrel,
    "面内 %d（新增 %d）｜无关 %d（新增 %d）" % (
        face_red, sum(len(a) for a, b in FILL_ADD.values()), out_red, sum(len(b) for a, b in FILL_ADD.values())))

# ---- P1/P2 两个口径并列 ----
FACE_FUNCS = {k: {h[2] for h in R1["keyface"][k]} | {h[2] for h in R1["predface"][k]} | {h[2] for h in R1["aliasface"][k]}
              for k in KEYS}
face_cal, caus_cal, only_out_sides, only_out_keys = [], [], [], set()
for (k, s) in SIDES:
    fin, fout = RED[(k, s)]
    face_cal.append((k, s, bool(fin)))
    caus_cal.append((k, s, bool(fin or fout)))
    if fout and not fin:
        only_out_sides.append("%s/%s" % (k, s))
        only_out_keys.add(k)


def three(cal):
    both = sorted({k for k in KEYS if all(v for (kk, s, v) in cal if kk == k)})
    one = sorted({k for k in KEYS if any(v for (kk, s, v) in cal if kk == k) and k not in both})
    none = sorted({k for k in KEYS if not any(v for (kk, s, v) in cal if kk == k)})
    return both, one, none


FB, FO, FN = three(face_cal)
CB, CO, CN = three(caus_cal)
chk("P3 恒等式（因果口径）：三档相加＝12、真侧数＝2×两侧都＋只一侧、总侧数＝2×12",
    len(CB) + len(CO) + len(CN) == N
    and sum(1 for _, _, v in caus_cal if v) == 2 * len(CB) + len(CO)
    and len(caus_cal) == 2 * N and len(face_cal) == 2 * N,
    "both %d｜one %d｜none %d｜真侧 %d" % (len(CB), len(CO), len(CN), sum(1 for _, _, v in caus_cal if v)))
chk("P2 面内口径复算＝轮 272 那句 8/12（同形＝我没把老数算错）",
    len(FB) == len(G2["both_sides_red"]) and sorted(FB) == sorted(G2["both_sides_red"]),
    "面内 %d｜轮 272 %d" % (len(FB), len(G2["both_sides_red"])))
say("P1/P2 两个分母并列（🔴 不许相加、不许互相替换）：")
say("   面内口径（轮 272 用这个）：两侧都红 %d/%d %s｜只一侧 %d %s｜两侧都无 %d %s"
    % (len(FB), N, FB, len(FO), FO, len(FN), FN))
say("   因果口径（红集−基线，基线全绿＋对照不红）：两侧都红 %d/%d %s｜只一侧 %d %s｜两侧都无 %d %s"
    % (len(CB), N, CB, len(CO), CO, len(CN), CN))
say("   「只被面外拦住」的侧：%d 个 %s｜涉及的键：%d 个 %s"
    % (len(only_out_sides), only_out_sides, len(only_out_keys), sorted(only_out_keys)))

# ---- P4 面外承重断言取盘上 assert 原文 ----
A = sorted(p for d in ("tests", "tests2") for p in (REPO / d).rglob("*.py") if p.is_file())
FUNCS = {}
for p in A:
    try:
        tree = ast.parse(p.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        continue
    src = p.read_text(encoding="utf-8", errors="replace").splitlines()
    rel = str(p.relative_to(REPO))
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test"):
            stmts = [("FILE:%s LINE:%d｜%s" % (rel, c.lineno,
                        " ".join(x.strip() for x in src[c.lineno - 1:c.end_lineno]))) for c in asserts_of(n)]
            body_txt = "\n".join(src[n.lineno - 1:n.end_lineno])
            FUNCS.setdefault(n.name, []).append((rel, n.lineno, stmts, body_txt, asserts_of(n)))
chk("P4 前置：A 族份数与轮 271 存档一致（份数漂＝候选集漂）", len(A) == int(R1["a_count"]),
    "%d vs %d" % (len(A), int(R1["a_count"])))

OUTSIDE = sorted({x for (k, s) in SIDES for x in RED[(k, s)][1]})
say("P4 面外承重断言（去重后 %d 条，逐条取盘上 assert 原文）：" % len(OUTSIDE))
MISSING, DRIFT, PRINTER = [], [], []
for fn in OUTSIDE:
    occ = FUNCS.get(fn)
    if not occ:
        MISSING.append(fn)
        continue
    rel, ln, _, _, _ = occ[0]
    keys_here = sorted({k for k in KEYS if fn in FACE_FUNCS[k]})
    stmts = [s for occ2 in occ for s in occ2[2]]
    nodes = [c for occ2 in occ for c in occ2[4]]
    for k in KEYS:
        if fn in FACE_FUNCS[k]:
            continue
        preds = set(R1["preds"].get(k) or [])

        def touches(a, kk=k, pp=preds):
            """与三面尺同语义：常量**逐字等于**键名，或 Name/Attribute **正好是**谓词名。
            （首跑用子串匹配 ⇒ 把断言消息文案里的 "over_shape 没进重采样循环" 当成口径漂，误判红。）"""
            for c in ast.walk(a):
                if isinstance(c, ast.Constant) and c.value == kk:
                    return True
                if isinstance(c, ast.Name) and c.id in pp:
                    return True
                if isinstance(c, ast.Attribute) and c.attr in pp:
                    return True
            return False

        bad = [a for a in nodes if touches(a)]
        if bad:
            DRIFT.append((k, fn, "LINE:%d" % bad[0].lineno))
    PRINTER.append((fn, rel, ln, stmts, keys_here))
chk("P4 每条面外红都取到了 assert 语句原文（🔴 取不到＝RC=2，不许拿函数名代替语句）",
    not MISSING, "取不到 %s" % (MISSING,))
chk("P4② 谓词名出现在 assert 行里却没被算进谓词面＝口径漂（必须为空，否则本轮读数作废）",
    not DRIFT, "漂 %s" % ([(k, f) for k, f, _ in DRIFT][:3],))
for fn, rel, ln, stmts, kh in PRINTER:
    say("   %-56s %s:%d｜面内归属 %s｜assert %d 条" % (fn, rel, ln, kh or "无", len(stmts)))
    for s in stmts[:3]:
        say("        %s" % s[:150])

# ---- P5 三颗牙 ----
say("P5 牙·甲（定位器不是恒真）：")
ghost = FUNCS.get("_r274_no_such_test_fn")
chk("P5 牙·甲：不存在的函数名 ⇒ 定位器返回空集（这样 MISSING 那条判据才有意义）",
    ghost is None and "_r274_no_such_test_fn" not in FUNCS, "命中 %r" % (bool(ghost),))
say("P5 牙·乙（正对照必须真取到原文）：")
POS = "test_clean_reply_records_zero_rounds"
chk("P5 牙·乙：已知面外红 `%s` 取到 ≥1 条 assert 原文" % POS,
    any(f == POS and stmts for f, _, _, stmts, _ in PRINTER), "")
say("P5 牙·丙（面内/面外分类不许混）：")
NEG = "test_invented_paper_titles_are_stripped"
chk("P5 牙·丙：已知面内函数 `%s` 被分类成面内（它在 r271 的三面名单里）" % NEG,
    any(NEG in FACE_FUNCS[k] for k in KEYS) and NEG not in OUTSIDE,
    "在名单里的键 %s" % ([k for k in KEYS if NEG in FACE_FUNCS[k]],))

# ---- P6 只读自证（快照在动手之前取的 SNAP／ARCH_H） ----
NOW = {str(p): (p.stat().st_mtime_ns, hashlib.sha256(p.read_bytes()).hexdigest())
       for p in WATCH if p.exists()}
CHANGED = sorted(k for k in SNAP if SNAP[k] != NOW.get(k))
chk("P6 只读自证：mentor.py＋两份 docs＋A 族全部 .py 的 sha256/mtime 与跑前快照逐字相等（%d 项）" % len(SNAP),
    len(SNAP) >= 71 and NOW == SNAP, "变了 %s" % (CHANGED[:3],))
ARCH_NOW = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in ARCH}
chk("P6b 吃存档的仪器不许改存档：r272_*/r273_* 读数文件跑完哈希逐字不变（%d 份）" % len(ARCH_H),
    len(ARCH_H) > 0 and ARCH_NOW == ARCH_H, "变了 %d" % sum(1 for k in ARCH_H if ARCH_NOW.get(k) != ARCH_H[k]))

RC = 3 if len(OUTSIDE) < 3 else (2 if FAIL else 0)
say("面外承重红去重条数：%d｜面内合计 %d｜面外合计 %d" % (len(OUTSIDE), face_red, out_red))
(OUT / "_scratch" / "r274_causal_attribution.json").write_text(json.dumps(
    {"keys": KEYS, "face_both": FB, "face_one": FO, "face_none": FN, "causal_both": CB, "causal_one": CO,
     "causal_none": CN, "only_out_sides": only_out_sides, "only_out_keys": sorted(only_out_keys),
     "outside_fns": OUTSIDE, "faces": {k: sorted(FACE_FUNCS[k]) for k in KEYS},
     "fill_added": {("%s/%s" % k): v for k, v in FILL_ADD.items()},
     "asserts": {fn: {"file": rel, "func_line": ln, "face_keys": kh, "stmts": st}
                 for fn, rel, ln, st, kh in PRINTER},
     "missing": MISSING, "drift": DRIFT, "controls": NCTRL, "rc_declared": RC},
    ensure_ascii=False, indent=1), encoding="utf-8")
print("读数落 %s" % (OUT / "_scratch" / "r274_causal_attribution.json"), flush=True)
print("判读：%s" % ("CAUSAL_RC=0（读数成立）" if RC == 0 else
                    "CAUSAL_RC=2（取数／恒等式／原文／牙／只读自证不过）" if RC == 2 else
                    "CAUSAL_RC=3（面外承重红 <3 条，样本太小，这份低估幅度不充当读数）"), flush=True)
sys.exit(RC)
