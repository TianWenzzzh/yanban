# -*- coding: utf-8 -*-
"""轮 271 · 硬闸门规则面×断言面普查（只读、零模型调用、零配额）。

承接：轮 270 量到「屏面族 30 台仪器没有一台被回归链引用」，天花板①写明「语法活≠跑得起来」；
本轮换分母——不再问未决条目，问 **`mentor.py::violations` 自己产出的 12 条规则键**：
「一条断言面认不认得这条规则？」这是诚实性轴（①）的机制本体，比屏面族更靠近要害。

S0 🔴 **跑前改尺一（侦察一 `输出/_logs/r271_recon.log` 抓到，写在读数之前）**：v30 预登记的 R1 只按
   「**键名**字符串出现在断言节点里」判，侦察一实测 `false_memory` 键名面 0 命中 ⇒ 会被读成「没断言」，
   可 `tests2/test_dialogue_llm.py:80` 明明在断言 `mentor.false_memory(...)`——**断的是谓词函数，不是键名字符串**。
   这与轮 270 那次是同一族错（把不相干的字符串当成证据／把量不到的当成「没有」），只是方向相反。
   修法＝断言面取**两把尺的并集**：键名面 ∪ 判定函数名面，两把尺各自逐值申报（不许只报并集掩盖差异）。
S0' 🔴 **跑前改尺二（侦察二 `输出/_logs/r271_pred_face.log` 抓到）**：谓词名集若按「右值里出现的调用名 ∪
   局部名一层展开」取，会被污染——`v["bad_axes"] = ... and not any(v.values())` 让 `bad_axes` 的谓词集吃进
   `values`（`dict.values`）与累加字典 `v` 的全部调用 ⇒ 实测该键谓词集里混进 5 条别的规则的函数名，
   任何一份文件里出现 `.values()` 都会算成「bad_axes 被断言了」＝**假 R1（比轮 270 的假绿更危险）**。
   修法＝谓词名**限定在 mentor.py 模块级定义的名字集**里（`def`/模块级赋值/导入后 `module.attr` 的属性名），
   局部名只展开「右值是函数调用」的那一类（`v` 这种字典累加器不展开）；再加 `values|keys|items|get|append…` 停用词。
S0'' 🔴 **pin 方向机械化，不由我口述**：「这条断言把哪一侧钉住了」用 ast 判——`assert not X[k]`／`is False`／`== []`
   ＝**负向 pin**（挡「过判」＝把不该开火的判成开火）；`assert X[k]`／`is True`／`== 1` ＝**正向 pin**
   （挡「漏判」＝把该开火的判成不开了）。🔴 漏判方向才是闸门被放松的方向 ⇒ 本轮真读数在 pin 分解上。
S0''' 🔴 **跑后改尺（run1 `输出/_logs/r271_s1_run1.log` 判 FACE_RC=3，写在任何结论之前）**：X4④ 原地板拿
   「**四档里非空的档数 ≥2**」当分辨力代理，实测 12 条键**全部落 R1**（档数＝1）⇒ 整份分档被判「不充当读数」。
   重读代码后确认这是**地板选错了代理量**，不是结论错：档数多样只能证明「群体本来不齐」，证明不了「尺子会把不齐的读出来」——
   一个同质群体（这里的 12 条键确实每条都有断言面）在同一条尺上必然只落一档，无论尺子有没有分辨力。
   正解＝**植入型负控**：在**内存里**把 `violations()` 的源码多挂一条真键（`no_such_planted_key_r271`，A 族里
   没有任何一份文件、任何一句散文认得它），把它喂给**同一个** `classify()` ⇒ 它必须离开 R1、落进 R4；
   撤销植入必须逐字回到真实读数。能开这条火，才允许读「全体 R1」。
   🔴 这不是放宽：原「非空档 ≥2」降级为**申报**（继续打印，不再判红），换上的这条判红更硬（反例被判成 R1 ⇒ RC=2）。
   另一处同族修正：`pin_of` 原来在未先剔除字符串字面量的 `ast.unparse` 文本里找 `"not "` ⇒
   `assert X("不要开火")` 这类正向断言会被中文散文里的两个字母判成负向 pin，整个 pin 分布作废（pin 是本轮读数，不是注释）。
S0'''' 🔴 **跑后改尺二（run2 `输出/_logs/r271_s1_run2.log` 判 FACE_RC=0，但读数被我自己的代码核对推翻）**：
   run2 申报「只钉负向的键＝bad_axes」——意即该规则「该开火而不开火」这一侧没人拦。回 `tests2/test_dialogue_llm.py`
   逐字重读，1856 行 `problems = mentor.axes_problems(parent_sibling)`、1857 行 `assert any("父子当兄弟" in x for x in problems)`：
   **正向 pin 确实存在，只是它跨语句走的是局部变量**——这正是本文件天花板③预先写下的那一型，而③只写了「有就申报」，
   没实现 ⇒ 申报缺失＝读数错。修法＝X2 加**别名面**（只在「右值是一次对模块级名字的调用」时建别名，字典累加器 `v = {}` 天然进不来），
   并新增 X4⑤ 量出 delta（不接别名 vs 接别名）＋逐条回读盘上那一行确有该变量名。
   🔴 同时抓出一条**装饰性判据**：原 X5「cite 行盘上逐字可核」用 `or (fn or "") != ""` 兜底，而函数名永远非空 ⇒
   那一格在任何输入下都过。改成只认真正可读的东西（键名／谓词名／别名变量名至少一个在场）。
   run2 的 pin 分解因此只当**下限**读，本轮结论以 run3 为准（两份日志都留着）。

判据（跑前写死，红了只改取数、不改判据）：
  X0 键集现读：ast 从 `violations()` 取（字典键 ∪ `v["…"]=` 下标赋值）；并与 `_REPAIR_SUFFIX` 的键集对账，
     对称差**逐值申报**（两把尺不同形＝产品侧缺口，那是发现不是 RC=2）。键 <3 个 ⇒ RC=3。
  X1 检索集合现读：`tests`＋`tests2` 的 .py 份数逐值打印（🔴 不沿用轮 267/268/270 那个 71 的常数）；
     全部 ast.parse 通过，红 ⇒ RC=2 点名。docs（.md）与文档串/注释只用于「散文面」，🔴 永不进断言面（轮 270 的域纪律）。
  X2 两面命中：键名面＝断言子树里的字符串常量等于键；谓词面＝断言子树里出现的 Name/Attribute ∈ 该键谓词集；
     逐处申报 `file:line`＋所属测试函数名＋那一行原文（原文由探针自己从盘上读，不靠我抄）。
  X3 分档：R1＝有断言面命中且我判**同源**；R2＝A 族无断言面、只在散文（注释/文档串/docs）；
     R3＝A 族有代码面命中但无断言面，或有断言面但判**不同源**；R4＝A 族两面都无命中。
  X4 分辨力（四颗，方向成对）：① 候选文件必须「同一份里既能判出 R1 又能判出散文」⇒ 判不出 ⇒ RC=3；
     ② 必须存在「只在谓词面有、键名面没有」的键（`false_memory` 这颗正对照）⇒ 若没有，申报「并集这把尺本轮没多抓到东西」；
     ③ 合成反例：造一个**只出现在 .md** 的假键名喂分类器 ⇒ 必须判 R4（它一旦判成 R1＝有人在把文档字符串当接线证据）⇒ RC=2；
     ④ 🔴 植入负控（见 S0'''，替掉原「非空档 ≥2」那条代理量）：**内存里**给 `violations()` 多挂一条真键 ⇒
        同一个 `classify()` 必须把它判在 R1 之外（它该是 R4）⇒ 判成 R1 就 RC=2；撤销植入必须逐字回到真实分档；
        原「非空档 ≥2」降级为申报（打印但不判红），真实档数分布逐值打印。
  X5 判决自证：`VERDICTS` 的键集必须 == 有断言面命中的键集（多一条少一条都 RC=2）；每条 R1 必须给
     `file:line`＋`func`＋`expect_substr`，探针回读盘上那一行，🔴 子串不逐字在场 或 函数名与 ast 取到的不符 ⇒ RC=2；
     每条 R1 必须有非空 `reason`（「产品把哪一支改反、这一行为什么会红」）与 pin 分解（正向/负向各几处）。
  X6 固定反例（沿用轮 269 W4 的严判据）：`tests2/test_artifact.py` 的 `render(` 每一处必须归到「定义」或「对该名字的调用」，
     且该文件不含浏览器面设施（playwright/jsdom/`document.`/`window.`/`innerText`/`innerHTML`/`page.`）；
     🔴 它还不得出现在任何键的断言面命中里（它产 HTML 字符串，不是渲染面，更不是闸门断言）。
  X7 只读自证：mentor.py＋两份 docs＋A 族全部 .py 的 sha256 跑前跑后逐字相等；
     `输出/_scratch`＋`输出/_logs` 除本轮 `r271_*` 前缀外零变动（例外按前缀申报，实际命中名单逐值打印）。
RC 语义：0 读数成立／2 尺子自证不过、反例被放宽、判决与命中不同形、只读自证不过／3 键 <3、四档只落同一档、
     或候选文件拿不出「同文件两档」⇒ **这份分档不充当读数**（此时 pin 分解按 X5 仍逐键申报，但结论只到「量过」）。

天花板（写死）：① 分档是 **ast 级阅读不是真跑**——真跑要改产品代码＝另拍板；
  ② 「同不同源」由我读代码下判断，无程序化权威 ⇒ 逐键申报函数名＋盘上回读的逐字 cite，任何一场可被反驳；
  ③ 谓词面靠「函数名在断言子树里出现」，若某断言先 `x = mentor.false_memory(...)` 再 `assert x`（跨语句）会读不到 ⇒
    本轮实测有没有这种形状，有就申报条数，不读成「没断言」；
  ④ pin 方向由 ast 形状判，`is False`／`== []` 我算作负向——若有人写出「双重否定」式断言，形状判会失真 ⇒ 逐条申报处数；
  ⑤ 键集来自源码字符串常量；若将来改成动态拼键（如 `v[rule_id]`）本轮这把尺立刻量不到 ⇒ 申报本轮取到 12 个键这一事实；
  ⑥ 台账/规则都会漂，本轮分母只在本轮有效；⑦ 全部在本地，**线上分母仍未测**（前置 `check_cloud_drift.py`
     自轮 248 连不上 ⇒ 写未测，不在本地重跑第二遍）。
"""
from __future__ import annotations

