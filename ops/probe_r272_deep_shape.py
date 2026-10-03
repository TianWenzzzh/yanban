# -*- coding: utf-8 -*-
"""轮 272 · S1 只读普查：断言面里「比一层别名更深」的形状有几处（补轮 271 欠的那格天花板③）。

为什么先做这一格：轮 271 的 pin 分解（双向 10／只正向 2／只负向 0）是**下限**——它说「这条断言里没有那个名字」，
可「没有那个名字」有两种成因：真没有那条断言，或者有但隔了几跳（变量套变量、helper 包一层）。
上一轮只把「一层别名」接进尺子，更深的那种写成了句子却没量 ⇒ 本轮先把它量成条数，
再决定 pin 数能不能去掉「下限」两个字。逐键植入实测（S2）是下一支仪器的事。

判据（跑前写死，红了只改取数、不改判据）：
  D0 复用轮 271 的取键路径（`violations()` 键集，谓词集限定在模块级定义名里），
     并把**两份尺子在共享面上的读数逐值对账**：本轮重算的 键名面／谓词面／别名面 每键条数
     必须与 `输出/_scratch/r271_rule_assert_face.json` 完全相等 ⇒ 不等就是其中一把漂了，RC=2 两份一起作废
     （🔴 这条不许降级成申报：它正是 §0.10「同一把尺两处用会一起瞎」的解药）。
  D1 深链面：某个 `assert` 子树里出现的局部名字 X，沿「赋值右值叶子 ∪ 函数体内叶子」这张值流图走
     **恰好 ≥2 跳**（上限 DEPTH=3）才够到本键的谓词名 ⇒ 记一条深链命中（1 跳＝轮 271 的别名面，不许重复计）。
  D2 helper 面（🔴 分档对象要选对：断言现场本身不是包装器）：把测试文件里**自己定义的函数**分成四档，
     互斥且逐值相加＝该文件函数总数：
       E  入口（名字以 `test` 开头、或带 `fixture` 装饰）⇒ 它体内含键是**断言现场**，永不进 helper 任何一档；
       W1 隔层埋键：非入口、体内含本键的键名或谓词名、且**在别处被 `assert` 调用** ⇒ 证据藏在包装器后面；
       W2 中介调用：非入口、体内不含键却调用闸门函数（`violations`），且在 `assert` 里被调用
          ⇒ 键的归因仍在断言现场的下标上，轮 271 的键名面已经覆盖它（本轮只申报覆盖面，**不并进命中条数**）；
       W3 体内埋键但没有任何 `assert` 调用它（死代码或只被非断言代码调用）⇒ 单列，不算断言面。
     真代码里 W2 应当看得见（`tests2/test_dialogue_llm.py:2029` 的 `_shape_violations` 就是这一形），
     看不见就是这把尺瞎了 ⇒ 见 D3④。
  D3 五颗牙（合成样本只在内存 parse，盘上不落文件；深链全部走**同一个** dist_to()、
     helper 全部走**同一个** helpers_of()，不另写一份判法）：
     ① 两跳链 `p = mentor.axes_problems(x)` → `q = sorted(p)` → `assert q` ⇒ dist_to(q)=2 ⇒ 必须算深链；
     ② 一跳链 `p = mentor.axes_problems(x)` → `assert p` ⇒ dist_to(p)=1 ⇒ **不许**算深链（否则同一事实数两遍）；
     ③ helper 形状 `def _fires(): assert mentor.violations("x")["bad_axes"]` ＋另一处 `assert _fires()`
        ⇒ 定义 1 处、调用点 ≥1 处，两处都要报；
     ④ 🔴 **真代码正对照**（不靠合成样本自证）：拿盘上真实存在的 `tests2/test_dialogue_llm.py` 走同一个
        helpers_of()，`_shape_violations` 必须落进 W2 且调用点 ≥1；落不进＝尺子对真形状是瞎的 ⇒ RC=2；
     ⑤ 🔴 **三方向合成反例**（同一份内存源码里三种形状同时在，必须各归各档）：
        `def _w1(): return mentor.violations(x)["bad_axes"]`＋`assert _w1()` ⇒ 进 W1；
        `def _w2(x): return mentor.violations(x)`＋`assert _w2(t)["bad_axes"]` ⇒ 只进 W2、不许进 W1；
        `def test_e(): assert mentor.violations(x)["bad_axes"]` ⇒ 只进 E，永不在 W1/W2/W3
        （这正是 run1 犯的错：把入口当包装器 ⇒ 「调用点」这一维恒 0）。任一颗不咬 ⇒ RC=2。
  D4 只读自证：mentor.py＋A 族全部 .py＋docs 的 sha256 跑前跑后逐字相等；
     `输出/_scratch`＋`输出/_logs` 除 `r272_*` 前缀外零变动（例外按前缀申报，命中名单逐值打印）。

🔴 run1 的自错（本文件据此修改，判据本身一字未放宽）：D2 的候选集写成「本文件里定义的函数／类」，
   于是把 `test_*` 用例函数自己也收成了「helper」，而用例函数按定义不会被 assert 调用
   ⇒ 打印出「helper 定义 53 处／被 assert 调用点合计 0」，读起来像「A 族没有任何隔一层的形状」，
   实际量的是「有多少用例函数体内出现过这个键」。这是「分档对象选错」不是「阈值放宽」，
   修法是把入口/包装器拆开并补 D3④⑤ 两颗能咬真代码与三方向的牙（出处留 `输出/_logs/r272_s1_run1.log`）。
   另：一次性复测脚本 `输出/_scratch/r272_d2_remeasure.py` 自己另写了一份取键代码（只认 `v["k"]=` 赋值下标、
   漏了字典字面量那 6 个键）⇒ 键集 6≠12，它按预登记的「与轮 271 存档对账」把**那次复测判作废**
   （`输出/_logs/r272_d2_remeasure.log`）——教训是复测要复用现役仪器的取数路径，不另起一把新尺。

RC 语义：0 读数成立／2 D0 对账不上、五颗牙任一不咬、只读自证不过／3 A 族 <10 份或键集 <3
   （🔴 候选池为 0 **不**判 RC=3 也不判红：它是要逐字申报成「本轮这把尺没看着这种形状」的事实，见 D1 申报行）。

天花板（写死）：① 值流图只走「赋值右值里的名字叶子」与「函数体里的名字叶子」两种边 ⇒ 分支里同名变量绑两种东西会
  **放大**可达集，深链条数只能读成**上界**；② 跳数上限写死 3 ⇒ 4 跳以上看不见（申报这个数，不许读成「没有」）；
  ③ 不解析 `globals()/setattr/*/exec` 与装饰器改写的签名，这类间接本轮量不到；④ ast 级阅读、不真跑
  （真跑＝下一支植入仪器）；⑤ 键集与规则名都会漂，分母只在本轮有效；⑥ **线上仍未测**（云自轮 248 连不上）。
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import pathlib
import sys
from collections import defaultdict

ROOT = pathlib.Path("E:/AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
MENTOR = REPO / "companion" / "conversation" / "mentor.py"
DOCS = REPO / "docs"
SCR = ROOT / "输出" / "_scratch"
LOGS = ROOT / "输出" / "_logs"
PREV = SCR / "r271_rule_assert_face.json"
OUT = SCR / "r272_deep_shape.json"
DEPTH = 3
BUILTIN_NOISE = {"assert", "in", "is", "not", "and", "or", "if", "else", "True", "False", "None"}
MENTOR_WORDS = {"violations", "repair", "strip_chain"}
GATENAMES = {"violations"}
FAIL, NOTE = [], []


def chk(name, ok, detail=""):
    print(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""), flush=True)
    if not ok:
        FAIL.append(name)


def txt(p):
    return p.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def leaves(node):
    """一个子树里出现的「名字叶子」：Name.id ∪ Attribute.attr（obj.attr 只看 attr——谓词都挂在 mentor. 上）。"""
    got = set()
    for c in ast.walk(node):
        if isinstance(c, ast.Name) and c.id not in BUILTIN_NOISE:
            got.add(c.id)
        elif isinstance(c, ast.Attribute) and c.attr not in BUILTIN_NOISE:
            got.add(c.attr)
    return got


def dist_to(binds, start, targets, limit):
    """值流图上 start 到 targets 的最短跳数；够不到返回 None。三颗牙与 D1 共用这一个函数。"""
    if start in targets:
        return 0
    seen, frontier, d = {start}, {start}, 0
    while frontier and d < limit:
        nxt = set()
        for y in frontier:
            for z in binds.get(y, set()):
                if z in seen:
                    continue
                if z in targets:
                    return d + 1
                seen.add(z)
                nxt.add(z)
        frontier = nxt
        d += 1
    return None


before_out = {str(p): sha(p) for d in (SCR, LOGS) if d.exists() for p in sorted(d.rglob("*")) if p.is_file()}

# ---------------- D0 取键路径（与轮 271 同一条） ----------------
msrc = txt(MENTOR)
mtree = ast.parse(msrc)
MODNAMES = set()
for n in mtree.body:
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        MODNAMES.add(n.name)
    elif isinstance(n, ast.Assign):
        MODNAMES |= {t.id for t in n.targets if isinstance(t, ast.Name)}
    elif isinstance(n, ast.ImportFrom):
        MODNAMES |= {(a.asname or a.name) for a in n.names}
for n in ast.walk(mtree):
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
            and isinstance(n.func.value, ast.Name) and n.func.value.id in MODNAMES:
        MODNAMES.add(n.func.attr)


def sub_key(t):
    s = t.slice
    if type(s).__name__ == "Index":
        s = s.value
    return s.value if isinstance(s, ast.Constant) and isinstance(s.value, str) else None


V = next(n for n in ast.walk(mtree) if isinstance(n, ast.FunctionDef) and n.name == "violations")


def collect(vnode):
    """键 → 该键判定式里调到的「模块级定义名」集合（一层局部展开只认「右值本身是调用」）。"""
    local_call = {}
    for n in ast.walk(vnode):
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
    got = {}
    for n in ast.walk(vnode):
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Subscript):
            kk = sub_key(n.targets[0])
            if kk is not None:
                got.setdefault(kk, set()).update(preds(n.value))
        elif isinstance(n, ast.Dict):
            for k, val in zip(n.keys, n.values):
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    got.setdefault(k.value, set()).update(preds(val))
    return got


rules = collect(V)
KEYS = sorted(rules)
chk("D0 键集现读 ≥3（走轮 271 同一条取键路径）", len(KEYS) >= 3, "键 %d 个" % len(KEYS))

A = sorted(p for d in ("tests", "tests2") for p in (REPO / d).rglob("*.py") if p.is_file())
bad, trees = [], {}
for p in A:
    t = txt(p)
    try:
        trees[str(p.relative_to(REPO))] = (ast.parse(t), t.split("\n"))
    except SyntaxError as e:
        bad.append("%s：%s" % (p.name, e))
chk("D0 A 族逐份 ast.parse 通过（红必须逐份点名）", not bad, "份数 %d｜红 %s" % (len(A), bad or "无"))

DOCM = sorted(DOCS.glob("*.md")) + [REPO / "README.md"]
watch = [MENTOR] + A + DOCM
before = {p: sha(p) for p in watch}

# ---------------- D2 的分档器：真文件与植入样本走同一条路 ----------------
def is_entry(n):
    if n.name.startswith("test"):
        return True
    for d in n.decorator_list:
        t = d.func if isinstance(d, ast.Call) else d
        if (isinstance(t, ast.Attribute) and t.attr == "fixture") or \
           (isinstance(t, ast.Name) and t.id == "fixture"):
            return True
    return False


def helpers_of(tree, keys, rules):
    """一份 AST → E／W1／W2／W3／OTHER 五档（互斥且相加＝函数总数，由调用方断言）。"""
    funcs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    asserts = [n for n in ast.walk(tree) if isinstance(n, ast.Assert)]
    sites = defaultdict(set)
    for a in asserts:
        for c in ast.walk(a):
            if isinstance(c, ast.Call):
                nm = c.func.id if isinstance(c.func, ast.Name) else (
                    c.func.attr if isinstance(c.func, ast.Attribute) else None)
                if nm:
                    sites[nm].add(a.lineno)
    bucket = {"E": [], "W1": [], "W2": [], "W3": [], "OTHER": []}
    for n in funcs:
        body = ast.Module(body=n.body, type_ignores=[])
        strs = {c.value for c in ast.walk(body) if isinstance(c, ast.Constant) and isinstance(c.value, str)}
        names = {c.id for c in ast.walk(body) if isinstance(c, ast.Name)}
        attrs = {c.attr for c in ast.walk(body) if isinstance(c, ast.Attribute)}
        hitk = tuple(sorted(k for k in keys
                            if k in strs or (names & rules.get(k, set())) or (attrs & rules.get(k, set()))))
        cs = tuple(sorted(sites.get(n.name, set())))
        gate = bool(names & GATENAMES or attrs & GATENAMES)
        rec = (n.lineno, n.name, hitk, cs)
        if is_entry(n):
            bucket["E"].append(rec)
        elif hitk and cs:
            bucket["W1"].append(rec)
        elif hitk:
            bucket["W3"].append(rec)
        elif gate and cs:
            bucket["W2"].append(rec)
        else:
            bucket["OTHER"].append(rec)
    bucket["funcs"] = len(funcs)
    return bucket


# ---------------- D1/D2 遍历 A 族 ----------------
kf_all, pf_all, af_all = {k: set() for k in KEYS}, {k: set() for k in KEYS}, {k: set() for k in KEYS}
DEEP = []
W1H, W2H, W3H, ENTH = [], [], [], defaultdict(list)
PART, PART_BAD = {}, []
TOTAL_FUNCS = 0
for p in A:
    rel = str(p.relative_to(REPO))
    tree = trees[rel][0]
    parent = {}
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for c in ast.walk(n):
                parent.setdefault(id(c), n.name)
    binds = defaultdict(set)
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Name):
                    binds[t.id] |= leaves(n.value)
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.value is not None:
            binds[n.target.id] |= leaves(n.value)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            binds[n.name] |= leaves(n)
    asserts = [n for n in ast.walk(tree) if isinstance(n, ast.Assert)]
    for a in asserts:
        fn = parent.get(id(a), "<模块级>")
        for k in KEYS:
            for c in ast.walk(a):
                if isinstance(c, ast.Constant) and c.value == k:
                    kf_all[k].add((rel, c.lineno, fn))
                elif isinstance(c, ast.Name) and c.id in rules[k]:
                    pf_all[k].add((rel, c.lineno, fn))
                elif isinstance(c, ast.Attribute) and c.attr in rules[k]:
                    pf_all[k].add((rel, c.lineno, fn))
                elif isinstance(c, ast.Name) and c.id not in rules[k] and dist_to(binds, c.id, rules[k], 1) == 1:
                    af_all[k].add((rel, c.lineno, fn))
        for x in sorted({c.id for c in ast.walk(a) if isinstance(c, ast.Name)}):
            for k in KEYS:
                d = dist_to(binds, x, rules[k], DEPTH)
                if d is not None and d >= 2:
                    DEEP.append((k, rel, a.lineno, parent.get(id(a), "<模块级>"), x, d,
                                 "+".join(sorted(binds.get(x, set()) & rules[k]) or ["<经中间变量>"])))
    H = helpers_of(tree, KEYS, rules)
    cnt = {b: len(H[b]) for b in ("E", "W1", "W2", "W3", "OTHER")}
    PART[rel] = cnt
    TOTAL_FUNCS += H["funcs"]
    if sum(cnt.values()) != H["funcs"]:
        PART_BAD.append((rel, cnt, H["funcs"]))
    for k in KEYS:
        for rec in H["W1"]:
            if k in rec[2]:
                W1H.append((k, rel, rec[0], rec[1], rec[3]))
        for rec in H["W3"]:
            if k in rec[2]:
                W3H.append((k, rel, rec[0], rec[1]))
        for rec in H["E"]:
            if k in rec[2]:
                ENTH[k].append((rel, rec[0], rec[1]))
    for rec in H["W2"]:
        W2H.append((rel, rec[0], rec[1], rec[3]))

# ---------------- D0 与轮 271 逐值对账 ----------------
prev = json.loads(PREV.read_text(encoding="utf-8"))
mine = {k: [len(kf_all[k]), len(pf_all[k]), len(af_all[k])] for k in KEYS}
theirs = {k: [len(prev["keyface"][k]), len(prev["predface"][k]), len(prev["aliasface"][k])] for k in KEYS}
diff = {k: (mine[k], theirs[k]) for k in KEYS if mine[k] != theirs[k]}
chk("D0 两份尺子在共享面（键名／谓词／别名）上逐值相等", not diff,
    "对账不过 %s" % (list(diff.items())[:3] or "无"))

# ---------------- D3 三颗牙：全部走同一个 dist_to ----------------
SAMPLE = '''
import mentor
def t_two_hop(x):
    p = mentor.axes_problems(x)
    q = sorted(p)
    assert q
def t_one_hop(x):
    p = mentor.axes_problems(x)
    assert p
def _fires():
    assert mentor.violations("x")["bad_axes"]
def t_uses_helper():
    assert _fires()
'''
stree = ast.parse(SAMPLE)
sb = defaultdict(set)
for n in ast.walk(stree):
    if isinstance(n, ast.Assign):
        for t in n.targets:
            if isinstance(t, ast.Name):
                sb[t.id] |= leaves(n.value)
    elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
        sb[n.name] |= leaves(n)
AAXB = rules.get("bad_axes", set())
d_q = dist_to(sb, "q", AAXB, DEPTH)
d_p = dist_to(sb, "p", AAXB, DEPTH)
chk("D3① 两跳链必须算深链（q→p→axes_problems）", d_q is not None and d_q >= 2, "dist_to(q)=%s" % d_q)
chk("D3② 一跳链不许算深链（它是别名面，重复计＝同一事实数两遍）",
    d_p is not None and d_p == 1, "dist_to(p)=%s（要求恰好 1）" % d_p)
hdef = [m for m in ast.walk(stree) if isinstance(m, ast.FunctionDef) and m.name == "_fires"]
hsites = [m.lineno for m in ast.walk(stree) if isinstance(m, ast.Assert)
          and any(isinstance(z, ast.Call) and isinstance(z.func, ast.Name) and z.func.id == "_fires"
                  for z in ast.walk(m))]
chk("D3③ helper 形状：定义体内含键名、且在别处被 assert 调用 ⇒ 两处都要报",
    len(hdef) == 1 and "bad_axes" in {c.value for c in ast.walk(hdef[0]) if isinstance(c, ast.Constant)}
    and len(hsites) >= 1, "定义 %d 处｜调用点 %s" % (len(hdef), hsites))

# ---------------- D3④ 真代码正对照（不靠合成样本自证） ----------------
REALF = [k for k in trees if k.replace("\\", "/").endswith("tests2/test_dialogue_llm.py")]
chk("D3④ 前置：那份真文件在 A 族里（不在＝候选集漂了）", len(REALF) == 1, "命中 %s" % (REALF or "无"))
shape_w2, shape_w1 = [], []
if len(REALF) == 1:
    Hr = helpers_of(trees[REALF[0]][0], KEYS, rules)
    shape_w2 = [r for r in Hr["W2"] if r[1] == "_shape_violations"]
    shape_w1 = [r for r in Hr["W1"] if r[1] == "_shape_violations"]
    chk("D3④ 真代码正对照：盘上的 `_shape_violations` 必须落进 W2 且调用点 ≥1（落不进＝这把尺对真形状是瞎的）",
        len(shape_w2) == 1 and len(shape_w2[0][3]) >= 1,
        "W2 命中 %d 条｜调用点 %s" % (len(shape_w2), list(shape_w2[0][3]) if shape_w2 else "无"))
    chk("D3④b 同一条真 helper 不许被算进 W1（它体内没有键名 ⇒ 归因仍在断言现场的下标上）",
        not shape_w1, "W1 里出现 %d 条" % len(shape_w1))

# ---------------- D3⑤ 三方向植入反例（同一段内存源码，三种形状必须各归各档） ----------------
PLANT2 = '''
import mentor
def _w1(x):
    return mentor.violations(x)["bad_axes"]
def _w2(x):
    return mentor.violations(x)
def _w3(x):
    return mentor.violations(x)["no_citation"]
def test_e(x):
    assert mentor.violations(x)["over_shape"]
def test_use(x, y):
    assert _w1(x)
    assert _w2(y)["bad_axes"]
'''
Hp = helpers_of(ast.parse(PLANT2), KEYS, rules)
nm = lambda b: sorted(r[1] for r in Hp[b])
chk("D3⑤a 植入：体内埋键＋被 assert 调用 ⇒ 必须落 W1", nm("W1") == ["_w1"], "W1 %s" % nm("W1"))
chk("D3⑤b 植入：体内无键、调闸门、被 assert 调用 ⇒ 只进 W2 不进 W1",
    nm("W2") == ["_w2"] and "_w2" not in nm("W1"), "W2 %s｜W1 %s" % (nm("W2"), nm("W1")))
chk("D3⑤c 植入：体内埋键但没有任何 assert 调用它 ⇒ 落 W3、不算断言面", nm("W3") == ["_w3"], "W3 %s" % nm("W3"))
chk("D3⑤d 植入：test_* 只进 E，永不出现在 W1/W2/W3（run1 犯的正是这一格）",
    nm("E") == ["test_e", "test_use"]
    and not ({"test_e", "test_use"} & set(nm("W1") + nm("W2") + nm("W3"))),
    "E %s" % nm("E"))
chk("D3⑤e 植入：五档互斥且逐值相加＝函数总数",
    sum(len(Hp[b]) for b in ("E", "W1", "W2", "W3", "OTHER")) == Hp["funcs"],
    "相加 %d｜函数 %d" % (sum(len(Hp[b]) for b in ("E", "W1", "W2", "W3", "OTHER")), Hp["funcs"]))
chk("D2 分档自证：真文件里每份都满足「五档相加＝函数总数」", not PART_BAD,
    "份数 %d｜红 %s" % (len(PART), PART_BAD[:3] or "无"))

# ---------------- 读数 ----------------
deep_by_key = defaultdict(list)
for r in DEEP:
    deep_by_key[r[0]].append(r)
w1_by_key, w3_by_key = defaultdict(list), defaultdict(list)
for r in W1H:
    w1_by_key[r[0]].append(r)
for r in W3H:
    w3_by_key[r[0]].append(r)
TOT = {b: sum(PART[rel][b] for rel in PART) for b in ("E", "W1", "W2", "W3", "OTHER")}
print("D1 深链命中 %d 处（跳数上限 %d）｜D2 分档：入口 %d／W1 隔层埋键 %d／W2 中介调用 %d／W3 埋键无调用 %d／其它 %d（函数总数 %d）"
      % (len(DEEP), DEPTH, TOT["E"], TOT["W1"], TOT["W2"], TOT["W3"], TOT["OTHER"], TOTAL_FUNCS), flush=True)
for k in KEYS:
    print("   %-17s 键名 %2d／谓词 %2d／别名 %2d｜深链 %2d｜W1 %2d（调用点 %d）｜W3 %2d｜入口体内含键 %2d"
          % (k, len(kf_all[k]), len(pf_all[k]), len(af_all[k]), len(deep_by_key[k]),
             len(w1_by_key[k]), sum(len(r[4]) for r in w1_by_key[k]), len(w3_by_key[k]),
             len(ENTH[k])), flush=True)
for r in DEEP[:40]:
    print("   深链：%s ← %s:%s 变量 %s（%d 跳）经 %s" % (r[0], r[1], r[2], r[4], r[5], r[6]), flush=True)
for r in W1H[:40]:
    print("   W1 隔层埋键：%s ← %s:%s 函数 %s｜assert 调用行 %s" % (r[0], r[1], r[2], r[3], list(r[4])), flush=True)
for r in W3H[:40]:
    print("   W3 埋键无调用：%s ← %s:%s 函数 %s" % (r[0], r[1], r[2], r[3]), flush=True)
for r in W2H[:40]:
    print("   W2 中介调用：%s:%s 函数 %s｜assert 调用行 %s（键的归因仍在断言现场，不并进命中条数）"
          % (r[0], r[1], r[2], list(r[3])), flush=True)
NOTE.append("D0 对账逐值：本轮重算 键名 %d／谓词 %d／别名 %d ↔ 轮 271 存档 %d／%d／%d"
            % (sum(len(v) for v in kf_all.values()), sum(len(v) for v in pf_all.values()),
               sum(len(v) for v in af_all.values()),
               sum(len(prev["keyface"][k]) for k in prev["keys"]),
               sum(len(prev["predface"][k]) for k in prev["keys"]),
               sum(len(prev["aliasface"][k]) for k in prev["keys"])))
NOTE.append("D1 候选池申报：深链 %d 处、涉及键 %s（池为 0 只能读成「本轮这把尺没看着这种形状」，"
            "不许读成「不存在」——跳数上限 %d、边只认赋值右值与函数体叶子）"
            % (len(DEEP), sorted({r[0] for r in DEEP}) or "无", DEPTH))
NOTE.append("D2 分档申报（run1 那一格已修）：入口 %d／W1 隔层埋键 %d（涉及键 %s）／W2 中介调用 %d（真代码里的 `_shape_violations` 在这一档）"
            "／W3 埋键无调用 %d／其它 %d；W2 的调用点**没有**并进任何命中条数，只作覆盖面事实"
            % (TOT["E"], TOT["W1"], sorted({r[0] for r in W1H}) or "无", TOT["W2"], TOT["W3"], TOT["OTHER"]))
NOTE.append("D2 口径差申报：run1 报的「helper 定义 53 处／调用点 0」是把 test_* 入口当成了包装器，"
            "该读数作废、由本行五档取代（判据未放宽，改的是分档对象）")
after_out = {str(p): sha(p) for d in (SCR, LOGS) if d.exists() for p in sorted(d.rglob("*")) if p.is_file()}
diff2 = sorted(k for k in set(before_out) | set(after_out)
               if before_out.get(k) != after_out.get(k) and not os.path.basename(k).startswith("r272_"))
chk("D4 只读自证：mentor.py＋A 族全部 .py＋docs 的 sha256 跑前跑后逐字相等",
    all(sha(p) == before[p] for p in watch), "不一致 %s" % [p.name for p in watch if sha(p) != before[p]])
chk("D4b 输出目录零变动（唯一例外＝本轮 r272_* 前缀，按前缀申报）", not diff2, "变动 %s" % (diff2[:4] or "无"))
NOTE.append("D4b 例外名单实际命中：%s" % sorted(os.path.basename(k) for k in set(after_out) - set(before_out)
                                                if os.path.basename(k).startswith("r272_")))

RC = 3 if (len(KEYS) < 3 or len(A) < 10) else (2 if FAIL else 0)
OUT.write_text(json.dumps({"keys": KEYS, "depth_limit": DEPTH, "a_files": len(A),
                           "faces": mine, "prev_faces": theirs, "face_diff": diff,
                           "deep": [list(r) for r in DEEP],
                           "w1": [list(r) for r in W1H], "w3": [list(r) for r in W3H],
                           "w2": [list(r) for r in W2H],
                           "entry_hits": {k: [list(x) for x in ENTH[k]] for k in KEYS},
                           "partition": PART, "partition_bad": PART_BAD, "total_funcs": TOTAL_FUNCS,
                           "teeth": {"dist_q": d_q, "dist_p": d_p, "helper_defs": len(hdef),
                                     "helper_sites": hsites,
                                     "real_w2_sites": list(shape_w2[0][3]) if shape_w2 else [],
                                     "real_in_w1": len(shape_w1),
                                     "planted": {b: [r[1] for r in Hp[b]] for b in ("E", "W1", "W2", "W3", "OTHER")}},
                           "notes": NOTE}, ensure_ascii=False, indent=1), encoding="utf-8")
print("申报：" + chr(10) + chr(10).join(NOTE), flush=True)
print("读数落 %s" % OUT, flush=True)
print("判读：DEEP_RC=%d（%s）" % (RC, {0: "读数成立", 2: "对账／牙／只读自证不过",
      3: "键集或 A 族太小，这份普查不充当读数"}[RC]), flush=True)
sys.exit(RC)
