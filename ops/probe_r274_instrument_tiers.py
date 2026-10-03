# -*- coding: utf-8 -*-
"""轮 274 S3：给轮 270 那批「没有任何链跑的屏面仪器」按**取数面**分档，并只跑零配额档。

判据（跑前写死，不许跑后改口）
  T1 分母与轮 270 逐值对账：现读 `输出/_scratch/r270_instrument_liveness.json`
     （denominator=14、30 台、dist D22/B8、a_count 71、cfg_count 35、doc_count 24、
      evidence_files 296、证据轴三档相加=30、入口档 argparse=0／argv-only=13／无入口=17）。
     漂了**必须逐值申报**（申报了可以继续，没申报＝RC=2）。
  T2 取数面分档（只认代码节点：ast.Import/ImportFrom/Attribute/Call 与非 docstring 的字符串常量；
     .mjs 只认非注释行的 import/spawn/createServer）。一台只落一档，优先级
     要模型配额 > 要线上通道 > 要本地服务 > 零配额本地：
       要模型配额＝有对外 HTTP 出口代码（urllib.request.urlopen|Request、requests.get|post、httpx）打到产品入口；
       要线上通道＝import paramiko / paramiko.* / 字符串含 8041 / run_cloud_probe（需凭据与线上可达，零 token）；
       要本地服务＝uvicorn / serve_forever / HTTPServer / socketserver / createServer / playwright / msedge / spawn；
       零配额本地＝以上都没有（读盘上文本、本地 sqlite 副本、本地 `retriever.retrieve`——
         `companion/memory/retriever.py` 现读无任何网络 token，故 retrieve 归本地）。
     🔴 不用整份文本子串匹配：轮 274 S1 实测过，散文里出现 `paramiko`／`8041` 会把不联网的仪器判成联网。
  T3 只跑「零配额本地」档，逐台一次；四态＝绿／红／没跑起来／**设计态 RC=3**，🔴 四态各自计数：
       绿＝退出码 0 **且 stdout 有非空读数行**（静默的 0 不算绿）；
       没跑起来＝超时，或 stdout 一行都没有；
       红＝跑出了读数但退出码为 1 或 2；
       设计态 RC=3＝跑到读数且退出码＝3——这是**未决 24 那套三态退出码里的「没有自然对象」档**
         （轮 265 的 S3 就是这么设计的），既不是「坏」也不是「过」，🔴 不许并进「红」当腐烂，
         也不许读成绿。（run1 把这一档混进「红」＝尺子少一格，坏档留。）
     🔴 四态不许合并成通过率：JSON 里不得出现 rate／pass_rate／green_rate 键（机械断言）。
  T4 恒等式：四档相加＝30＝存档台数；跑过的台数＝零配额档台数（一台不漏一台不多）。
  T5 地板：零配额档 >= 3 台，否则 RC=3（这份「今天还能不能用」不充当读数）。
  T6 盘上变动申报：对 `输出/scripts`+`输出/_scratch`+`输出/_logs`+`code/yanban/docs` 全量 sha、
     `data/yanban.db` sha、两仓 `git status --porcelain` 做快照，且**每台北极一台前后各快照一次**——
     申报集＝「这台的时间窗内动了哪些盘」实测集合 ∪ 本轮 `r274_*` 产物（🔴 不靠文件名猜归属：
     run1 就是拿「文件名含自身轮号」当尺，把 `probe_r264_pair_rederive` 写回 `r257_transition_pair.json`
     这件真事判成了未申报）。窗口外又无人认领的变动＝未申报 ⇒ RC=2；两仓 git 状态只要变了就一律未申报。
  T7 分类尺负控（不咬 ⇒ RC=2）：合成源码 ①`import paramiko`⇒「要线上通道」②`urllib.request.urlopen`⇒
     「要模型配额」③`import uvicorn`⇒「要本地服务」④只有 `import pathlib`⇒「零配额本地」
     ⑤等价对照：把 paramiko／8041 只写进 docstring ⇒ 必须仍判「零配额本地」（证明尺子没在读散文）。

RC 语义：0＝读数成立／2＝分档与轮 270 漂了没申报、分类尺负控不咬、恒等式不成立、
  把「没跑起来」读成绿、写了盘却没申报／3＝零配额档 <3 台。
"""
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "输出/scripts"
LOGS = ROOT / "输出/_logs"
SCRATCH = ROOT / "输出/_scratch"
YANBAN = ROOT / "code/yanban"
ARCH = json.loads((SCRATCH / "r270_instrument_liveness.json").read_bytes().decode("utf-8"))
VENV_PY = YANBAN / ".venv/Scripts/python.exe"
TOUT = 150