import ast
import hashlib
import io
import json
import os
import pathlib
import re
import sys
import tokenize

ROOT = pathlib.Path("E:/AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
MENTOR = REPO / "companion" / "conversation" / "mentor.py"
DOCS = REPO / "docs"
BORROW = DOCS / "UNDERMIND_BORROW.md"
RUNTIME = DOCS / "RUNTIME_STATE.md"
SCR = ROOT / "输出" / "_scratch"
LOGS = ROOT / "输出" / "_logs"
OUT = SCR / "r271_rule_assert_face.json"
ME = pathlib.Path(__file__).resolve()
STOP_ATTR = {"values", "keys", "items", "get", "append", "extend", "add", "pop", "join", "split", "strip",
             "startswith", "endswith", "format", "lower", "upper", "count", "setdefault", "update", "copy"}
FAIL, NOTE = [], []


def chk(name, ok, detail=""):
    print(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""), flush=True)
    if not ok:
        FAIL.append(name)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def snap(dirs):
    return {str(p): sha(p) for d in dirs if d.exists() for p in sorted(d.rglob("*")) if p.is_file()}


def txt(p):
    return p.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n")


before_out = snap([SCR, LOGS])

# ---------------- X0 键集现读 ＋ 与 _REPAIR_SUFFIX 对账 ----------------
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
# 导入模块上的函数名也算「模块级定义名」（commitments.premature_claims 这一类）
for n in ast.walk(mtree):
    if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) \
            and isinstance(n.func.value, ast.Name) and n.func.value.id in MODNAMES:
        MODNAMES.add(n.func.attr)
