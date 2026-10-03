# -*- coding: utf-8 -*-
"""轮 272 · S2/S3 植入仪器：把「断言面认得这条键」从 ast 级阅读升级成**真跑级拦得住**。

预登记（v31 轮 272 的 Step 1，跑前写死）逐字执行：
  S2 对 `violations()` 现读到的每条规则键做两侧植入——①恒不判 `False`（测「漏判」方向）
     ②恒判 `bool(text)`（测「过判」方向）；每枚跑**定向** pytest（先 `-k` 到该键名下那些函数，
     再补一条整文件跑）；红必须落在**该键名下**的断言上（按函数名核对；红在无关用例上不算收益，逐条申报）。
     每键另跑一枚**等价改写对照**，期望不红——它一旦红，说明红来自改写动作而不是判据方向，该枚读数作废。
  S3 逐枚：植入前保存原字节＋atime/mtime_ns，`finally` 按字节写回，自证 sha256 相等／
     `_r272_mutant` 残留 False／mtime_ns 差申报；整轮结束后全量 `pytest -q` 证明没留损伤。

判据（跑前写死）：
  P0 🔴 键集、谓词集、own 断言面**全部现读源码**（与轮 271/272 同一条推导路径），并把每键的
     键名面／谓词面／别名面条数与本轮 S1 读数文件 `输出/_scratch/r272_deep_shape.json` 逐值对账
     ⇒ 不等就是两把尺漂了，整轮读数作废（RC=2）。JSON 在这里**只当第三方对账**，不当分母来源。
  P1 锚点＝该键在 `violations()` 里**源码顺序最晚的一次写入**（`v[k]=` 赋值 ∪ 结果字典字面量条目），
     逐键打印选中的是哪一处、为什么（多处写入的键 `false_completion` 必须打在覆盖那一处）。
  P2 每枚植入的期望：恒不判 ⇒ 该键名下的正向断言（期望规则开火）必须红；恒判 ⇒ 负向断言必须红。
     读数按面归因：own＝键名面∪谓词面命中的函数；alias＝经一层别名命中的函数（算拦住但要标注）；
     其余一律记「无关红」，**不并进该键的收益**。
  P3 🔴 空操作检测：植入体与原右值字节相同 ⇒ 这枚不做数（申报），另计入「能安全跑的植入」条数；
     少于 3 枚 ⇒ RC=3（这份结论不充当读数）。
  P4 基线：任何植入之前先跑一遍同样的命令（未改动产物），把已经红的用例记下并从归因里扣除
     ⇒ 不许把「本来就红」算成植入的收益，也不许算成损失。
  P5 还原自证不过（sha 不等／残留标记在）／等价改写对照红了 ⇒ RC=2。

🔴 run1 的两处自身错（本文件据此修改，判据一字未放宽；留档 `输出/_logs/r272_s2_run1.log`）：
   ① P6 拿权威行的 `774` 去比 `772 passed, 5 deselected, 2 xfailed` 里「in 之前」的全部数字，
      于是判红——真相是**采集数＝passed＋xfailed＝772＋2＝774**（权威行按采集数写，本轮零新用例）。
      错在我把「passed」当成「采集数」比，属口径层，不是产物层；改成按采集数逐值对账并打印分解。
   ② 归因名单 `new_w + new_t` 没去重 ⇒ 同一条用例在定向与整文件两趟里各红一次，被打印成两个名字，
      人读日志会把「1 条断言红」数成「2 条」。改为先并集去重再分面归类。

天花板（写死）：① 真跑只覆盖**当前夹具与种子**——某侧没红要分「该键名下有断言但本轮没跑到」
  与「该键名下根本没有断言」两种，两者在 P2 的 own 集合里是不同形状，必须分别申报；
  ② `-k` 用函数名映射，映射表错了整枚作废 ⇒ 逐枚打印实际执行的命令原文；
  ③ 植入会改 mentor.py 的字节 ⇒ 中途崩溃就是脏工作区，提交前另取脚本外证据 `git diff --stat` 为空；
  ④ pytest 会弄脏被跟踪的 `data/yanban.db` ⇒ 跑完按现读流程复制再 `git checkout`，不裸删；
  ⑤ 等价改写对照取的是**值恒等**改写（`(lambda _r272_mutant: <原右值>)(0)`），不是布尔重排——
     重排会改变短路求值顺序，本身就是一次语义改动，拿它当对照会把对照自己也变成变量；
  ⑥ 全部在本地，线上分母仍未测；证据层仍在 git 之外（未决 44）。
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path("E:/AIC\u667a\u80fd\u4f53\u8fc1\u79fb\u5305")
REPO = ROOT / "code" / "yanban"
MENTOR = REPO / "companion" / "conversation" / "mentor.py"
PY = REPO / ".venv" / "Scripts" / "python.exe"
ARCH = ROOT / "\u8f93\u51fa" / "_scratch" / "r272_deep_shape.json"
OUTJ = ROOT / "\u8f93\u51fa" / "_scratch" / "r272_gate_bites.json"
MARK = "_r272_mutant"
FAIL, NOTE, ROWS = [], [], []


def say(s):
    print(s, flush=True)


def chk(name, ok, detail=""):
    say(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""))
    if not ok:
        FAIL.append(name)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------------- P0 现读：键集＋谓词集（同轮 271/272 的限定） ----------------
ob = MENTOR.read_bytes()
o_st = ob.decode("utf-8")
tree = ast.parse(o_st)
MODNAMES = set()
for n in tree.body:
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        MODNAMES.add(n.name)
    elif isinstance(n, ast.Assign):
        MODNAMES |= {t.id for t in n.targets if isinstance(t, ast.Name)}
    elif isinstance(n, ast.ImportFrom):
        MODNAMES |= {(a.asname or a.name) for a in n.names}
for n in ast.walk(tree):
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
            and isinstance(n.func.value, ast.Name) and n.func.value.id in MODNAMES:
        MODNAMES.add(n.func.attr)


def sub_key(t):
    s = t.slice
    if type(s).__name__ == "Index":
        s = s.value
    return s.value if isinstance(s, ast.Constant) and isinstance(s.value, str) else None


V = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "violations")
local_call = {}
for n in ast.walk(V):
    if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call):
        f = n.value.func
        local_call[n.targets[0].id] = {f.id if isinstance(f, ast.Name) else getattr(f, "attr", "")}


def preds(node):
    got = set()
    for c in ast.walk(node):
        if isinstance(c, ast.Call):
            f = c.func
            nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            if nm in MODNAMES:
                got.add(nm)
        elif isinstance(c, ast.Name) and c.id in local_call:
            got |= {x for x in local_call[c.id] if x in MODNAMES}
    return got


rules, writes = {}, {}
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
KEYS = sorted(rules)
chk("P0 键集现读 ≥3 且每键都有可改写的写入点", len(KEYS) >= 3 and all(writes.get(k) for k in KEYS),
    "键 %d｜无写入点的键 %s" % (len(KEYS), [k for k in KEYS if not writes.get(k)] or "无"))

# ---------------- P0 own 断言面现读（键名面／谓词面／别名面） ----------------
NOISE = {"assert", "in", "is", "not", "and", "or", "if", "else", "True", "False", "None"}
A = sorted(p for d in ("tests", "tests2") for p in (REPO / d).rglob("*.py") if p.is_file())


def leaves(node):
    out = set()
    for c in ast.walk(node):
        if isinstance(c, ast.Name):
            out.add(c.id)
        elif isinstance(c, ast.Attribute):
            out.add(c.attr)
    return {x for x in out if x not in NOISE}


def dist_to(binds, start, targets, limit):
    if start in targets:
        return 0
    seen, frontier, d = {start}, {start}, 0
    while frontier and d < limit:
        nxt = set()
        for nm in frontier:
            for x in binds.get(nm, set()):
                if x in seen:
                    continue
                if x in targets:
                    return d + 1
                seen.add(x)
                nxt.add(x)
        frontier = nxt
        d += 1
    return None


kf, pf, af = {k: set() for k in KEYS}, {k: set() for k in KEYS}, {k: set() for k in KEYS}
for p in A:
    rel = str(p.relative_to(REPO))
    src = p.read_text(encoding="utf-8", errors="replace")
    try:
        t2 = ast.parse(src)
    except SyntaxError:
        continue
    parent = {}
    for n in ast.walk(t2):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for c in ast.walk(n):
                parent.setdefault(id(c), n.name)
    binds = {}
    for n in ast.walk(t2):
        if isinstance(n, ast.Assign):
            for tg in n.targets:
                if isinstance(tg, ast.Name):
                    binds.setdefault(tg.id, set()).update(leaves(n.value))
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            binds.setdefault(n.name, set()).update(leaves(n))
    for a in [n for n in ast.walk(t2) if isinstance(n, ast.Assert)]:
        fn = parent.get(id(a), "<模块级>")
        for k in KEYS:
            for c in ast.walk(a):
                if isinstance(c, ast.Constant) and c.value == k:
                    kf[k].add((rel, c.lineno, fn))
                elif isinstance(c, ast.Name) and c.id in rules[k]:
                    pf[k].add((rel, c.lineno, fn))
                elif isinstance(c, ast.Attribute) and c.attr in rules[k]:
                    pf[k].add((rel, c.lineno, fn))
                elif isinstance(c, ast.Name) and c.id not in rules[k] \
                        and dist_to(binds, c.id, rules[k], 1) == 1:
                    af[k].add((rel, c.lineno, fn))
prev = json.loads(ARCH.read_text(encoding="utf-8"))
mine = {k: [len(kf[k]), len(pf[k]), len(af[k])] for k in KEYS}
theirs = {k: [int(x) for x in prev["faces"][k]] for k in KEYS}
drift = {k: (mine[k], theirs[k]) for k in KEYS if mine[k] != theirs[k]}
chk("P0 与本轮 S1 读数逐值对账（键名／谓词／别名三面）", not drift, "漂 %s" % (list(drift.items())[:2] or "无"))
chk("P0 A 族份数与 S1 一致", len(A) == prev["a_files"], "%d vs %d" % (len(A), prev["a_files"]))

own_f = {k: sorted({h[2] for h in kf[k] | pf[k]}) for k in KEYS}
ali_f = {k: sorted({h[2] for h in af[k]} - set(own_f[k])) for k in KEYS}
own_files = {k: sorted({h[0] for h in kf[k] | pf[k] | af[k]}) for k in KEYS}

# ---------------- P1 锚点：源码顺序最晚的一次写入 ----------------
ls_off = [0]
for line in o_st.splitlines(True):
    ls_off.append(ls_off[-1] + len(line))


def c2b(text, ch):
    return len(text[:ch].encode("utf-8"))


def byte_span(node):
    s = ls_off[node.lineno - 1] + node.col_offset
    e = ls_off[node.end_lineno - 1] + node.end_col_offset
    return c2b(o_st, s), c2b(o_st, e)


ANCHOR = {}
for k in KEYS:
    ln, eln, vnode = max(writes[k], key=lambda w: w[0])
    b0, b1 = byte_span(vnode)
    orig = ob[b0:b1]
    ANCHOR[k] = (ln, eln, b0, b1, orig)
    say("锚点 %-17s 行 %d..%d｜原右值 %s｜同键写入点 %d 处"
        % (k, ln, eln, orig.decode("utf-8").replace("\r\n", "\\r\\n"), len(writes[k])))
chk("P1 残留标记 `_r272_mutant` 在原始 mentor.py 里出现 0 次（否则残留检测没意义）",
    MARK.encode("utf-8") not in ob, "命中 %d 次" % ob.count(MARK.encode("utf-8")))
chk("P1 每条键的 own 断言面非空（否则这一键两侧都只能读成「根本没有断言」）",
    all(own_f[k] or ali_f[k] for k in KEYS),
    "两侧都空的键 %s" % ([k for k in KEYS if not own_f[k] and not ali_f[k]] or "无"))

# ---------------- 跑 ----------------
def run(files, kexpr=None):
    cmd = [str(PY), "-m", "pytest", "-q", "-p", "no:cacheprovider"] + list(files)
    if kexpr:
        cmd += ["-k", kexpr]
    r = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    ids = sorted({l.split(" ")[1].split("::")[-1].split("[")[0]
                  for l in out.splitlines() if l.startswith("FAILED ")})
    return r.returncode, ids, cmd, out


def failed_count(out):
    for l in reversed(out.splitlines()):
        if " passed" in l or " failed" in l or " error" in l:
            return l.strip()
    return "（无判定行）"


def apply_mutant(k, side, new_bytes):
    ln, eln, b0, b1, orig = ANCHOR[k]
    nb = ob[:b0] + new_bytes + ob[b1:]
    MENTOR.write_bytes(nb)
    try:
        ast.parse(nb.decode("utf-8"))
    except SyntaxError as e:
        MENTOR.write_bytes(ob)
        raise RuntimeError("植入 %s/%s 让 mentor.py 语法不过：%s" % (k, side, e))
    return orig == new_bytes


def restore():
    MENTOR.write_bytes(ob)
    os.utime(str(MENTOR), ns=(AT, MT))


AT, MT = os.stat(str(MENTOR)).st_atime_ns, os.stat(str(MENTOR)).st_mtime_ns
BASE, EMPTY_IMPL = {}, []
for k in KEYS:
    files, names = own_files[k], sorted(set(own_f[k] + ali_f[k]))
    if not files or not names:
        BASE[k] = {"skip": "own 面为空"}
        continue
    rc_t, idt, cmdt, _ = run(files, " or ".join(names))
    rc_w, idw, cmdw, outw = run(files)
    BASE[k] = {"targeted": idt, "file": idw, "cmd_t": " ".join(cmdt), "cmd_w": " ".join(cmdw)}
    say("基线 %-17s 定向 RC=%d 红 %s｜整文件 RC=%d 红 %s"
        % (k, rc_t, idt or "无", rc_w, idw or "无"))
    NOTE.append("基线命令 %-17s：%s" % (k, " ".join(cmdt)))
restore()

SAFE = 0
for k in KEYS:
    if BASE[k].get("skip"):
        say("跳过 %s：%s" % (k, "own 面为空"))
        continue
    base_t, base_w = set(BASE[k]["targeted"]), set(BASE[k]["file"])
    for side in ("恒不判", "恒判", "等价改写"):
        orig = ANCHOR[k][4]
        if side == "恒不判":
            body = b"False"
        elif side == "恒判":
            body = b"bool(text)"
        else:
            body = ("(lambda %s: " % MARK).encode("utf-8") + orig + b")(0)"
        empty = apply_mutant(k, side, body)
        try:
            rc_t, idt, cmdt, out_t = run(own_files[k], " or ".join(sorted(set(own_f[k] + ali_f[k]))))
            rc_w, idw, cmdw, out_w = run(own_files[k])
        finally:
            restore()
        new_t = [x for x in idt if x not in base_t]
        new_w = [x for x in idw if x not in base_w]
        ownset = set(own_f[k])
        alset = set(ali_f[k])
        new_all = sorted(set(new_w) | set(new_t))
        hit_own = [x for x in new_all if x in ownset]
        hit_ali = [x for x in new_all if x in alset and x not in ownset]
        unrel = [x for x in new_all if x not in ownset and x not in alset]
        if side == "等价改写":
            ok = (rc_t == 0 and rc_w == 0) or (not new_t and not new_w)
            chk("P5 等价改写对照不红：%s" % k, ok,
                "新增红 %s｜定向 RC=%d 整文件 RC=%d" % (sorted(set(new_t) | set(new_w)) or "无", rc_t, rc_w))
        else:
            SAFE += 0 if empty else 1
            if empty:
                EMPTY_IMPL.append((k, side))
            ROWS.append({"key": k, "side": side, "own_red": hit_own, "alias_red": hit_ali,
                         "unrelated": unrel, "rc_t": rc_t, "rc_w": rc_w,
                         "cmd_t": " ".join(cmdt), "cmd_w": " ".join(cmdw),
                         "empty": empty, "tail": failed_count(out_w)})
            say("植入 %-17s %s｜own红 %s｜alias红 %s｜无关红 %s｜空操作 %s｜RC=%d/%d｜%s"
                % (k, side, hit_own or "无", hit_ali or "无", unrel or "无", empty, rc_t, rc_w,
                   failed_count(out_w)))

# ---------------- 收尾自证 ----------------
bad = []
if sha(MENTOR) != hashlib.sha256(ob).hexdigest():
    bad.append("sha 不等")
if MARK.encode("utf-8") in MENTOR.read_bytes():
    bad.append("MUTANT 残留")
st = os.stat(str(MENTOR))
if st.st_mtime_ns != MT:
    bad.append("mtime_ns 没复原 差 %d" % (st.st_mtime_ns - MT))
gd = subprocess.run(["git", "-C", str(REPO), "diff", "--numstat", "--",
                     "companion/conversation/mentor.py"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip()
if gd:
    bad.append("git 里 mentor.py 仍脏：" + gd)
chk("S3 还原自证（sha／残留标记／mtime_ns／git 外证）", not bad, bad or "干净")
chk("P3 能安全跑的植入 ≥3（空操作不算）", SAFE >= 3, "SAFE=%d｜空操作 %s" % (SAFE, EMPTY_IMPL or "无"))

full = None
if not bad:
    cmdf = [str(PY), "-m", "pytest", "-q", "-p", "no:cacheprovider"]
    r = subprocess.run(cmdf, cwd=str(REPO), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    outf = (r.stdout or "") + (r.stderr or "")
    idf = sorted({l.split(" ")[1].split("::")[-1].split("[")[0]
                  for l in outf.splitlines() if l.startswith("FAILED ")})
    full = {"rc": r.returncode, "ids": idf, "cmd": " ".join(cmdf), "tail": failed_count(outf)}
    say("末了全量：RC=%d｜%s" % (r.returncode, failed_count(outf)))
    chk("末了全量 `pytest -q` 绿", r.returncode == 0 and not idf, "%s｜失败 %s" % (failed_count(outf), idf or "无"))
    g1 = ""
    for line in (REPO / "docs" / "RUNTIME_STATE.md").read_bytes().decode("utf-8", "replace").splitlines():
        if line.startswith("G1 pytest="):
            g1 = line
            break
    m = re.search(r"G1 pytest=(\d+) passed / (\d+) deselected", g1)
    t = {}
    for word in ("passed", "deselected", "xfailed", "error"):
        mm = re.search(r"(\d+) " + word, full["tail"])
        if mm:
            t[word] = int(mm.group(1))
    collected = t.get("passed", 0) + t.get("xfailed", 0) + t.get("error", 0)
    chk("P6 末了全量与权威行现读对账（🔴 口径＝采集数：passed＋xfailed＋error，权威行也按这个口径写）",
        bool(m) and "passed" in t and "deselected" in t
        and int(m.group(1)) == collected and int(m.group(2)) == t.get("deselected", -1),
        "权威行 采集 %s／deselect %s ↔ 本轮 %d=%s＋%d＋%d／deselect %s"
        % (m and m.group(1), m and m.group(2), collected, t.get("passed", 0),
           t.get("xfailed", 0), t.get("error", 0), t.get("deselected")))

BOTH, ONE, NONE = [], [], []
for k in KEYS:
    sides = [r for r in ROWS if r["key"] == k and r["side"] != "等价改写"]
    red = [r for r in sides if (r["own_red"] or r["alias_red"]) and not r["empty"]]
    if len(sides) == 2 and len(red) == 2:
        BOTH.append(k)
    elif red:
        ONE.append((k, [r["side"] for r in red]))
    elif sides:
        NONE.append(k)
DECOR = [r for r in ROWS if not r["own_red"] and not r["alias_red"] and not r["empty"]]
NOTE.append("判线：两侧都红（从「ast 级认得」升级为「真跑级拦得住」）%d/%d %s｜只有一侧 %s｜两侧都无人拦 %s"
            % (len(BOTH), len(KEYS), BOTH, ONE, NONE))
NOTE.append("🔴 装饰（改反了却没有任何该键名下的断言红）逐条：%s"
            % [(r["key"], r["side"], "own 面有 %d 个函数但本轮没跑到" % (len(own_f[r["key"]])
               + len(ali_f[r["key"]])) if (own_f[r["key"]] or ali_f[r["key"]]) else "根本没有该键断言")
               for r in DECOR] or "无")
NOTE.append("无关红（不并进任何键的收益）：%s"
            % sorted({(r["key"], r["side"], x) for r in ROWS for x in r["unrelated"]}) or "无")
if full:
    NOTE.append("末了全量命令：%s" % full["cmd"])

RC = 3 if SAFE < 3 else (2 if FAIL else 0)
OUTJ.write_text(json.dumps({"keys": KEYS, "anchors": {k: list(ANCHOR[k][:2]) + [ANCHOR[k][4].decode("utf-8")]
                                                     for k in KEYS},
                            "own_funcs": own_f, "alias_funcs": ali_f, "baseline": BASE,
                            "rows": ROWS, "decorative": [(r["key"], r["side"]) for r in DECOR],
                            "both_sides_red": BOTH, "safe_implants": SAFE,
                            "empty_implants": EMPTY_IMPL, "restore_bad": bad, "full": full,
                            "notes": NOTE}, ensure_ascii=False, indent=1), encoding="utf-8")
say("申报：" + chr(10) + chr(10).join(NOTE))
say("读数落 %s" % OUTJ)
say("判读：PLANT_RC=%d（%s）" % (RC, {0: "读数成立", 2: "对照红了／还原不自证／对账漂了",
                                    3: "能安全跑的植入 <3，这份结论不充当读数"}[RC]))
sys.exit(RC)
