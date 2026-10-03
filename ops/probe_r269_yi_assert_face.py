# -*- coding: utf-8 -*-
"""轮 269 · 把轮 268 那个「乙＝上界」拆开：提到轮号的那段代码，到底断的是谁的行为。

S0' 🔴 **跑前收窄（写于首跑之前）**：v28 预登记的乙2 只写了「只在注释／文档串／文件名里」，
  而实际还有「提到轮号的那行是语句、但落在非断言面」这一形态 ⇒ 本轮把它记入乙2 但必须申报构成。
S0'' 🔴 **跑后改尺（两次失败日志都留着：`输出/_logs/r269_s1_run1.log` RC=1 崩、`r269_s1_run2.log` YI_RC=3）**：
  run2 量到「11 行提及全部在注释或文档串里、断言面 0 行」⇒ 按预登记判线 W3 落 RC=3（这份分档不充当读数）。
  这不是「屏面族没人拦」的证据，是**我这条问法问错了单元**：轮号写在注释里，而断言本来就不该重复注释的话。
  于是本轮把**判据的单元**从「带轮号的那一行」换成「带轮号的那一行所在的测试作用域（函数体或模块级夹具）」，
  再问「这个作用域里有没有断言、断的是哪个产品符号的行为」——🔴 三档定义、判线、RC 语义一字没放宽，
  改的是被测单元的选择（问错了的问法换成问得对的问法），并且 run2 那份作废读数不覆盖、留作尺子自错的凭据。
  W4 同时改：v28 那条「`render(` 只许出现在定义行范围内」**按构造就是错的**——`test_artifact.py` 里有 43 处
  `render(`，绝大多数是调用自己定义的 Python 函数（run2 因此判红，红的是我那句断言）。
  新判据更严：要证「`render(` 在这份文件里不是浏览器渲染面」，须 ①每一处 `render(` 都能归到
  「名为 render 的定义」或「对该名字的 Python 调用」二者之一，且 ②该文件不含任何浏览器面设施
  （playwright/jsdom 的 import、`document.`、`window.`、`innerText`、`innerHTML`、`page.`）。

判据（跑前写死，红了只改取数、不放宽判据）：
  W0 口径与轮 268 同形：同一把 SCREEN_KEYS／同一段台账解析／同一套 os.walk 现读屏面族分母，
     乙成员集合必须逐值等于 `输出/_scratch/r268_visibility.json`（不等 ⇒ RC=2 并打印两边）。
  W0b 台账解析自证：末条正文不得吞并整份文件（正文长度 <20000 字）。
  W1 逐行定位（tokenize＋ast，不手工点名）：每条乙的每个提及行必须给出 locus（注释／文档串／代码）
     与所在作用域名（函数名或 MODULE），未归类行数必须为 0。
  W2 作用域断言面：对每个**提及所在的作用域**，用 ast 收该作用域内的 `assert` 与 `pytest.raises`，
     并取被断言表达式里出现的产品标识符（属性链首段，取自写死的 PRODUCT_HANDLES）；
     该作用域有 ≥1 条断言 ⇒ 记一个**候选**（`条目|文件|作用域名`），断言数与符号集都要申报。
  W3 分辨力自检：候选集必须**非空**，且必须存在至少一个「提及所在作用域没有任何断言」的条目；
     两头缺任一 ⇒ RC=3（这份分档不充当读数）。
  W4 固定反例（见 S0''）：`tests2/test_artifact.py` 的每一处 `render(` 必须归到定义或 Python 调用，
     且该文件必须不含浏览器面设施；否则 ⇒ RC=2（有人在放宽标记的含义）。
  W5 同源判定申报且不可无中生有：每个候选必须恰有一条 VERDICT（same_source／reason／cite 函数名／
     cite_text 该作用域内一条真实断言行的子串）。多一条或少一条 ⇒ RC=2；cite_text 在该文件里找不到 ⇒ RC=2。
     🔴 首跑 VERDICT 留空是取数步骤，必须判 RC=2 并打印候选，填表重跑才算读数。
  W6 只读自证：本轮现读的全部仓内文件（乙证据文件＋`test_artifact.py`＋两份 docs）sha256 跑前/跑后逐字相等。

分档：乙1＝任一候选判 same_source=True；乙3＝有候选但全部判 False；乙2＝该条没有任何候选（提及所在作用域里没有断言，
  或提及全在注释/文档串且其作用域无断言）——构成必须逐条申报，不许说成「只在注释里」。
判线（跑前写死）：乙1>0 ⇒ 未决 46 收窄成「屏面族有 N 条沾着源码级断言」并逐条点名断的是哪个函数的什么行为；
  乙1=0 ⇒ 未决 46 补全成「连断言面都对不上（有断言的作用域里没一条断的是这件事）」。**都不许**动产品代码、不新增用例或闸门。
RC 语义：0 读数成立／2 W0/W4/W5/W6 不过、未归类行 >0、候选与判决表不齐、编造 cite／
  3 W3 分辨力不足或乙桶 <2 ⇒ 这份分档不充当读数。
天花板（写死）：① 源码级阅读≠真跑（真跑要改产品代码＝另拍板），结论强度到「看得见这个作用域里的断言」为止；
  ② same_source 由我读代码下判断，无程序化权威 ⇒ W5 强制申报函数名与理由，逐条可反驳；
  ③ 作用域粒度是近似：模块级夹具的断言可能分散在同名函数的循环里，本轮按 ast 的 FunctionDef/Module 边界取；
  ④ 台账编号与条数会漂，本轮分母只在本轮有效；⑤ 全部本地，**线上分母仍未测**（`check_cloud_drift.py` 自轮 248 连不上，连不上写 RC=2，不在本地重跑第二遍）；
  ⑥ 证据层仍在 git 之外（未决 44）。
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

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
DOCS = REPO / "docs"
BORROW = DOCS / "UNDERMIND_BORROW.md"
RUNTIME = DOCS / "RUNTIME_STATE.md"
SCR = ROOT / "输出" / "_scratch"
PREV = SCR / "r268_visibility.json"
OUT = SCR / "r269_yi_assert_face.json"
ARTIFACT = REPO / "tests2" / "test_artifact.py"

RENDER_MARKERS = ["innerText", "innerHTML", "document.querySelector", "querySelectorAll",
                  "getByText", "render(", "jsdom", "playwright", "Page.captureScreenshot",
                  "evaluate(", "$eval"]
SCREEN_KEYS = ["屏上", "上屏", "视口", "看得见", "看不见", "窄屏", "面板", "角标", "照片",
               "抽屉", "一字一行", "压成", "同屏"]
META_EXCLUDE = 46
PRODUCT_HANDLES = ("mentor", "router", "dm", "dialogue_manager", "db", "app", "client",
                   "companion", "memory", "papers", "webui", "store", "engine")
BROWSER_FACILITY = ("playwright", "jsdom", "document.", "window.", "innerText", "innerHTML", "page.")

VERDICT = {
    "27|test_dialogue_llm.py|test_the_honesty_gates_do_not_yield_to_the_shape_request": {
        "same_source": False,
        "reason": "这个作用域断的是闸门输出（_shape_violations 返回的 no_substance 让位、no_citation 开火），"
                  "而未决 27 说的是 `mentor.build_prompt` 无条件贴上 `plan_block` 之后**提示词文本**与 over_shape 的要求相互矛盾——"
                  "文件里没有任何一条断言读 build_prompt 产出的那段话（读的是 violations 字典），⇒ 不同源。",
        "cite_fn": "test_the_honesty_gates_do_not_yield_to_the_shape_request",
        "cite_text": 'assert v["no_citation"], v'},
    "43|test_doc_evidence_paths.py|test_sweep_exemption_is_narrow_and_load_bearing": {
        "same_source": False,
        "reason": "这个作用域断的是「台账里那条轮 264 的读数指针在不在豁免名单里、豁免会不会扩面」（证据路径闸门），"
                  "而未决 43 说的是窄屏从头点『看这一条』后焦点行留在视口外 32 像素（滚动/焦点行为）——"
                  "两者只是都提到轮 264，断言里没有一处碰 scrollTop 或焦点矩形，⇒ 不同源。",
        "cite_fn": "test_sweep_exemption_is_narrow_and_load_bearing",
        "cite_text": "assert len(swept) >= SWEEP_FLOOR"},
}

FAIL = []
NOTE = []


def check(name, ok, detail=""):
    print(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""), flush=True)
    if not ok:
        FAIL.append(name)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


# ---------- W0/W0b 台账（与轮 268 同一把尺） ----------
L = BORROW.read_text(encoding="utf-8").split("\n")
heads = []
for i, l in enumerate(L):
    m = re.match(r"^\s*(\d+)\. \*\*", l)
    if m:
        heads.append((int(m.group(1)), i))
    elif re.match(r"^## ", l) and heads:
        heads.append(("SECTION", i))
entries = {}
for k, (n, i) in enumerate(heads):
    if n == "SECTION":
        continue
    j = len(L)
    for m2 in heads[k + 1:]:
        j = m2[1]
        break
    if n not in entries:
        entries[n] = {"body": "\n".join(L[i:j]), "title": L[i]}
mx = max(len(e["body"]) for e in entries.values())
check("W0b 条目正文长度自证（无末条吞并）", mx < 20000, "最大 %d 字／条目 %d 个" % (mx, len(entries)))

screen = {}
for n, e in sorted(entries.items()):
    if n < 24 or n == META_EXCLUDE:
        continue
    hit = [w for w in SCREEN_KEYS if w in e["title"]]
    rounds = sorted({int(x) for x in re.findall(r"轮\s*(\d{3})", e["title"])})
    if hit and rounds:
        screen[n] = {"rounds": rounds, "keys": hit}

afiles = [pathlib.Path(r) / f for d in ("tests", "tests2") for r, _, fs in os.walk(REPO / d)
          for f in fs if f.endswith(".py")]
texts = {p: p.read_text(encoding="utf-8", errors="replace") for p in afiles}
script_names = [p.name for p in sorted((ROOT / "输出" / "scripts").iterdir()) if p.is_file()]


def classify(item_round):
    mentions = [p for p, t in texts.items() if ("轮 %d" % item_round) in t or ("r%d" % item_round) in t]
    if not mentions:
        if any(("r%03d" % item_round) in nm or ("r%d" % item_round) in nm for nm in script_names):
            return "丙", []
        return "丁", []
    if any(any(mk in texts[p] for mk in RENDER_MARKERS) for p in mentions):
        return "甲", mentions
    return "乙", mentions


buckets = {}
for n, v in screen.items():
    bs = [classify(r) for r in v["rounds"]]
    order = {"甲": 0, "乙": 1, "丙": 2, "丁": 3}
    b, ev = min(bs, key=lambda x: order[x[0]])
    buckets[n] = {"bucket": b, "files": sorted(p.name for p in ev), "rounds": v["rounds"]}
dist = {}
for b in buckets.values():
    dist[b["bucket"]] = dist.get(b["bucket"], 0) + 1
print("W0c 本轮现读分桶：" + "｜".join("%s=%d" % (k, dist.get(k, 0)) for k in ("甲", "乙", "丙", "丁"))
      + "｜分母=%d" % len(buckets), flush=True)
prev = json.loads(PREV.read_text(encoding="utf-8"))
yi_now = sorted(int(n) for n, b in buckets.items() if b["bucket"] == "乙")
yi_prev = sorted(int(n) for n, b in prev["buckets"].items() if b["bucket"] == "乙")
check("W0 乙成员集合与轮 268 逐值同形", yi_now == yi_prev, "本轮=%s｜轮 268=%s" % (yi_now, yi_prev))

watch = [BORROW, RUNTIME, ARTIFACT] + [p for p in afiles
                                       if p.name in {f for n in yi_now for f in buckets[n]["files"]}]
before = {p.name: sha(p) for p in watch}


# ---------- W1/W2 提及定位＋作用域断言面 ----------
def scope_map(src):
    """行号 → 作用域名（最内层 FunctionDef，否则 MODULE）；作用域 → 该作用域内的断言列表。"""
    tree = ast.parse(src)
    line_scope = {}
    asserts = {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for i in range(node.lineno, (node.end_lineno or node.lineno) + 1):
                line_scope.setdefault(i, node.name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Assert) or (isinstance(node, ast.Call)
                                            and getattr(node.func, "attr", "") == "raises"):
            sc = line_scope.get(node.lineno, "MODULE")
            symbols = sorted({s for s in _roots(node) if s in PRODUCT_HANDLES})
            asserts.setdefault(sc, []).append({"line": node.lineno,
                                               "text": src.split("\n")[node.lineno - 1].strip()[:90],
                                               "handles": symbols})
    return line_scope, asserts


def locuses(src):
    comment_col, code_str, doc_lines = {}, set(), set()
    try:
        for t in tokenize.generate_tokens(io.StringIO(src).readline):
            if t.type == tokenize.COMMENT:
                comment_col.setdefault(t.start[0], t.start[1])
            elif t.type == tokenize.STRING:
                code_str.update(range(t.start[0], (t.end[0] or t.start[0]) + 1))
    except Exception as e:
        FAIL.append("W1 tokenize")
        print("🔴 W1 tokenize 失败：%s" % e, flush=True)
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = getattr(node, "body", None)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                v = body[0].value
                doc_lines.update(range(v.lineno, (v.end_lineno or v.lineno) + 1))
    return comment_col, doc_lines, code_str


rows, scopes = {}, {}
cands = []


def _roots(node):
    """一条表达式里所有属性链的**根名**（`mentor.violations` → mentor）与裸名。"""
    out = set()
    for a in ast.walk(node):
        if isinstance(a, ast.Attribute):
            v = a
            while isinstance(v, ast.Attribute):
                v = v.value
            if isinstance(v, ast.Name):
                out.add(v.id)
        elif isinstance(a, ast.Name):
            out.add(a.id)
    return out


for n in yi_now:
    rr = []
    for p in [x for x in afiles if x.name in buckets[n]["files"]]:
        src = texts[p]
        alt = "|".join(str(r) for r in buckets[n]["rounds"])
        pat = re.compile(r"轮\s*(%s)\b|\br(%s)\b" % (alt, alt))
        ccol, doc_lines, code_str = locuses(src)
        lscope, asserts = scope_map(src)
        for i, l in enumerate(src.split("\n"), 1):
            m = pat.search(l)
            if not m:
                continue
            c = ccol.get(i)
            if c is not None and m.start() >= c:
                locus = "注释"
            elif i in doc_lines:
                locus = "文档串"
            elif i in code_str:
                locus = "代码·字符串"
            else:
                locus = "代码"
            sc = lscope.get(i, "MODULE")
            rr.append({"file": p.name, "line": i, "locus": locus, "scope": sc,
                       "asserts_in_scope": len(asserts.get(sc, [])),
                       "handles": sorted({h for a in asserts.get(sc, []) for h in a["handles"]}),
                       "text": l.strip()[:78]})
            key = "%d|%s|%s" % (n, p.name, sc)
            if asserts.get(sc):
                cands.append(key) if key not in cands else None
            scopes[key] = {"item": n, "file": p.name, "scope": sc,
                           "asserts": asserts.get(sc, []), "locuses": []}
    for r in rr:
        k = "%d|%s|%s" % (r["item"] if "item" in r else n, r["file"], r["scope"])
        if k in scopes:
            scopes[k]["locuses"].append("%s:%d(%s)" % (r["file"], r["line"], r["locus"]))
    rows[n] = rr
cands = sorted(set(cands))
print("W1 提及行归类：注释=%d｜文档串=%d｜代码=%d｜合计=%d"
      % (sum(1 for v in rows.values() for r in v if r["locus"] == "注释"),
         sum(1 for v in rows.values() for r in v if r["locus"] == "文档串"),
         sum(1 for v in rows.values() for r in v if r["locus"].startswith("代码")),
         sum(len(v) for v in rows.values())), flush=True)
for n in yi_now:
    for r in rows[n]:
        print("   未决%-3d %s:%-5d %-6s 作用域=%-40s 该作用域断言数=%-3d 产品符号=%s"
              % (n, r["file"], r["line"], r["locus"], r["scope"], r["asserts_in_scope"],
                 ",".join(r["handles"]) or "（无）"), flush=True)

# ---------- W3 分辨力 ----------
no_assert_item = [n for n in yi_now if not any(s.startswith("%d|" % n) for s in cands)]
check("W3 分辨力：既有带断言的作用域，也有完全没断言的条目", bool(cands) and bool(no_assert_item),
      "候选=%d｜零断言条目=%s" % (len(cands), no_assert_item))

# ---------- W4 固定反例（S0'' 里换成的更严版本） ----------
asrc = texts[ARTIFACT]
atree = ast.parse(asrc)
render_defs, render_calls = set(), set()
for node in ast.walk(atree):
    if isinstance(node, ast.FunctionDef) and node.name == "render":
        render_defs.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
for node in ast.walk(atree):
    if isinstance(node, ast.Call):
        f = node.func
        nm = getattr(f, "attr", None) or getattr(f, "id", None)
        if nm == "render":
            render_calls.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
hits = [i for i, l in enumerate(asrc.split("\n"), 1) if "render(" in l]
unexplained = [i for i in hits if i not in render_defs and i not in render_calls]
facility = [w for w in BROWSER_FACILITY if w in asrc]
check("W4 固定反例：`render(` 每处都能归到定义或 Python 调用，且该文件没有浏览器面设施",
      not unexplained and not facility,
      "命中 %d 处｜归不了类 %s｜设施 %s" % (len(hits), unexplained, facility))

# ---------- W5 候选与判决表必须齐平 ----------
missing = [c for c in cands if c not in VERDICT]
extra = [v for v in VERDICT if v not in cands]
check("W5 每个候选都有判决且无多余", not missing and not extra,
      "候选 %d｜缺 %s｜多 %s" % (len(cands), missing, extra))
bad_cite = []
for key, v in VERDICT.items():
    src = texts[[p for p in afiles if p.name == key.split("|")[1]][0]] if key.split("|")[1] in texts else ""
    if src == "":
        src = [p for p in afiles if p.name == key.split("|")[1]][0].read_text(encoding="utf-8", errors="replace")
    if v.get("cite_text", "") not in src:
        bad_cite.append(key)
check("W5b 每条判决的 cite_text 必须逐字躺在该文件里", not bad_cite, "找不到 %s" % bad_cite)

sub = {}
for n in yi_now:
    mine = [k for k in cands if k.startswith("%d|" % n)]
    truthy = [k for k in mine if VERDICT.get(k, {}).get("same_source")]
    if truthy:
        sub[n] = "乙1"
    elif mine:
        sub[n] = "乙3"
    else:
        sub[n] = "乙2"
print("W5c 分档：" + "｜".join("未决%d=%s" % (n, sub[n]) for n in yi_now)
      + "｜零断言条目=%s" % no_assert_item, flush=True)
for k in cands:
    s = scopes[k]
    print("   候选 %-46s 断言 %d 条｜首条 %s" % (k, len(s["asserts"]),
                                                s["asserts"][0]["text"][:60] if s["asserts"] else "（无）"), flush=True)

# ---------- W6 跑后 ----------
after = {p.name: sha(p) for p in watch}
check("W6 只读自证：本轮现读的仓内文件 sha256 跑前跑后逐字相等",
      all(before[p.name] == after[p.name] for p in watch),
      "；".join("%s %s vs %s" % (p.name, before[p.name][:12], after[p.name][:12]) for p in watch[:3]))

RC = 3 if (not cands or not no_assert_item or len(yi_now) < 2) else (2 if FAIL else 0)
NOTE.append("候选（提及所在作用域内有断言）：%s" % (cands or "无"))
NOTE.append("零断言条目：%s" % (no_assert_item or "无"))
NOTE.append("VERDICT 条数 %d｜same_source=True：%s" % (len(VERDICT), [k for k, v in VERDICT.items() if v.get("same_source")]))
NOTE.append("W4 申报：`render(` 命中 %d 处（定义 %d 行范围／调用 %d 行范围／归不了类 %s），浏览器面设施 %s"
            % (len(hits), len(render_defs), len(render_calls), unexplained, facility or "无"))
OUT.write_text(json.dumps({"yi_items": yi_now, "denominator": len(buckets), "dist": dist,
                           "mentions": {str(k): v for k, v in rows.items()},
                           "candidates": cands, "scopes": scopes, "verdict": VERDICT,
                           "sub": sub, "no_assert_items": no_assert_item,
                           "artifact": {"render_hits": hits, "unexplained": unexplained,
                                        "facility": facility},
                           "a_count": len(afiles), "notes": NOTE},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print("申报：" + chr(10) + chr(10).join(NOTE), flush=True)
print("读数落 %s" % OUT, flush=True)
vt = {0: "读数成立", 2: "尺子/自证/判决表不过", 3: "分辨力不足或乙桶 <2，这份分档不充当读数"}[RC]
print("判读：YI_RC=%d（%s）" % (RC, vt), flush=True)
sys.exit(RC)