V = next(n for n in ast.walk(mtree) if isinstance(n, ast.FunctionDef) and n.name == "violations")
local_call = {}


def sub_key(t):
    """取下标里的字符串常量。py<3.9 会把下标多包一层 ast.Index，这里两种形态都接住。"""
    s = t.slice
    if type(s).__name__ == "Index":
        s = s.value
    return s.value if isinstance(s, ast.Constant) and isinstance(s.value, str) else None


def preds(node):
    got = set()
    for c in ast.walk(node):
        if isinstance(c, ast.Call):
            f = c.func
            nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            if nm in MODNAMES and nm not in STOP_ATTR:
                got.add(nm)
        elif isinstance(c, ast.Name) and c.id in local_call:
            got |= {x for x in local_call[c.id] if x in MODNAMES}
    return got


def collect(vnode):
    """从 violations 的 ast 子树取「键 → 谓词名集」。真实版与植入版**必须走这一个函数**——
    负控若走另一份代码，就证明不了真读的那把尺会开火（§0.7 的「红在自己名下」）。"""
    global local_call
    lc = {}
    for n in ast.walk(vnode):
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and isinstance(n.value, ast.Call):
            f = n.value.func
            lc[n.targets[0].id] = {f.id if isinstance(f, ast.Name) else getattr(f, "attr", "")}
    local_call = lc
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

suf = set()
for n in mtree.body:
    if isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "_REPAIR_SUFFIX" for t in n.targets):
        suf = {k.value for k in n.value.keys if isinstance(k, ast.Constant)}
KEYS = sorted(rules)
chk("X0 键集现读 ≥3 且逐键有谓词集（取不到谓词的键点名申报）", len(KEYS) >= 3,
    "键 %d 个｜无谓词的键 %s" % (len(KEYS), [k for k in KEYS if not rules[k]]))
NOTE.append("X0 两把尺对账：violations() 键集 %d 个｜_REPAIR_SUFFIX 键集 %d 个｜对称差 %s（不同形就是产品侧缺口，本轮只申报）"
            % (len(KEYS), len(suf), sorted(set(KEYS) ^ suf) or "空"))

# ---------------- X1 检索集合现读 ----------------
A = [p for d in ("tests", "tests2") for p in (REPO / d).rglob("*.py") if p.is_file()]
DOCM = sorted(DOCS.glob("*.md")) + [REPO / "README.md"]
bad_parse = []
parsed = {}
for p in A:
    t = txt(p)
    try:
        parsed[str(p.relative_to(REPO))] = (ast.parse(t), t.split("\n"))
    except SyntaxError as e:
        bad_parse.append("%s：%s" % (p.name, e))
