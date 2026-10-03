# -*- coding: utf-8 -*-
"""轮 273 · S2 补跑：把 S1 判成 **D 档（只跑到一部分文件）** 的那些侧，拿到它们**没跑过的那份文件**上真跑一遍。

为什么要这一格（预登记逐字执行）：轮 272 的每枚植入只跑了「一个文件 ＋ 一个 `-k`」，
而 S1（`输出/scripts/probe_r273_three_way.py`，THREE_RC=0）现读到 `fake_title` 的断言面横跨 **2 份文件**，
其中 `tests2/test_gate_ledger.py:85 test_note_gates_never_breaks_a_reply` **轮 272 从未跑过**
⇒ 那句「两侧都无人拦」在跨文件那一半上是**没测到**，不是没人拦。本仪器把这一半补成读数。

纪律（跑前写死，红了只改取数、不放宽判据）：
  F0 🔴 **锚点与植入体复用现役仪器的同一条推导路径**（轮 272 的 ast 规则：键集＝`v[k]=` 赋值 ∪ 结果字典字面量，
       锚点＝该键源码顺序**最晚**的一次写入），并逐键与 `r272_gate_bites.json["anchors"]` 的
       (起始行, 结束行, 原右值字节) **三元组逐字相等** ⇒ 不等＝两把尺漂了，RC=2（教训出在轮 272 复测键集 6≠12）。
  F1 目标侧集现读 `r273_three_way.json` 里 bucket=='D' 的侧（**不写死键名**）；未跑的断言＝
       entry_hits 里落在「轮 272 未跑过的那些文件」的 (file, func)。
  F2 每键每侧一枚植入：恒不判 `False`／恒判 `bool(text)`；跑两条命令（`-k <未跑函数名>` 定向 ＋ 整文件跑），
       逐枚打印实际命令原文；红**只算**落在那条未跑断言函数名（或该键面内函数名）上的，其余记「无关红」另列。
  F3 每键一枚**值恒等**对照 `(lambda _r273_mutant: <原右值>)(0)`，期望不红；红则该键读数作废。
  F4 🔴 基线先跑（未改动产物）：任何植入之前先把同样两条命令在未跑文件上跑一遍，已红的一律从归因里扣除
       ——不许把「本来就红」算成植入的收益。
  F5 §0.7 还原：逐枚按原字节写回＋`finally` 兜底；自证 sha256 与植入前逐字相等、`_r273_mutant` 残留 False、
       mtime_ns 差＝0；脚本外另取一条 `git diff --numstat` 为空作外证。
  F6 末了全量 `pytest -q` 绿，且**采集数**（passed＋xfailed＋error）与权威行 `^G1 pytest=` 现读逐值对账
       （本轮零新用例 ⇒ 采集数应不变）。
判线（跑前写死，两头都不许静默选）：
  · 补跑后**红在那条未跑断言名下** ⇒ 轮 272 的「该侧无人拦」被**推翻**：该侧改判「有人拦，只是轮 272 没跑到」，
    未决 47 里该键从「装饰」进一步收窄，并写明是哪一枚植入贡献的；
  · 补跑后**仍不红** ⇒ 「两侧都无人拦」升级为**跨文件跑过仍未拦**，未决 47 措辞加强（但仍不补用例、不加闸门，处置权在拍板）。
  · 两种结果都不动产品代码、不新增用例或闸门。
RC：0＝读数成立（F0–F6 全过）／2＝F0 锚点不等、还原自证不过、F3 对照红、F4 基线红被算进收益、F6 全量不绿或采集数与权威行不等／
    3＝D 档侧数 <2（没有要补的格或样本太小，本仪器不出读数）。
天花板（写死）：① 只补「S1 报出来的那些未跑文件」，跨文件之外的形状（如 fixture 间接调用）仍未测；
  ② 定向跑靠函数名映射，函数名在两份文件里重名会串（本轮逐枚打印命令原文并把文件名一起申报）；
  ③ 植入改 mentor.py 字节，中途硬杀仍可能留脏（F5 取脚本外 git 证据）；
  ④ 全量跑会弄脏被跟踪的 data/yanban.db ⇒ 跑完按现读流程复制再 git checkout，不裸删；
  ⑤ 全部在本地，线上分母仍未测（`check_cloud_drift.py` 连不上就写未测）。
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import pathlib

ROOT = pathlib.Path("E:/AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
MENTOR = REPO / "companion" / "conversation" / "mentor.py"
PY = REPO / ".venv" / "Scripts" / "python.exe"
SCR = ROOT / "输出" / "_scratch"
TW = json.loads((SCR / "r273_three_way.json").read_text(encoding="utf-8"))
OLD = json.loads((SCR / "r272_gate_bites.json").read_text(encoding="utf-8"))
DEEP = json.loads((SCR / "r272_deep_shape.json").read_text(encoding="utf-8"))
OUTJ = SCR / "r273_fill_D.json"
MARK = "_r273_mutant"
FAIL = []


def say(s):
    print(s, flush=True)


def chk(name, ok, detail=""):
    say(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""))
    if not ok:
        FAIL.append(name)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------- F0 现读锚点（与轮 272 同一条推导路径） ----------------
ob = MENTOR.read_bytes()
o_st = ob.decode("utf-8")
tree = ast.parse(o_st)
V = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "violations")


def sub_key(t):
    s = t.slice
    if type(s).__name__ == "Index":
        s = s.value
    return s.value if isinstance(s, ast.Constant) and isinstance(s.value, str) else None


writes, rules = {}, {}


def preds(node):
    got = set()
    for c in ast.walk(node):
        if isinstance(c, ast.Call):
            f = c.func
            got.add(f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else ""))
    return got


for n in ast.walk(V):
    if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Subscript):
        kk = sub_key(n.targets[0])
        if kk is not None:
            rules.setdefault(kk, set()).update(preds(n.value))
            writes.setdefault(kk, []).append((n.value.lineno, n.value.end_lineno, n.value))
    elif isinstance(n, ast.Dict):
        for key, val in zip(n.keys, n.values):
            if isinstance(key, ast.Constant) and isinstance(key.value, str):
                rules.setdefault(key.value, set()).update(preds(val))
                writes.setdefault(key.value, []).append((val.lineno, val.end_lineno, val))

ls_off = [0]
for line in o_st.splitlines(True):
    ls_off.append(ls_off[-1] + len(line))


def c2b(text, ch):
    return len(text[:ch].encode("utf-8"))


ANCHOR = {}
for k, ws in writes.items():
    ln, eln, vnode = max(ws, key=lambda w: w[0])
    b0 = c2b(o_st, ls_off[ln - 1] + vnode.col_offset)
    b1 = c2b(o_st, ls_off[eln - 1] + vnode.end_col_offset)
    ANCHOR[k] = (ln, eln, b0, b1, ob[b0:b1])

Dsid = [(v["key"], v["side"]) for v in TW["rows"].values() if v["bucket"] == "D"]
DKEYS = sorted({k for k, _ in Dsid})
say("F0 D 档侧（现读，不写死）：%s｜涉及键 %s" % (Dsid, DKEYS))
chk("F0 锚点与轮 272 存档逐字相等（起始行／结束行／原右值）",
    all(list(ANCHOR[k][:2]) == OLD["anchors"][k][:2] and ANCHOR[k][4].decode("utf-8") == OLD["anchors"][k][2]
        for k in DKEYS),
    "键 %s" % DKEYS)
chk("F0 残留标记在原始 mentor.py 里出现 0 次（否则残留检测没意义）", MARK.encode("utf-8") not in ob)

# ---------------- F1 未跑的断言（现读 entry_hits 减轮 272 跑过的文件） ----------------
TARGET = {}
for k in DKEYS:
    ran = set()
    for nm, v in TW["rows"].items():
        if v["key"] == k:
            ran |= set(v["targeted"])
    un = sorted({(h[0], h[2]) for h in DEEP["entry_hits"][k] if h[0] not in ran})
    TARGET[k] = un
    face_all = sorted({h[2] for h in DEEP["entry_hits"][k]})
    say("F1 %-14s 面内文件 %s｜轮 272 跑过 %s｜未跑断言 %s｜该键全部面内函数 %d 个"
        % (k, sorted({h[0] for h in DEEP["entry_hits"][k]}), sorted(ran), un, len(face_all)))
    chk("F1 每键至少一条未跑断言（否则这格没东西可补）", bool(un), "未跑 %d 条" % len(un))
chk("F3 键的两侧都在 D 档集里（S1 说的「横跨」要两侧都补，缺一侧就是漏测一半）",
    all({s for kk, s in Dsid if kk == k} == {"恒不判", "恒判"} for k in DKEYS), "D 侧 %s" % Dsid)
if FAIL:
    say("判读：FILL_RC=2（取数／对账不过，一个字不植）")
    sys.exit(2)
if len(Dsid) < 2:
    say("判读：FILL_RC=3（D 档侧 <2，没有要补的格）")
    sys.exit(3)


def run(files, kexpr=None):
    cmd = [str(PY), "-m", "pytest", "-q", "-p", "no:cacheprovider"] + list(files)
    if kexpr:
        cmd += ["-k", kexpr]
    r = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    ids = sorted({l.split(" ")[1].split("::")[-1].split("[")[0] for l in out.splitlines() if l.startswith("FAILED ")})
    return r.returncode, ids, " ".join(cmd), out


def tail(out):
    for l in reversed(out.splitlines()):
        if " passed" in l or " failed" in l or " error" in l:
            return l.strip()
    return "（无判定行）"


AT, MT = os.stat(str(MENTOR)).st_atime_ns, os.stat(str(MENTOR)).st_mtime_ns
ROWS = []
try:
    # ---------------- F4 基线（未改动产物） ----------------
    BASE = {}
    for k in DKEYS:
        for f_, fn_ in TARGET[k]:
            rc, ids, cmd, out = run([f_], fn_)
            rcw, idsw, cmdw, outw = run([f_])
            BASE[(k, f_, fn_)] = {"ids": ids, "ids_w": idsw, "rc": rc, "rc_w": rcw, "tail": tail(outw)}
            say("F4 基线 %-14s｜%s｜定向 RC=%d 红 %s｜整文件 RC=%d 红 %d｜%s"
                % (k, fn_, rc, ids, rcw, len(idsw), tail(outw)))
        chk("F4 基线（未植入）该文件全绿——红就必须先归因再谈植入", all(
            not BASE[(k, f_, fn_)]["ids"] and not BASE[(k, f_, fn_)]["ids_w"] for f_, fn_ in TARGET[k]),
            "基线红 %s" % {kk[1:]: BASE[kk]["ids"] + BASE[kk]["ids_w"] for kk in BASE if BASE[kk]["ids"] or BASE[kk]["ids_w"]} or "无")

    # ---------------- F2/F3 逐枚植入 ----------------
    for k in DKEYS:
        ln, eln, b0, b1, orig = ANCHOR[k]
        face_all = sorted({h[2] for h in DEEP["entry_hits"][k]})
        plan = [("恒不判", b"False"), ("恒判", b"bool(text)"), ("等价改写", ("(lambda %s: %s)(0)" % (MARK, orig.decode("utf-8"))).encode("utf-8"))]
        for side, body in plan:
            if side != "等价改写" and (k, side) not in Dsid:
                continue
            nb = ob[:b0] + body + ob[b1:]
            if nb == ob:
                say("🔴 F2 植入 %s/%s 没改动任何字节 ⇒ 这枚不做数" % (k, side))
                FAIL.append("空操作 %s/%s" % (k, side))
                continue
            MENTOR.write_bytes(nb)
            try:
                ast.parse(nb.decode("utf-8"))
            except SyntaxError as e:
                MENTOR.write_bytes(ob)
                os.utime(str(MENTOR), ns=(AT, MT))
                say("🔴 F2 植入 %s/%s 让 mentor.py 语法不过：%s" % (k, side, e))
                FAIL.append("语法不过 %s/%s" % (k, side))
                continue
            per = []
            for f_, fn_ in TARGET[k]:
                rc, ids, cmd, out = run([f_], fn_)
                rcw, idsw, cmdw, outw = run([f_])
                own = sorted(set(ids) & set(face_all))
                unrel = sorted(set(ids) - set(face_all))
                own_w = sorted(set(idsw) & set(face_all))
                unrel_w = sorted(set(idsw) - set(face_all))
                if side == "等价改写":
                    chk("F3 值恒等对照不红（%s｜%s）" % (k, fn_), rc == 0 and not ids and not idsw,
                        "RC=%d/%d｜红 %s" % (rc, rcw, sorted(set(ids) | set(idsw)) or "无"))
                else:
                    say("F2 %s/%s｜%s｜定向 RC=%d 面内红 %s 无关红 %s｜整文件 RC=%d 面内红 %s 无关红 %d｜%s"
                        % (k, side, fn_, rc, own, unrel, rcw, own_w, len(unrel_w), tail(outw)))
                    say("   实际命令：%s" % cmd)
                per.append({"file": f_, "func": fn_, "rc_t": rc, "rc_w": rcw, "own": own, "own_w": own_w,
                            "unrel": sorted(set(unrel) | set(unrel_w)), "cmd": cmd, "cmd_w": cmdw,
                            "tail": tail(outw)})
            ROWS.append({"key": k, "side": side, "body": body.decode("utf-8"), "anchor": [ln, eln],
                         "per_file": per})
            MENTOR.write_bytes(ob)
            os.utime(str(MENTOR), ns=(AT, MT))
finally:
    MENTOR.write_bytes(ob)
    os.utime(str(MENTOR), ns=(AT, MT))

bad = []
if sha(MENTOR) != hashlib.sha256(ob).hexdigest():
    bad.append("sha 不等")
if os.stat(str(MENTOR)).st_mtime_ns != MT:
    bad.append("mtime_ns 没复原")
if MARK.encode("utf-8") in MENTOR.read_bytes():
    bad.append("MUTANT 残留")
res = subprocess.run(["git", "-C", str(REPO), "diff", "--numstat", "--",
                      "companion/conversation/mentor.py"], capture_output=True, text=True,
                     encoding="utf-8", errors="replace").stdout.strip()
chk("F5 还原自证：sha 相等／mtime 差 %d／`%s` 残留 False／git diff --numstat 外证为空"
    % (os.stat(str(MENTOR)).st_mtime_ns - MT, MARK), not bad and not res, "问题 %s｜numstat %s" % (bad or "无", res or "（无）"))

# ---------------- F6 末了全量 ----------------
rcf, idf, cmdf, outf = run([])
say("F6 末了全量：RC=%d｜%s" % (rcf, tail(outf)))
m = re.search(r"(\d+) passed", tail(outf))
mx = re.search(r"(\d+) xfailed", tail(outf))
me = re.search(r"(\d+) error", tail(outf))
collected = (int(m.group(1)) if m else 0) + (int(mx.group(1)) if mx else 0) + (int(me.group(1)) if me else 0)
g1 = ""
for line in (REPO / "docs" / "RUNTIME_STATE.md").read_bytes().decode("utf-8", "replace").replace("\r\n", "\n").split("\n"):
    if line.startswith("G1 pytest="):
        g1 = line
        break
mg = re.search(r"G1 pytest=(\d+) passed / (\d+) deselected", g1)
chk("F6 末了全量绿", rcf == 0 and not idf, "%s｜失败 %s" % (tail(outf), idf or "无"))
chk("F6 采集数（passed＋xfailed＋error）与权威行现读逐值相等（本轮零新用例）",
    bool(mg) and int(mg.group(1)) == collected, "权威 %s｜本轮 %d=%d+%d+%d" % (
        mg and mg.group(1), collected, int(m.group(1)) if m else 0, int(mx.group(1)) if mx else 0,
        int(me.group(1)) if me else 0))

# ---------------- 判线归位 ----------------
for k in DKEYS:
    for side in ("恒不判", "恒判"):
        row = next((r for r in ROWS if r["key"] == k and r["side"] == side), None)
        if row is None:
            continue
        face_red = sorted({x for pf in row["per_file"] for x in pf["own"] + pf["own_w"]})
        base_red = sorted({x for pf in row["per_file"] for kk2, v2 in BASE.items()
                           if kk2[0] == k and kk2[1] == pf["file"] for x in v2["ids"] + v2["ids_w"]})
        say("判线 %s/%s｜跨文件补跑后**面内红**：%s｜无关红：%s｜基线红（已扣除）：%s"
            % (k, side, face_red or "无", sorted({x for pf in row["per_file"] for x in pf["unrel"]}) or "无",
               base_red or "无"))
        if face_red:
            say("   ⇒ 轮 272 那句「该侧无人拦」被**推翻**：红落在从未跑过的那条断言名下（%s）" % face_red)
        else:
            say("   ⇒ 补跑后仍不红 ⇒ 「无人拦」升级为**跨文件跑过仍未拦**")

RC = 2 if FAIL else 0
(OUTJ).write_text(json.dumps({"d_sides": [list(x) for x in Dsid], "keys": DKEYS, "target": {k: [list(x) for x in v]
                                            for k, v in TARGET.items()},
                              "base": {"%s|%s|%s" % kk: v for kk, v in BASE.items()}, "rows": ROWS,
                              "restore_bad": bad, "full": {"rc": rcf, "tail": tail(outf), "ids": idf,
                                                           "collected": collected, "authority": g1.split(" ✅")[0]},
                              "rc_declared": RC}, ensure_ascii=False, indent=1), encoding="utf-8")
say("植入 %d 枚（含对照）｜读数落 %s" % (len(ROWS), OUTJ))
if RC:
    say("判读：FILL_RC=2（还原／对照／基线／全量任一不过）｜失败 %d 项" % len(FAIL))
    sys.exit(2)
say("判读：FILL_RC=0（读数成立）")
sys.exit(0)