QUOTA = re.compile(r"^(urllib\.request\.(urlopen|Request)|requests\.(get|post)|httpx\.)")
CLOUD = re.compile(r"^(import paramiko|paramiko\..*|.*SSHClient|STR:.*8041|.*run_cloud_probe)")
SERVICE = re.compile(r"(uvicorn|serve_forever|HTTPServer|socketserver|createServer|playwright|msedge|chrome-remote-interface|^call (spawn|connect)$)", re.I)

FAILS, NOTE, DECL = [], [], []
def chk(name, ok, detail=""):
    (NOTE if ok else FAILS).append(("OK  " if ok else "RED ") + name + ("｜" + detail if detail else ""))
    return ok
def say(s):
    NOTE.append("    " + s)
def decl(s):
    DECL.append(s)

EXTRA = [YANBAN / "data/yanban.db", YANBAN / "docs/RUNTIME_STATE.md", YANBAN / "docs/UNDERMIND_BORROW.md"]

def snap():
    d = {}
    for base in (SCRIPTS, LOGS, SCRATCH, YANBAN / "docs"):
        if base.exists():
            for p in base.rglob("*"):
                if p.is_file():
                    try:
                        d[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()[:12]
                    except OSError:
                        d[str(p)] = "UNREADABLE"
    for p in EXTRA:
        d[str(p)] = hashlib.sha256(p.read_bytes()).hexdigest()[:12] if p.exists() else "ABSENT"
    for repo in ("code/yanban", "code/team-repo"):
        try:
            r = subprocess.run(["git", "-C", str(ROOT / repo), "status", "--porcelain"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
            d["GIT:" + repo] = "%s|%d" % (hashlib.sha256(r.stdout.encode("utf-8")).hexdigest()[:12],
                                           r.stdout.count("\n"))
        except Exception as e:
            d["GIT:" + repo] = "ERR:" + type(e).__name__
    return d

SNAP0 = snap()

# ---------------- T2 取数面分类（代码级证据） ----------------
def docstring_consts(tree):
    ids = set()
    def head(body):
        if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                and isinstance(body[0].value.value, str):
            ids.add(id(body[0].value))
    head(getattr(tree, "body", []))
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            head(n.body)
    return ids

def dotted(node):
    parts, cur = [], node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
        return ".".join(reversed(parts))
    return ""

def needles(text):
    t = []
    if QUOTA.search(text):
        t.append("要模型配额")
    if CLOUD.search(text):
        t.append("要线上通道")
    if SERVICE.search(text):
        t.append("要本地服务")
    return t

def evidence_py(src):
    tree = ast.parse(src)
    DS = docstring_consts(tree)
    ev = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                ev.append(("import " + a.name, n.lineno))
        elif isinstance(n, ast.ImportFrom):
            ev.append(("from %s import %s" % (n.module or "", ",".join(x.name for x in n.names)), n.lineno))
        elif isinstance(n, (ast.Attribute, ast.Call)):
            t = dotted(n.func if isinstance(n, ast.Call) else n)
            if t:
                ev.append((t, n.lineno))
        elif isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in DS:
            for tok in re.findall(r"https?://[^\s'\"<>]{0,40}|8041|run_cloud_probe", n.value):
                ev.append(("STR:" + tok, n.lineno))
    return ev

def evidence_mjs(src):
    ev = []
    for i, l in enumerate(src.splitlines(), 1):
        s = l.strip()
        if not s or s.startswith("//"):
            continue
        for m in re.finditer(r"from\s+['\"]([^'\"]+)['\"]|require\(['\"]([^'\"]+)['\"]\)", s):
            ev.append(("import " + (m.group(1) or m.group(2)), i))
        for m in re.finditer(r"\b(spawn|createServer|connect)\s*\(", s):
            ev.append(("call " + m.group(1), i))
        for m in re.finditer(r"https?://[^\s'\"<>]{0,40}|8041|msedge", s, re.I):
            ev.append(("STR:" + m.group(0), i))
    return ev

def classify(nm, ev):
    hits = []
    for text, ln in ev:
        for k in needles(text):
            hits.append((k, text, ln))
    for k in ("要模型配额", "要线上通道", "要本地服务"):
        mine = [h for h in hits if h[0] == k]
        if mine:
            return k, ["%s@L%d" % (h[1], h[2]) for h in mine[:5]]
    return "零配额本地", []

ORDER = ["零配额本地", "要本地服务", "要线上通道", "要模型配额"]
TIERS, EVIDENCE = {}, {}
for nm in sorted(ARCH["instruments"]):
    p = SCRIPTS / nm
    if not p.exists():
        continue
    src = p.read_bytes().decode("utf-8", "replace")
    try:
        ev = evidence_py(src) if nm.endswith(".py") else evidence_mjs(src)
    except SyntaxError:
        ev = []
    TIERS[nm], EVIDENCE[nm] = classify(nm, ev)

# ---------------- T7 分类尺负控 ----------------
FIX = [("import paramiko\nc = paramiko.SSHClient()\n", "要线上通道", "牙甲 paramiko"),
       ("import urllib.request\nurllib.request.urlopen('http://x')\n", "要模型配额", "牙乙 urlopen"),
       ("import uvicorn\nuvicorn.run(app)\n", "要本地服务", "牙丙 uvicorn"),
       ("import pathlib\np = pathlib.Path('.')\n", "零配额本地", "牙丁 纯本地"),
       ('"""这里只是在 docstring 里提 paramiko 与 8041 与 uvicorn"""\nimport pathlib\n', "零配额本地", "牙戊 docstring 不算证据")]
for src, want, tag in FIX:
    got, _ = classify(tag, evidence_py(src))
    chk("T7 %s：合成源码判成「%s」" % (tag, want), got == want, "实判 %s" % got)

# ---------------- T1 分母与轮 270 逐值对账 ----------------
missing = [n for n in ARCH["instruments"] if n not in TIERS]
chk("T1 盘上台数：存档 30 台全部在盘且可解析", not missing, "缺/解析失败 %s" % missing)
dist_now = {}
for nm, v in ARCH["instruments"].items():
    dist_now[v["bucket"]] = dist_now.get(v["bucket"], 0) + 1
chk("T1 分桶逐值：现数＝存档 dist", dist_now == ARCH["dist"], "现数 %s｜存档 %s" % (dist_now, ARCH["dist"]))
chk("T1 分母：denominator == len(screen) == 14",
    ARCH["denominator"] == len(ARCH["screen"]) == 14, "%s / %s" % (ARCH["denominator"], len(ARCH["screen"])))
entry_now = {}
for nm in ARCH["instruments"]:
    p = SCRIPTS / nm
    t = p.read_bytes().decode("utf-8", "replace") if p.exists() else ""
    entry_now[nm] = ("argparse" if "add_argument" in t else
                     "argv-only" if re.search(r"sys\.argv|process\.argv", t) else "无入口")
cnt = {}
for v in entry_now.values():
    cnt[v] = cnt.get(v, 0) + 1
EDRIFT = sorted(nm for nm in ARCH["instruments"] if entry_now.get(nm) != ARCH["instruments"][nm]["entry"])
chk("T1 入口档逐值＝轮 270 申报（argparse 0／argv-only 13／无入口 17）",
    (cnt.get("argparse", 0), cnt.get("argv-only", 0), cnt.get("无入口", 0)) == (0, 13, 17) and not EDRIFT,
    "现读 argparse=%d｜argv-only=%d｜无入口=%d｜漂动台 %s"
    % (cnt.get("argparse", 0), cnt.get("argv-only", 0), cnt.get("无入口", 0), EDRIFT))
if EDRIFT:
    decl("入口档漂移逐台申报：%s" % EDRIFT)
chk("T1 存档自身计数自洽（a 71／cfg 35／doc 24／证据文件 296／证据轴相加 30）",
    (ARCH["a_count"], ARCH["cfg_count"], ARCH["doc_count"], ARCH["evidence_files"]) == (71, 35, 24, 296)
    and sum(ARCH["evidence_axis"].values()) == len(ARCH["instruments"]),
    "%s %s %s %s｜证据轴 %s" % (ARCH["a_count"], ARCH["cfg_count"], ARCH["doc_count"],
                                ARCH["evidence_files"], ARCH["evidence_axis"]))

# ---------------- T4 恒等式 + 逐台申报 ----------------
TDIST = {}
for nm, t in TIERS.items():
    TDIST[t] = TDIST.get(t, 0) + 1
chk("T4 恒等式：四档相加＝30＝存档台数", sum(TDIST.values()) == len(ARCH["instruments"]) == 30,
    "｜".join("%s %d" % (t, TDIST.get(t, 0)) for t in ORDER))
chk("T4 一台只落一档且档名在册", all(t in ORDER for t in TIERS.values()) and len(TIERS) == 30, "")
say("T2 逐台分档（档名后＝判据证据行，零配额档「无外呼证据」＝代码里没命中任何 needle）：")
for nm in sorted(TIERS, key=lambda x: (ORDER.index(TIERS[x]), x)):
    say("   [%s] %-44s %s" % (TIERS[nm], nm, "; ".join(EVIDENCE[nm]) or "无外呼证据"))

ZERO = sorted(n for n, t in TIERS.items() if t == "零配额本地")
chk("T5 地板：零配额档 >= 3 台", len(ZERO) >= 3, "%d 台" % len(ZERO))

# ---------------- T3 逐台实跑（只跑零配额档） ----------------
LOGS.mkdir(exist_ok=True)
env = dict(os.environ)
env["PYTHONUTF8"] = "1"
for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"):
    env.pop(k, None)
RESULTS = {}
WRITES = {}
for nm in ZERO:
    p = SCRIPTS / nm
    src = p.read_bytes().decode("utf-8", "replace")
    cwd = str(YANBAN) if "Path.cwd()" in src else str(ROOT)
    interp = str(VENV_PY) if VENV_PY.exists() else sys.executable
    out = LOGS / ("r274_s3_" + p.stem + ".log")
    cmd = [interp, "-u", str(p)]
    w0 = snap()
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=TOUT)
        rc, so, se = r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        rc, so, se = None, "", "TIMEOUT>%ds" % TOUT
    dt = round(time.time() - t0, 1)
    out.write_bytes(("=== " + " ".join(cmd) + " ===\ncwd=" + cwd + "\n--- stdout ---\n" + so +
                     "\n--- stderr ---\n" + se + "\n=== RC=%s 用时 %ss ===\n" % (rc, dt)).encode("utf-8"))
    w1 = snap()
    wrote = sorted(k for k in set(w0) | set(w1) if w0.get(k) != w1.get(k) and "r274_s3_" not in Path(k).name)
    WRITES[nm] = [Path(k).name for k in wrote]
    lines = len([x for x in so.splitlines() if x.strip()])
    if rc == 0 and lines == 0:
        state = "没跑起来"
    elif rc == 0:
        state = "绿"
    elif rc is None or lines == 0:
        state = "没跑起来"
    elif rc == 3:
        state = "设计态RC3"
    else:
        state = "红"
    RESULTS[nm] = {"cmd": " ".join(cmd), "cwd": cwd, "rc": rc, "secs": dt, "out_lines": lines,
                   "state": state, "tail": [x for x in so.splitlines() if x.strip()][-2:],
                   "err_tail": [x for x in se.splitlines() if x.strip()][-3:],
                   "wrote": WRITES[nm],
                   "log": str(out.relative_to(ROOT)).replace("\\", "/")}
    say("T3 %-44s %-11s RC=%-5s 读数行 %-4d %5ss  写盘 %s"
        % (nm, state, rc, lines, dt, WRITES[nm] or "无"))
    if state != "绿":
        say("      末两行读数：%s" % RESULTS[nm]["tail"])
        say("      stderr 末：%s" % RESULTS[nm]["err_tail"])

ST = {}
for nm, r in RESULTS.items():
    ST[r["state"]] = ST.get(r["state"], 0) + 1
for nm in ZERO:
    chk("T3 每台有明确状态：%s" % nm,
        RESULTS[nm]["state"] in ("绿", "红", "没跑起来", "设计态RC3"), RESULTS[nm]["state"])
chk("T3 四态相加＝零配额档台数（🔴 不合并成通过率、RC=3 不并入红）",
    sum(ST.values()) == len(ZERO),
    "绿 %d｜红 %d｜没跑起来 %d｜设计态RC3 %d｜零配额档 %d"
    % (ST.get("绿", 0), ST.get("红", 0), ST.get("没跑起来", 0), ST.get("设计态RC3", 0), len(ZERO)))
chk("T4 跑过的台数＝零配额档台数（一台不漏、一台不多）", len(RESULTS) == len(ZERO),
    "%d vs %d" % (len(RESULTS), len(ZERO)))
chk("T3 非零配额档一台都没跑（不越档）", all(n not in RESULTS for n in TIERS if TIERS[n] != "零配额本地"), "")
RC3 = sorted(n for n in RESULTS if RESULTS[n]["state"] == "设计态RC3")
say("T3 🔴 设计态 RC=3 单独列（读数是「本地没有自然对象」，不是坏也不是过）：%s" % RC3)

# ---------------- T8 未决 46 仪器侧：14 条屏面条逐条落点 ----------------
CODE = {"绿": "green", "红": "red", "没跑起来": "dead", "设计态RC3": "rc3"}
ITEM = {}
for nm, v in ARCH["instruments"].items():
    for it in v["items"]:
        d = ITEM.setdefault(str(it), {"instr": 0, "zero": 0, "green": 0, "red": 0, "dead": 0, "rc3": 0})
        d["instr"] += 1
        if TIERS.get(nm) == "零配额本地":
            d["zero"] += 1
            d[CODE.get(RESULTS.get(nm, {}).get("state", ""), "dead")] += 1
chk("T8 屏面条数＝14（分母现读存档 screen）且逐条有落点", len(ITEM) == 14, "现读 %d 条" % len(ITEM))
say("T8 逐条屏面条（条号：名下仪器／其中零配额档／绿／红／没跑起来／设计态RC3）：")
for it in sorted(ITEM, key=int):
    d = ITEM[it]
    say("   条 %-3s 仪器 %d｜零配额 %d｜绿 %d｜红 %d｜没跑起来 %d｜RC3 %d"
        % (it, d["instr"], d["zero"], d["green"], d["red"], d["dead"], d["rc3"]))

# ---------------- T6b 盘上变动申报（按每台跑动窗口实测归因） ----------------
SNAP1 = snap()
CHANGED = sorted(k for k in set(SNAP0) | set(SNAP1) if SNAP0.get(k) != SNAP1.get(k))
OWNED = {}
for nm, ws in WRITES.items():
    for w in ws:
        OWNED.setdefault(w, []).append(nm)
UNDECLARED = []
for c in CHANGED:
    bn = Path(c).name
    if c.startswith("GIT:"):
        UNDECLARED.append(c + "（受跟踪树状态变了：跑前 %s → 跑后 %s）" % (SNAP0.get(c), SNAP1.get(c)))
    elif "r274" in bn:
        decl("盘上变动申报：%s（%s → %s，归因＝本轮 r274 前缀产物）" % (bn, SNAP0.get(c), SNAP1.get(c)))
    elif bn in OWNED:
        decl("盘上变动申报：%s（%s → %s，归因＝跑动窗口实测：写入者 %s）"
             % (bn, SNAP0.get(c), SNAP1.get(c), OWNED[bn]))
    else:
        UNDECLARED.append(bn + "（跑前 %s → 跑后 %s，且不在任何一台的跑动窗口内）"
                          % (SNAP0.get(c), SNAP1.get(c)))
for c in UNDECLARED:
    decl("🔴 未申报变动：" + c)
chk("T6 变动集 ⊆ 申报集（未申报＝0；申报＝本轮前缀或跑动窗口实测写入者）", not UNDECLARED, str(UNDECLARED[:6]))
NWRITE = {nm: len([w for w in WRITES[nm] if "r274" not in w]) for nm in WRITES}
say("T6 盘上变动共 %d 项（未申报 %d 项）｜被跟踪库 sha：%s → %s"
    % (len(CHANGED), len(UNDECLARED),
       SNAP0[str(YANBAN / "data/yanban.db")], SNAP1[str(YANBAN / "data/yanban.db")]))
say("T6 逐台写盘计数（除本轮 r274 日志之外）：%s" % NWRITE)
chk("T6 申报「除 r274 前缀外动了哪些盘」：写盘台数与文件数逐值落到 JSON",
    sum(NWRITE.values()) == len([c for c in CHANGED if "r274" not in Path(c).name and not c.startswith("GIT:")]),
    "窗口内 %d vs 全局 %d" % (sum(NWRITE.values()),
                              len([c for c in CHANGED if "r274" not in Path(c).name and not c.startswith("GIT:")])))

# ---------------- 落盘 + 判定 ----------------
PAYLOAD = {"round": 274, "arch_denominator": ARCH["denominator"], "tiers": TDIST, "tier_of": TIERS,
           "evidence": EVIDENCE, "entry_now": entry_now, "drift_entry": EDRIFT, "arch_self":
           {k: ARCH[k] for k in ("a_count", "cfg_count", "doc_count", "evidence_files", "dist", "evidence_axis")},
           "zero_quota": ZERO, "runs": RESULTS, "states": ST, "items": ITEM,
           "declared": DECL, "changed": CHANGED, "undeclared": UNDECLARED}
BLOB = json.dumps(PAYLOAD, ensure_ascii=False, indent=1, sort_keys=True)
BAD = sorted({k for k in re.findall(r'"(\w+)"\s*:', BLOB) if k in ("rate", "pass_rate", "green_rate")})
chk("T3 反合并机械断言：JSON 顶层与嵌套都不含 rate/pass_rate/green_rate 键", not BAD, str(BAD))
(SCRATCH / "r274_instrument_tiers.json").write_bytes(BLOB.encode("utf-8"))

rc = 2 if FAILS else (3 if len(ZERO) < 3 else 0)
for l in FAILS:
    print(l)
print("判读：")
for l in NOTE:
    print(l)
for l in DECL:
    print("申报｜" + l)
print("落盘 输出/_scratch/r274_instrument_tiers.json")
print("四态并列（🔴 不相加成率、不互相替换；RC=3 是「本地没有自然对象」的设计态，不是坏）："
      "绿 %d｜红 %d｜没跑起来 %d｜设计态RC3 %d｜另 %d 台今天没跑（非零配额档）"
      % (ST.get("绿", 0), ST.get("红", 0), ST.get("没跑起来", 0), ST.get("设计态RC3", 0), 30 - len(ZERO)))
print("TIERS_RC=%d" % rc)
sys.exit(rc)