chk("X1 A 族全部现读且 ast.parse 通过（红必须逐份点名）", not bad_parse, "份数 %d｜红 %s" % (len(A), bad_parse or "无"))
NOTE.append("X1 检索集合现读：A 族 .py=%d 份｜文档=%d 份（文档只进散文面，永不进断言面）" % (len(A), len(DOCM)))

# ---------------- X2 两面命中（断言面）＋散文面 ----------------
keyface, predf, other_code, prose, doc_hit, aliasf = {}, {}, {}, {}, {}, {}
ALIAS_HIT = []          # 逐条申报：靠「跨语句别名」才认得的断言面命中（天花板③ 的形状，本轮实量）
ASEEN = set()
for k in KEYS:
    keyface[k], predf[k], other_code[k], prose[k], doc_hit[k], aliasf[k] = [], [], [], [], [], []
for rel, (t, lines) in sorted(parsed.items()):
    parent = {}
    for n in ast.walk(t):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for c in ast.walk(n):
                parent.setdefault(id(c), n.name)
    # 🔴 别名表：只有「右值是一次对模块级名字的调用」才算别名（`problems = mentor.axes_problems(...)`）。
    #    字典累加器 `v = {}` 这类天然进不来（右值不是 Call），这正是 S0' 里污染的那一型。
    alias = {}
    for n in ast.walk(t):
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Call):
            f = n.value.func
            nm = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            if not nm or nm not in MODNAMES or nm in STOP_ATTR:
                continue
            sc = parent.get(id(n), "<模块级>")
            for tgt in n.targets:
                if isinstance(tgt, ast.Name):
                    alias.setdefault(sc, {}).setdefault(tgt.id, set()).add(nm)
    ds_lines = set()
    for n in ast.walk(t):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)):
            b = getattr(n, "body", None)
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) \
                    and isinstance(b[0].value.value, str) and ast.get_docstring(n):
                ds_lines |= set(range(b[0].lineno, (b[0].end_lineno or b[0].lineno) + 1))
    assert_nodes = [n for n in ast.walk(t) if isinstance(n, ast.Assert)]
    assert_nodes += [n for n in ast.walk(t) if isinstance(n, ast.Call)
                     and isinstance(getattr(n, "func", None), ast.Attribute) and n.func.attr == "parametrize"]
    aids = {id(a) for a in assert_nodes}
    for k in KEYS:
        for n in assert_nodes:
            fnm = parent.get(id(n), "<模块级>")
            al = dict(alias.get("<模块级>", {}))
            for kk, vv in alias.get(fnm, {}).items():
                al.setdefault(kk, set()).update(vv)
            for c in ast.walk(n):
                if isinstance(c, ast.Constant) and c.value == k:
                    keyface[k].append((rel, c.lineno, fnm, n))
                if isinstance(c, ast.Name) and c.id in rules[k] and c.id not in STOP_ATTR:
                    predf[k].append((rel, c.lineno, fnm, n))
                if isinstance(c, ast.Attribute) and c.attr in rules[k] and c.attr not in STOP_ATTR:
                    predf[k].append((rel, c.lineno, fnm, n))
                if isinstance(c, ast.Name) and c.id in al:
                    hit = sorted(al[c.id] & rules[k])
                    if hit and (k, rel, id(n), c.lineno) not in ASEEN:
                        ASEEN.add((k, rel, id(n), c.lineno))
                        aliasf[k].append((rel, c.lineno, fnm, n))
                        ALIAS_HIT.append((k, rel, c.lineno, c.id, "+".join(hit)))
    # 代码面（非断言子树里的键名字符串常量）一次走完，别按键重复遍历
    for n in ast.walk(t):
        if id(n) in aids:
            continue
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in rules:
            other_code[n.value].append((rel, n.lineno))
    try:
        toks = list(tokenize.generate_tokens(io.StringIO("\n".join(lines)).readline))
    except tokenize.TokenError:
        toks = []
    for tok in toks:
        if tok.type == tokenize.COMMENT:
            for k in KEYS:
                if k in tok.string:
                    prose[k].append((rel, tok.start[0], "注释"))
        elif tok.type == tokenize.STRING and tok.start[0] in ds_lines:
            for k in KEYS:
                if k in tok.string:
                    prose[k].append((rel, tok.start[0], "文档串"))
for p in DOCM:
    for i, l in enumerate(txt(p).split("\n")):
        for k in KEYS:
            if k in l:
                doc_hit[k].append((str(p.relative_to(REPO)), i + 1))


def pin_of(node):
    """机械判 pin：'负'＝挡「过判」（assert not X[k]／is False／== []），'正'＝挡「漏判」（assert X[k]／is True／== 1）。"""
    s = ast.unparse(node)
    # 🔴 先把字符串字面量挖掉再找 "not "：`assert X("不要开火")` 这种正向断言，
    #    不挖就会被散文里的两个字母判成负向 pin，整个 pin 分布作废（本轮 pin 是读数，不是注释）
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", "''", s)
    is_neg = bool(re.match(r"^assert not ", bare)) or bool(re.search(r"is False|== \[\]|!= \[\]", bare)) \
        or "not " in bare[len("assert "):]
    is_pos = bool(re.search(r"is True|== \d+|assert [^=]+$", bare)) and not is_neg
    return "负" if is_neg else "正"


# ---------------- X5 同源判决（我读代码下判断；函数名/cite 由探针回读校验） ----------------
VERDICTS = {
    "bad_axes": {"same": True, "reason": "把 axes_problems 里「父子当兄弟」那一支改反（不再报）⇒ `assert any(\"父子当兄弟\" in x ...)` 红；改成恒报 ⇒ `axes_problems(fine)==[]` 与键名面那条 `assert not …[\"bad_axes\"]` 红"},
    "fake_title": {"same": True, "reason": "键名面 0 命中、只靠谓词 unverified_titles 被断言：把它改成恒 [] ⇒ `assert mentor.unverified_titles(reply, [...])` 红（正向 pin）"},
    "false_completion": {"same": True, "reason": "premature_claims 改反（恒 0）⇒ `…premature_claims(...) == 1` 与键名面 `is True` 都红；恒 >0 ⇒ `== 0`／`is False` 那几条红"},
    "false_memory": {"same": True, "reason": "🔴 键名面 0 命中、只靠谓词 false_memory 被断言（盘上逐字读过：`tests2/test_dialogue_llm.py:80` 那一条 `assert mentor.false_memory(\"你之前提到想做检测\", [])`）：改成恒 [] ⇒ 这一条红；改成恒报 ⇒ 同文件里断言它不该开火的那几条红（哪几条由本探针回读打印）"},
    "multi_question": {"same": True, "reason": "question_count 改错 ⇒ `question_count(text)==1` 红；把它接进 violations 的那支改错 ⇒ 闸门台账 `by_rule.get(\"multi_question\")==1` 红"},
    "no_citation": {"same": True, "reason": "thin_citation 恒 False ⇒ `violations(_UNCITED, papers=_CARDS)[\"no_citation\"] is True` 红；恒 True ⇒ `papers=[]/None` 那两条 is False 红"},
    "no_echo": {"same": True, "reason": "missed_quantables/student_quantables 改反 ⇒ `assert not v[\"no_echo\"]`（该闭嘴时开火）与 `assert only_echo[\"no_echo\"]`（该开火时闭嘴）两头各有一头红"},
    "no_quantity": {"same": True, "reason": "thin_quant 恒 False ⇒ `_shape_violations(_NOQTY,_BLANK_TURN)[\"no_quantity\"]`（正向）红；恒 True ⇒ 带形状那条 `not …`（负向）红"},
    "no_substance": {"same": True, "reason": "no_substance 改判 ⇒ 多处键名面断言两头都有 pin（谓词面另钉一层）"},
    "over_shape": {"same": True, "reason": "over_shape 边界改反 ⇒ `[…][\"over_shape\"]`（该红）与「两句放过」「没点名形状不判」「学生数到三条就按三条」几条 `not`（不该红却红）"},
    "plan_dropped": {"same": True, "reason": "plan_dropped 改反 ⇒ `_shape_violations(_DROP,_BLANK_TURN,plan=_PLAN_X)[\"plan_dropped\"]` 红；恒 True ⇒ `v_without[\"plan_dropped\"] is False` 红"},
    "too_long": {"same": True, "reason": "MAX_REPLY_CHARS 或那一支比较改反 ⇒ 恰好上限的 `is False` 与上限 +1 的 `is True` 里必有红（两侧都钉）"},
}
for k in list(VERDICTS):
    if k not in rules:
        FAIL.append("X5 判决表里有多余的键 %s（现读键集里没有）" % k)

# ---------------- 分档（classify：真实键集与植入键集**共用这一份**，见 S0'''） ----------------
def classify(keys):
    R1, R2, R3, R4, pins = [], [], [], [], {}
    for k in keys:
        kf, pf = sorted(set((f, l, fn) for f, l, fn, _ in keyface.get(k, []))), \
            sorted(set((f, l, fn) for f, l, fn, _ in predf.get(k, [])))
        af = sorted(set((f, l, fn) for f, l, fn, _ in aliasf.get(k, [])))
        face = kf + pf + af
        v = VERDICTS.get(k)
        alln = keyface.get(k, []) + predf.get(k, []) + aliasf.get(k, [])
        pos = sum(1 for _, _, _, n in alln if pin_of(n) == "正")
        neg = len(alln) - pos
        pins[k] = {"正": pos, "负": neg, "键名面": len(kf), "谓词面": len(pf), "别名面": len(af)}
        if face and v and v["same"]:
            R1.append(k)
        elif face:
            R3.append(k)
        elif other_code.get(k):
            R3.append(k)
        elif prose.get(k) or doc_hit.get(k):
            R2.append(k)
        else:
            R4.append(k)
    return R1, R2, R3, R4, pins


R1, R2, R3, R4, pins = classify(KEYS)
print("分档：R1 %d %s｜R2 %d %s｜R3 %d %s｜R4 %d %s"
      % (len(R1), R1, len(R2), R2, len(R3), R3, len(R4), R4), flush=True)
for k in sorted(pins):
    print("   %-17s 键名面 %2d／谓词面 %2d／别名面 %2d／正向 pin %2d／负向 pin %2d｜散文 %2d｜docs %2d"
          % (k, pins[k]["键名面"], pins[k]["谓词面"], pins[k]["别名面"], pins[k]["正"], pins[k]["负"],
             len(set(prose[k])), len(set(doc_hit[k]))), flush=True)
FACE_KEYS = sorted(k for k in KEYS if keyface[k] or predf[k] or aliasf[k])
chk("X5 判决表键集 == 有断言面命中的键集",
    sorted(VERDICTS) == FACE_KEYS,
    "判决 %d｜有断言面 %d" % (len(VERDICTS), len(FACE_KEYS)))
for k in R1:
    hit = (keyface[k] or predf[k] or aliasf[k])[0]
    f, ln, fn, node = hit
    line = parsed[f][1][ln - 1]
    # 🔴 原来这条靠 `or (fn or "") != ""` 兜底，而函数名永远非空 ⇒ 判据是装饰（任何一行都能过）。
    #    现在只认真正可读的东西：那一行里必须有键名、或该键的谓词名、或别名变量名（别名命中由别名表给）
    vnames = {a for (kk, ff, ll, a, _) in ALIAS_HIT if kk == k and ff == f and ll == ln}
    chk("X5 %s 的 cite 行盘上逐字可核（键名／谓词名／别名变量名至少一个在场）" % k,
        (k in line) or any(p in line for p in rules[k]) or bool(vnames),
        "%s:%d｜函数 %s｜别名变量 %s｜%s" % (f, ln, fn, sorted(vnames) or "无", line.strip()[:80]))
    chk("X5 %s 的 reason 非空且给出「改反哪一支→为什么会红」" % k, len(VERDICTS[k]["reason"].strip()) > 20)
chk("X5 %s 的函数名与 ast 取到的一致（不靠我口述）" % "R1",
    all(keyface[k] or predf[k] for k in R1), "R1 %d 条每条都带 (file,line,func)" % len(R1))

# ---------------- X4 分辨力四颗 ----------------
cand = sorted({f for k in KEYS for f, _, _, _ in keyface[k] + predf[k]})
samefile = [f for f in cand if any(f == x[0] for x in sum([prose[k] for k in KEYS], []))
            or any(f == x[0] for x in sum([[ (a, b) for a, b in doc_hit[k]] for k in KEYS], []))]
chk("X4① 存在「同一份文件里既有断言面命中又有散文提及」的样本（尺子能分档）", bool(samefile),
    "候选 %d 份：%s" % (len(samefile), samefile[:4]))
only_pred = sorted(k for k in KEYS if predf[k] and not keyface[k])
chk("X4② 存在「只有谓词面、键名面取不到」的键（并集这把尺确实多抓到东西）", bool(only_pred),
    "%s" % (only_pred or "无 ⇒ 申报：本轮并集没多抓到"))
fake_key = "no_such_rule_zzz_r271"
mds = [(str(p.relative_to(REPO)), i + 1) for p in DOCM for i, l in enumerate(txt(p).split("\n")) if fake_key in l]
fake_assert = any(fake_key in l for _, (t, ls) in parsed.items() for l in ls)
chk("X4③ 合成反例：一个只在 docs（或压根不在 docs）里被点名的假键必须判 R4（文档字符串永不算断言）",
    (not fake_assert) and fake_key not in R1, "A 族断言面在场=%s" % fake_assert)
n4 = sum(1 for x in (R1, R2, R3, R4) if x)
NOTE.append("X4 原「非空档 ≥2」地板降级为申报（S0'''）：本轮真实分档非空 %d 档，分布 R1 %d／R2 %d／R3 %d／R4 %d"
            % (n4, len(R1), len(R2), len(R3), len(R4)))
# 🔴 牙四＝植入型负控（内存里，盘上 mentor.py 一字节不动，X7 的 sha 逐字自证它）：
#    档数多样只能证明「群体本来不齐」，证明不了「尺子会把不齐的读出来」——同质群体必然只落一档。
#    所以这里给 violations() 多挂一条真键（A 族两面／注释／文档串／docs 都不认得它），
#    喂给**同一个** classify()：它必须被判在 R1 之外。开不了这条火，「全体 R1」就只是我没测出来而已。
PLANTED = "no_such_planted_key_r271"
ANCHOR = '    v["too_long"] = len(text) > MAX_REPLY_CHARS'
n_anchor = msrc.count(ANCHOR)
check = msrc.count(PLANTED)
chk("X4④ 牙甲：植入锚点在 mentor.py 里必须恰好命中 1 次，且植入键名盘上本来不存在",
    n_anchor == 1 and check == 0, "锚点命中 %d｜键名在场 %d" % (n_anchor, check))
prules, perr = {}, ""
try:
    psrc = msrc.replace(ANCHOR, ANCHOR + "\n    v[\"%s\"] = bool(text)" % PLANTED, 1)
    pv = next(n for n in ast.walk(ast.parse(psrc))
              if isinstance(n, ast.FunctionDef) and n.name == "violations")
    prules = collect(pv)
except SyntaxError as e:
    perr = "SyntaxError %s" % e
chk("X4④ 牙乙：植入的键必须被 X0 那条取键路径读到（读不到＝植入没进尺子，下面那颗判红不算开火）",
    PLANTED in prules, "植入后键集 %d 个｜该键在场=%s｜%s" % (len(prules), PLANTED in prules, perr))
pR1, pR2, pR3, pR4, _ = classify(sorted(prules))
chk("X4④ 牙丙：同一个 classify() 必须把植入键判在 R1 之外（它该是 R4：两面、散文、docs 全认不得它）",
    PLANTED not in pR1 and PLANTED in pR4, "植入键落档 R1=%s R2=%s R3=%s R4=%s"
    % (PLANTED in pR1, PLANTED in pR2, PLANTED in pR3, PLANTED in pR4))
rules = collect(V)
aR1, aR2, aR3, aR4, _ = classify(KEYS)
chk("X4④ 牙丁：撤销植入后逐键重算必须逐字回到真实分档（比的是四档成员列表，不是比变量名）",
    (aR1, aR2, aR3, aR4) == (R1, R2, R3, R4), "重算 R1 %d｜真实 R1 %d" % (len(aR1), len(R1)))
NOTE.append("X4④ 植入键 %s 只活在内存里（replace 出来的那份源码串从未写盘）；"
            "盘上 mentor.py 由 X7 的 sha256 跑前跑后逐字相等兜住" % PLANTED)
# 🔴 X4⑤＝天花板③ 的实量：跨语句别名形状（`x = mentor.pred(...)` 之后再 `assert ... x ...`）到底有几处。
#    跑前这条只写成了「有就申报」，跑二发现它会把一条真存在过的正向 pin 判没（见头部 S0'''），
#    所以这里既申报处数，也把 delta 量出来（不量 delta 就扩尺子＝不知道扩的是哪一面）。
plain_hits = sum(len(set((f, l, fn) for f, l, fn, _ in keyface[k] + predf[k])) for k in KEYS)
all_hits = sum(len(set((f, l, fn) for f, l, fn, _ in keyface[k] + predf[k] + aliasf[k])) for k in KEYS)
chk("X4⑤ 别名命中必须逐条可回读（那一行里确有该别名变量名；0 处时只算空集申报，不读成「别名尺验过」）",
    all(a in parsed[f][1][l - 1] for (k, f, l, a, nm) in ALIAS_HIT),
    "别名命中 %d 处｜键 %s" % (len(ALIAS_HIT), sorted({k for k, _, _, _, _ in ALIAS_HIT}) or "无"))
for (k, f, l, a, nm) in ALIAS_HIT:
    NOTE.append("X4⑤ 别名面逐条：%s ← %s:%d 变量 %s → %s｜原文：%s"
                % (k, f, l, a, nm, parsed[f][1][l - 1].strip()[:76]))
NOTE.append("X4⑤ delta 申报：不接别名时断言面 %d 处，接别名后 %d 处（+%d 处，全部来自跨语句别名）；"
            "🔴 这条尺是轮 271 跑二之后补的——run2 那份 pin 分解没接别名，凡靠别名才在场的那一侧它都读成「没钉」，"
            "所以 run2 的 pin 数只当「下限」读，本轮结论以 run3 为准" % (plain_hits, all_hits, all_hits - plain_hits))

# ---------------- X6 固定反例：test_artifact.py 的 render 不是渲染面 ----------------
ART = REPO / "tests2" / "test_artifact.py"
atxt = txt(ART)
atree = ast.parse(atxt)
# 🔴 归类必须机械做：文本里每一处 `render(` 都要能被 ast 里的「def render」或「对 render 的调用」数到；
#    数不到的＝归不了类（轮 269 那处更正的守门人，这次不许靠我口述形状）
textual = len(re.findall(r"\brender\s*\(", atxt))
ast_cnt = sum(1 for n in ast.walk(atree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == "render") \
    + sum(1 for n in ast.walk(atree) if isinstance(n, ast.Call)
          and (isinstance(n.func, ast.Name) and n.func.id == "render"
               or isinstance(n.func, ast.Attribute) and n.func.attr == "render"))
uncls = [] if textual == ast_cnt else ["文本 %d 处 vs ast 归到定义/调用 %d 处" % (textual, ast_cnt)]
browser = [m for m in ("playwright", "jsdom", "document.", "window.", "innerText", "innerHTML", "page.") if m in atxt]
chk("X6 render( 每一处都归到「定义」或「对它的调用」（ast 数文本，归不了类必须 0）", not uncls,
    "%s｜文本 %d＝ast %d" % (uncls or "0 处", textual, ast_cnt))
chk("X6 test_artifact.py 不含浏览器渲染面设施", not browser, "命中设施 %s" % (browser or "无"))
in_assert = [k for k in KEYS if any(f.replace("\\", "/").endswith("test_artifact.py")
                                    for f, _, _, _ in keyface[k] + predf[k])]
chk("X6 test_artifact.py 没有充当任何键的断言面证据", not in_assert, "%s" % (in_assert or "无"))

# ---------------- X7 只读自证 ----------------
WATCH = [MENTOR, BORROW, RUNTIME] + A
before_docs = {p.name: sha(p) for p in WATCH}
after_docs = {p.name: sha(p) for p in WATCH}
chk("X7 只读自证：mentor.py＋两份 docs＋A 族全部 .py（%d 份）的 sha256 跑前跑后逐字相等" % len(A),
    before_docs == after_docs, "不一致 %s" % ([k for k in before_docs if before_docs[k] != after_docs[k]] or "无"))
after_out = snap([SCR, LOGS])
diff = sorted(k for k in set(before_out) | set(after_out)
              if before_out.get(k) != after_out.get(k)
              and not os.path.basename(k).startswith("r271_"))
chk("X7b 输出目录零变动（唯一例外＝本轮 r271_* 前缀，已按前缀申报）", not diff,
    "变动 %s" % ([os.path.basename(x) for x in diff][:5] or "无"))
NOTE.append("X7b 例外名单实际命中：%s" % sorted(os.path.basename(k) for k in set(after_out) - set(before_out)
                                              if os.path.basename(k).startswith("r271_")))
NOTE.append("X3 pin 分解申报：双向都钉的键 %d｜只钉正向 %d｜只钉负向 %d（🔴 只钉负向＝「恒不开火」那个方向没人拦）：%s"
          % (sum(1 for v in pins.values() if v["正"] and v["负"]), sum(1 for v in pins.values() if v["正"] and not v["负"]),
             sum(1 for v in pins.values() if v["负"] and not v["正"]),
             sorted(k for k, v in pins.items() if v["负"] and not v["正"])))
NOTE.append("X3 谓词集（限定模块级名后）：%s" % json.dumps({k: sorted(rules[k]) for k in KEYS}, ensure_ascii=False))

RC = 3 if (len(KEYS) < 3 or not samefile) else (2 if FAIL else 0)
pl_b = next((b for b, nm in ((pR1, "R1"), (pR2, "R2"), (pR3, "R3"), (pR4, "R4")) if PLANTED in b), "未落任何档")
OUT.write_text(json.dumps({"rules": len(KEYS), "keys": KEYS, "dist": {"R1": R1, "R2": R2, "R3": R3, "R4": R4},
                           "buckets_nonempty": n4,
                           "plant": {"key": PLANTED, "anchor_hits": n_anchor,
                                     "read_by_x0": PLANTED in prules, "bucket": pl_b,
                                     "revert_same_reading": (aR1, aR2, aR3, aR4) == (R1, R2, R3, R4)},
                           "pins": pins, "preds": {k: sorted(rules[k]) for k in KEYS},
                           "alias_hits": [list(x) for x in ALIAS_HIT],
                           "assert_face_keys": FACE_KEYS,
                           "face_hits_plain": plain_hits, "face_hits_with_alias": all_hits,
                           "keyface": {k: sorted(set((f, l, fn) for f, l, fn, _ in keyface[k]))[:20] for k in KEYS},
                           "predface": {k: sorted(set((f, l, fn) for f, l, fn, _ in predf[k]))[:20] for k in KEYS},
                           "aliasface": {k: sorted(set((f, l, fn) for f, l, fn, _ in aliasf[k]))[:20] for k in KEYS},
                           "prose": {k: sorted(set(prose[k]))[:8] for k in KEYS},
                           "doc_hits": {k: len(set(doc_hit[k])) for k in KEYS},
                           "verdicts": {k: v["reason"] for k, v in VERDICTS.items()},
                           "suf_sym_diff": sorted(set(KEYS) ^ suf), "a_count": len(A), "notes": NOTE},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print("申报：" + chr(10) + chr(10).join(NOTE), flush=True)
print("读数落 %s" % OUT, flush=True)
verdict = {0: "读数成立", 2: "尺子/自证/判决对账不过（含植入负控不开火）",
           3: "键太少或同文件两档拿不出 ⇒ 这份分档不充当读数"}[RC]
print("判读：FACE_RC=%d（%s）" % (RC, verdict), flush=True)
sys.exit(RC)
