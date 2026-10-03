# -*- coding: utf-8 -*-
"""轮 270 · 丙桶仪器「还活着吗 ＋ 有没有一条链会去跑它」普查（只读、零模型调用、零配额）。

承接：轮 268 把屏面族分成 甲0／乙4／丙10／丁0；轮 269 把乙桶拆到「连源码级断言都对不上」（YI_RC=0）。
剩下的是轮 269 自己写死的天花板④：**丙＝「有一台同名仪器量过」，但没人验过它今天还跑不跑得起来，
也没人验过有没有任何一层会在回归里跑它**。本轮只拆这一格。

S0 🔴 **跑前把 v29 的预登记问法拆成两级（写在这里，不是跑后找补）**：v29 S1(a) 原话「启动到打印出自己的
   判读行」＝把整台仪器真跑一遍，而多数屏面仪器要 CDP＋浏览器、线上仪器要连云端 ⇒ 与「零模型、零配额、只读」
   冲突。本轮因此只主张两级证据：①**语法活**（不执行：`ast.parse`／`node --check`）；②**入口活**
   （只对带 `add_argument` 的台起一次 `--help`）。只有 `sys.argv` 而没有 argparse 的台**一律不起**
   （`--help` 会被忽略而**跑正文**＝那是实验不是侦察）。
S0'' 🔴 **run1 之后、run2 之前的第二处修尺（run1 日志留着不覆盖：`输出/_logs/r270_s1_run1.log`）**：
   run1 现读到 **30 台里 0 台带 argparse**（13 台只有 `sys.argv`／17 台无入口）⇒ 「入口活」这一档
   **本轮无一格可安全起**，它不是「尺子坏了」而是**这一轴本轮测不了**，于是：
   ①「入口活」正式改记〔未测〕（不许读成「都活着能跑」，也不许读成「都坏了」）；
   ②原先那条「非空档 ≥2」的反退化断言**不能再用真实分布充当**（30 台全落同一档正是问题的答案：没有链跑它们），
      换成**两把尺各配一颗植入牙**证明分类器会咬人——语法牙：内存里把某台源码改坏 ⇒ 必须落 C，撤销 ⇒ 回原档；
      接线牙：同一行从注释形改成 `subprocess.run(...)` 形 ⇒ 必须从「散文」翻成「代码引用」，撤销 ⇒ 回散文。
      任一颗咬不住 ⇒ RC=2。三档定义、判线、RC 语义一字未放宽；run1 崩在一次我自己的 NameError
      （生成式里写了未定义的 `x`），那属于取数 bug，不算读数。
S0''' 🔴 **run2 之后、run3 之前的第三处修尺（run2 日志留着不覆盖：`输出/_logs/r270_s1_run2.log`，
   它打印的是 `LIVE_RC=0`＝一次假绿，这里点名）**。run2 的 A 档（活且被引用）2 台
   （`probe_r234_attrib_key`／`probe_r234_table_share`）**全部来自我把 `dcode` 并进了 `linked`**——
   而 `dcode` 的两条命中是 `docs/RUNTIME_STATE.md:4`，也就是 `clock:` 那一行。实测原因：
   那一行是**一条 34226 字的物理行**（整段轮次历史都在同一行里），里面恰好有 `subprocess` 这个字样 ⇒
   「按行内 token 判代码形」这把尺落在 markdown 上**必然假阳性**：文档的行没有「代码行」这个域。
   🔴 更坏的是：v29 的 **S3 固定反例**（跑前写死）明写「任取一台只在 docs 散文里被点过名的仪器，
   它必须判进『无引用』；一旦它被判成『被引用』⇒ RC=2」——这条反例在 run1/run2 里**根本没接成断言**
   （只接了注释形/`subprocess` 形那颗合成牙，那颗牙量的是「行内形状」，不是「文件域」），
   所以 run2 的红本该由它拦下却没人拦。三处一起改，且**只往严的方向改**：
   ① 接线证据只收**可执行域**（A 族 .py ＋ 配置文件），`.md` 一律记散文（按域判，不按行内 token 判）；
   ② S3 反例接成真断言：真实侧逐台断言「只有 docs 命中的 stem 不在 linked」＋合成侧断言
      「同一行文本放 `.md` 判散文、放 `.py` 判代码引用」（方向相反两颗）；
   ③ **补上 v29 预登记却被我漏实现的 (c) 证据留存轴**（run1/run2 都没测＝§7 完成审计要抓的「只有实现没有验证」）。
   四档归位（🔴 优先级跑前写死，一台只落一档）：语法红或 `--help` 起不来 ⇒ **C**；
   名下严格（文件名含 stem）与宽口径（文件名含 `rNNN` 轮号）都取不到产物 ⇒ **D 无证据**；
   有可执行域代码引用 ⇒ **A**；其余 ⇒ **B**。
   证据轴再加第四颗牙：同一台喂两份文件清单（有产物／无产物）必须翻面。
   ⚠️ 本探针自己这轮的 `r270_*` 产物**不算任何一台的证据**（名单逐值申报）。
   🔴 run3（`输出/_logs/r270_s1_run3.log`，LIVE_RC=2）红在我自己新写的那条证据轴自证上：
   我把「严格命中／宽口径命中／都没有」三层**相加去比台数**，而严格是宽口径的子集（1+8+22=31 > 30）
   ⇒ 一跑就红，红的是我的断言算术不是读数。改法＝三层互斥重列（严格／只宽口径／都没有）并要求**逐值相加＝台数**。
   判据（哪些算代码引用、什么算有产物）一分没放宽。

判据（跑前写死，红了只改取数、不改判据）：
  V0 屏面族分母现读：词表与轮 268 **同源**（从 `probe_r268_screen_family_visibility.py` 源码里取
     SCREEN_KEYS，不抄常数）；分母 <4 ⇒ RC=3。台账末条不吞并（正文 <20000 字）＋编号重复逐条申报。
  V1 仪器集现读：屏面族每条的**全部**轮号匹配 `输出/scripts/*` ⇒ 台数、类型分布、逐台 `exists()`；
     有不在盘上的 ⇒ RC=2（文件没了是另一件事，不叫「跑不起来」）。
  V2 语法活：`.py` 走 `ast.parse`（不执行）；`.mjs` 走 `node --check`（只解析）；node 取不到 ⇒ 该台记〔未测〕。
  V3 入口三档：argparse／只有 argv／无入口，逐台申报（本轮实测：argparse 0 台 ⇒ V4 不跑）。
  V4 启动轴：若有 argparse 台则起 `--help`（timeout 20s、env 清代理、`cwd`＝迁移包根），要求 rc==0
     且输出含 usage 形状；本轮 0 台 ⇒ 该轴记〔未测〕并**申报为什么**（不是省掉，是测不了）。
     🔴 只要真起过，就必须过「副作用护栏」：`code/yanban/data/*` 与两份 docs 的字节起前起后逐字相等、
        且 data/ 里没被**新建**出文件（`--help` 竟有副作用＝当场判红并按存下的字节还原）。
  V5 接线：检索集合**现读并逐值申报份数**（`tests`+`tests2` 的 .py／仓内 yml|yaml|toml|ini|json 配置／
     仓内 .md 文档），🔴 不沿用轮 267/268 那个 71 的常数。命中分两型：**代码引用**＝该行含
     `subprocess|Popen|check_output|check_call|runpy|importlib|os.system|^import `（或配置里给出可执行命令行）；
     **散文提及**＝注释行／文档串／正文里只写了名字。只有前者算「有链会跑」。
  V6 分辨力（替代「真实分布必须 ≥2 档」）：两颗植入牙都必须咬住（语法牙＋接线牙，都只喂分类器、不写仓）；
     咬不住 ⇒ RC=2。真实分布允许全 B，但必须**逐台**给出证据名（哪台、哪个轮号、被谁提过）。
  V7 只读自证：本轮现读的仓内文件 sha256 跑前跑后逐字相等；且 `输出/_scratch`＋`输出/_logs` 里
     除本探针自己的读数文件外**不得有别的变动**（run2 起之前先记下这个例外，不许偷偷写别的）。
RC 语义：0 读数成立／2 尺子自证不过、植入牙咬不住、仪器不在盘上、只读自证不过／3 屏面族 <4 条或仪器 <3 台。
天花板（写死）：① 语法活 **≠** 判据还对，也更不等于「跑得起来」——启动轴本轮〔未测〕；
   ② 「代码引用 vs 散文提及」由我写的正则＋行首形状判，V6 两颗牙只证明它**会换档**，不证明它**判得对**；
   ③ 仪器按「文件名含轮号」与未决配对＝命名约定，改名即失联（只申报本轮这一版）；
   ④ 台账编号与条数会漂，本轮分母只在本轮有效；⑤ 全部在本地，线上分母仍未测（`check_cloud_drift.py`
   自轮 248 连不上 ⇒ 写未测，不在本地重跑第二遍）；⑥ 证据层仍在 git 之外（未决 44）。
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

ROOT = pathlib.Path(r"E:\AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
DOCS = REPO / "docs"
BORROW = DOCS / "UNDERMIND_BORROW.md"
RUNTIME = DOCS / "RUNTIME_STATE.md"
SCRIPTS = ROOT / "输出" / "scripts"
SCR = ROOT / "输出" / "_scratch"
LOGS = ROOT / "输出" / "_logs"
R268 = SCRIPTS / "probe_r268_screen_family_visibility.py"
OUT = SCR / "r270_instrument_liveness.json"
ME = pathlib.Path(__file__).resolve()
META_EXCLUDE = 46
CODE_RE = re.compile(r"subprocess|Popen|check_output|check_call|runpy|importlib|os\.system|^import ")

FAIL, NOTE = [], []


def check(name, ok, detail=""):
    print(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""), flush=True)
    if not ok:
        FAIL.append(name)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def snap(dirs):
    return {str(p): sha(p) for d in dirs if d.exists() for p in sorted(d.rglob("*")) if p.is_file()}


def syntax_of(name, text):
    """一台仪器的「语法活」。🔴 不执行任何被测物正文（ast.parse 只建语法树）。"""
    if name.endswith(".py"):
        try:
            ast.parse(text)
            return "活"
        except SyntaxError as e:
            return "红:" + e.msg
    return "未测"


def hits_of(stems, rows, code_domain=True):
    """rows: [(文件名, 行号, 行文本)]；返回（代码引用命中, 散文提及命中）。
    🔴 S0'''：`code_domain=False` 时**一律散文**——markdown 的行没有「代码行」这个域，
    按行内 token 判它必然假阳性（`clock:` 那一行 34226 字里就有 `subprocess` 字样）。"""
    code, prose = [], []
    for f, i, l in rows:
        for s in stems:
            if s in l:
                t = l.strip()
                if not code_domain:
                    prose.append((f, i, s, t[:90]))
                    continue
                (prose if (t.startswith("#") or not CODE_RE.search(l)) else code).append((f, i, s, t[:90]))
    return code, prose


def evidence_of(stem, rounds, files):
    """(c) 证据留存轴（v29 S1(c)，run1/run2 漏实现，run3 补）。返回（严格命中数, 宽口径命中数）。
    严格＝文件名下含这台的名字；宽＝文件名下含它的轮号 token（`rNNN` 且后面不接数字）。
    🔴 本探针自己这轮的 `r270_*` 产物不算任何一台的证据。"""
    strict = [f for f in files if stem in os.path.basename(f) and not os.path.basename(f).startswith("r270_")]
    loose = [f for f in files
             if any(re.search(r"r%d(?![0-9])" % r, os.path.basename(f)) for r in rounds)
             and not os.path.basename(f).startswith("r270_")]
    return len(strict), len(loose)


# ---------- 跑前快照（V7；本探针自己的读数文件与日志是**申报过的例外**） ----------
WATCH_DOCS = [BORROW, RUNTIME]
before_docs = {p.name: sha(p) for p in WATCH_DOCS}
before_out = snap([SCR, LOGS])
DATA = REPO / "data"
guard = {p: p.read_bytes() for p in ([q for q in (DATA.glob("*") if DATA.exists() else []) if q.is_file()]
                                    + WATCH_DOCS)}

# ---------- V0 屏面族分母现读（词表与轮 268 同源） ----------
src268 = R268.read_text(encoding="utf-8")
KEYS = ast.literal_eval(re.search(r"SCREEN_KEYS = (\[[^\]]*\])", src268).group(1))
L = BORROW.read_text(encoding="utf-8").split("\n")
heads = []
for i, l in enumerate(L):
    m = re.match(r"^\s*(\d+)\. \*\*", l)
    if m:
        heads.append((int(m.group(1)), i))
    elif re.match(r"^## ", l) and heads:
        heads.append(("SECTION", i))
entries, dupes = {}, 0
for k, (n, i) in enumerate(heads):
    if n == "SECTION":
        continue
    j = len(L)
    for m in heads[k + 1:]:
        j = m[1]
        break
    if n in entries:
        dupes += 1
        continue
    entries[n] = {"title": L[i], "body": "\n".join(L[i:j])}
biggest = max(len(e["body"]) for e in entries.values())
check("V0b 台账解析自证（末条不吞并；重复编号只认第一次并申报）", biggest < 20000,
      "条目 %d｜最长 %d 字｜重复丢弃 %d" % (len(entries), biggest, dupes))
screen = {n: sorted({int(x) for x in re.findall(r"轮\s*(\d{3})", e["title"])})
          for n, e in entries.items()
          if n >= 24 and n != META_EXCLUDE and any(w in e["title"] for w in KEYS)}
screen = {n: r for n, r in screen.items() if r}
check("V0 屏面族分母 ≥4", len(screen) >= 4, "分母=%d %s" % (len(screen), sorted(screen)))

# ---------- V1 仪器集现读 ----------
names = sorted(p.name for p in SCRIPTS.glob("*") if p.is_file())
inst = {}
for n, rounds in sorted(screen.items()):
    for r in rounds:
        for nm in names:
            if ("r%d" % r) in nm or ("r%03d" % r) in nm:
                d = inst.setdefault(nm, {"rounds": set(), "items": set()})
                d["rounds"].add(r)
                d["items"].add(n)
missing = [nm for nm in inst if not (SCRIPTS / nm).exists()]
check("V1 仪器全部在盘上", not missing,
      "台数=%d｜轮号 %d 个：%s｜缺 %s" % (len(inst), len({r for v in inst.values() for r in v["rounds"]}),
                                    sorted({r for v in inst.values() for r in v["rounds"]}), missing or "无"))
kinds = {}
for nm in inst:
    kinds[pathlib.Path(nm).suffix] = kinds.get(pathlib.Path(nm), 0) + 1
NOTE.append("V1 类型分布：" + "｜".join("%s=%d" % kv for kv in sorted(kinds.items())))
sources = {nm: (SCRIPTS / nm).read_text(encoding="utf-8", errors="replace") for nm in inst}

# ---------- V2 语法活 + V3 入口档 ----------
syntax = {nm: syntax_of(nm, sources[nm]) for nm in sorted(inst)}
node = subprocess.run(["node", "--version"], capture_output=True, text=True)
HAVE_NODE = node.returncode == 0
mjs = [nm for nm in syntax if nm.endswith(".mjs")]
if HAVE_NODE:
    for nm in mjs:
        r = subprocess.run(["node", "--check", str(SCRIPTS / nm)], capture_output=True, text=True)
        syntax[nm] = "活" if r.returncode == 0 else "红:rc=%d" % r.returncode
else:
    NOTE.append("V2b node 取不到（%s）⇒ %d 台 .mjs 的语法轴记〔未测〕" % ((node.stderr or "").strip()[:40], len(mjs)))
check("V2 .py 语法轴：全部现读且逐台有结论（红必须逐台点名）",
      all(v in ("活", "未测") or v.startswith("红") for v in syntax.values()),
      "活 %d｜红 %d｜未测 %d" % (sum(1 for v in syntax.values() if v == "活"),
                            sum(1 for v in syntax.values() if v.startswith("红")),
                            sum(1 for v in syntax.values() if v == "未测")))
entry = {nm: ("argparse" if "add_argument" in t else
              "argv-only" if re.search(r"sys\.argv|process\.argv", t) else "无入口")
         for nm, t in ((nm, sources[nm]) for nm in sorted(inst))}
cnt = {}
for v in entry.values():
    cnt[v] = cnt.get(v, 0) + 1
NOTE.append("V3 入口档：argparse=%d｜argv-only=%d｜无入口=%d（S0''：本轮只有 argparse 档可安全起）"
            % (cnt.get("argparse", 0), cnt.get("argv-only", 0), cnt.get("无入口", 0)))

# ---------- V4 启动轴（本轮：0 台可安全起 ⇒ 记〔未测〕并申报） ----------
helpres = {}
if cnt.get("argparse", 0):
    env = {k: v for k, v in os.environ.items() if k.upper() not in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY")}
    for nm in sorted(inst):
        if entry[nm] != "argparse":
            continue
        p = SCRIPTS / nm
        cmd = ([sys.executable, str(p)] if p.suffix == ".py" else ["node", str(p)]) + ["--help"]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=20, cwd=str(ROOT), env=env)
            helpres[nm] = {"rc": r.returncode,
                           "usage": bool(re.search(r"usage[:：]|用法", (r.stdout or "") + (r.stderr or ""), re.I))}
        except subprocess.TimeoutExpired:
            helpres[nm] = {"rc": "timeout", "usage": False}
        except Exception as e:
            helpres[nm] = {"rc": type(e).__name__, "usage": False}
    touched = [str(p.relative_to(REPO)) for p, b in guard.items() if p.exists() and p.read_bytes() != b]
    newf = [str(p.relative_to(REPO)) for p in (DATA.glob("*") if DATA.exists() else []) if p not in guard]
    for p, b in guard.items():
        if p.exists() and p.read_bytes() != b:
            p.write_bytes(b)
    check("V4 副作用护栏：起 --help 期间 data/ 与两份 docs 字节零变动（有变已按字节还原）", not touched,
          "试跑 %d 台｜被碰过 %s" % (len(helpres), touched or "无"))
    check("V4b data/ 里没被新建出文件", not newf, "新增 %s" % (newf or "无"))
else:
    NOTE.append("V4 启动轴〔未测〕：现读 0 台带 argparse ⇒ 没有任何一台可以安全起"
                "（argv-only 起了＝跑正文）。这一格不是「都活着能跑」，是本轮测不了。")

# ---------- V5 接线 ----------
A = [pathlib.Path(r) / f for d in ("tests", "tests2") for r, _, fs in os.walk(REPO / d)
     for f in fs if f.endswith(".py")]
CFG = [p for p in REPO.rglob("*") if p.is_file()
       and p.suffix in (".yml", ".yaml", ".toml", ".ini", ".cfg", ".json")
       and all(x not in p.parts for x in ("node_modules", ".venv", "dist")) and p.name != "package-lock.json"]
DOCM = sorted(DOCS.glob("*.md")) + [REPO / "README.md"]


def rows_of(files):
    return [(str(p.relative_to(REPO)), i + 1, l) for p in files
            for i, l in enumerate(p.read_text(encoding="utf-8", errors="replace").split("\n"))]


stems = {nm.rsplit(".", 1)[0] for nm in inst}
acode, aprose = hits_of(stems, rows_of(A), True)
ccode, cprose = hits_of(stems, rows_of(CFG), True)
dcode, dprose = hits_of(stems, rows_of(DOCM), False)
NOTE.append("V5 检索集合现读：A 族 .py=%d 份｜配置=%d 份｜文档=%d 份｜stem=%d 个"
            % (len(A), len(CFG), len(DOCM), len(stems)))
NOTE.append("V5 命中：A 族 代码形 %d／散文形 %d｜配置 代码形 %d／散文形 %d｜文档（按域一律散文）代码形 %d／散文形 %d"
            % (len(acode), len(aprose), len(ccode), len(cprose), len(dcode), len(dprose)))
for x in (acode + aprose + ccode + cprose)[:8]:
    NOTE.append("   命中 %s:%d 仪器=%s｜%s" % x)
linked = {s for _, _, s, _ in acode + ccode}
doc_only = {s for _, _, s, _ in dcode + dprose} - linked
check("V5b 命中全部逐条申报（A 族/配置/文档都跑过，不是「没搜到」当「没有」）",
      len(A) > 0 and len(CFG) >= 0 and len(DOCM) > 0, "A=%d CFG=%d DOC=%d" % (len(A), len(CFG), len(DOCM)))
check("V5c 代码引用只可能来自可执行域（docs 命中一律不进 linked）", not dcode, "docs 代码形 %d 条" % len(dcode))
_ml = max((len(l), f, i) for f, i, l in rows_of(DOCM))
NOTE.append("V5e 按域判的原因（本轮现读）：仓内文档最长的一行＝%s:%d 共 %d 字——`clock:` 那一行把整段轮次历史"
            "写在同一条物理行里 ⇒ 「行内有没有代码 token」在 markdown 上根本不构成判据（run2 就是这么把 2 台"
            "只在文档里被点名的仪器判成「被引用」的）" % (_ml[1], _ml[2], _ml[0]))

# ---------- S3 固定反例（v29 跑前写死；run1/run2 没把它接成断言 ⇒ 这次接上） ----------
for s in sorted(doc_only)[:6]:
    NOTE.append("   S3 反例候选 %s：只在 docs 里被点过名（%s）⇒ 必须判「无引用」"
                % (s, next("%s:%d" % (f, i) for f, i, x, _ in (dcode + dprose) if x == s)))
check("S3 真实侧：每台「只有 docs 命中」的仪器都不在 linked（被引用）里",
      all(s not in linked for s in doc_only),
      "docs-only %d 台：%s｜linked %d 台：%s" % (len(doc_only), sorted(doc_only), len(linked), sorted(linked)))
check("S3 真实侧有反例可测（至少一台只在 docs 里被点名）", len(doc_only) >= 1, "docs-only %d 台" % len(doc_only))
s3_line = "跑 `输出/scripts/probe_r267_x.py` 采集读数（含 subprocess 字样）"
s3_md_code, s3_md_prose = hits_of({"probe_r267_x"}, [("docs\\RUNTIME_STATE.md", 4, s3_line)], False)
s3_py_code, s3_py_prose = hits_of({"probe_r267_x"}, [("tests2\\fake.py", 9, s3_line)], True)
check("S3 合成牙甲：同一行文本放 .md 必须判散文（run2 就是在这里判成了代码引用）",
      not s3_md_code and len(s3_md_prose) == 1, "代码 %d 散文 %d" % (len(s3_md_code), len(s3_md_prose)))
check("S3 合成牙乙：同一行文本放 .py（非注释）必须判代码引用",
      len(s3_py_code) == 1 and not s3_py_prose, "代码 %d 散文 %d" % (len(s3_py_code), len(s3_py_prose)))

# ---------- V5d (c) 证据留存轴（v29 S1(c)，run1/run2 漏实现，run3 补上） ----------
EV_FILES = [str(p) for d in (LOGS, SCR) if d.exists() for p in sorted(d.rglob("*")) if p.is_file()]
ev = {nm: evidence_of(nm.rsplit(".", 1)[0], sorted(inst[nm]["rounds"]), EV_FILES) for nm in sorted(inst)}
ev_strict = sum(1 for v in ev.values() if v[0] > 0)
ev_loose_only = sum(1 for v in ev.values() if v[0] == 0 and v[1] > 0)
ev_none = sum(1 for v in ev.values() if v[0] == 0 and v[1] == 0)
NOTE.append("V5d 证据留存：证据文件池 %d 份（已排除本探针 r270_*）｜严格（文件名含这台名）命中 %d 台｜"
            "只宽口径命中（文件名只有轮号）%d 台｜两口径都没有 %d 台"
            % (len(EV_FILES), ev_strict, ev_loose_only, ev_none))
t_empty = evidence_of("probe_r9999_zzz_no_such_thing", [9999], EV_FILES)
t_full = evidence_of("probe_r267_contradiction_coverage", [267],
                     EV_FILES + [r"C:\fake\out\_logs\probe_r267_contradiction_coverage.tooth.log"])
check("V6d 牙甲：名下没有任何产物的合成仪器必须判「无证据」", t_empty == (0, 0), repr(t_empty))
check("V6d 牙乙：同一台加上一个名下产物文件必须翻成「有证据」", t_full[0] >= 1, "strict=%d loose=%d" % t_full)
check("V6d 真实侧自证：三层互斥且逐台分完（严格命中＋只宽口径＋都没有 ＝ 台数）",
      ev_strict + ev_loose_only + ev_none == len(inst) and len(EV_FILES) > 0,
      "%d+%d+%d vs 台数 %d｜证据池 %d 份" % (ev_strict, ev_loose_only, ev_none, len(inst), len(EV_FILES)))

# ---------- V6 两颗植入牙（只喂分类器，一个字都不写） ----------
real_prose = aprose + cprose + dprose
check("V6a 有可翻面对象（至少一条散文命中）", bool(real_prose), "散文命中 %d 条" % len(real_prose))
if real_prose:
    s0 = real_prose[0][2]
    line0 = "#    名单＝本闸门自己判红时打印的 missing 集（生成器 `输出/scripts/%s.py` 产的）" % s0
    fake = '    subprocess.run([sys.executable, r"输出/scripts/%s.py"], check=True)' % s0
    b_code, b_prose = hits_of({s0}, [("FAKE_prose.py", 1, line0)])
    f_code, f_prose = hits_of({s0}, [("FAKE_code.py", 1, fake)])
    check("V6a 牙甲：注释形必须判「散文提及」（撤销基线）", not b_code and len(b_prose) == 1,
          "代码 %d 散文 %d" % (len(b_code), len(b_prose)))
    check("V6a 牙乙：同一台换成 subprocess 形必须翻成「代码引用」", len(f_code) == 1 and not f_prose,
          "代码 %d 散文 %d" % (len(f_code), len(f_prose)))
victim = sorted(inst)[0] if inst else None
if victim:
    src = sources[victim]
    broken = "def broken(:\n" + src
    check("V6b 牙甲：内存里把 %s 的源码改坏 ⇒ 语法轴必须落红" % victim,
          syntax_of(victim, broken).startswith("红"), syntax_of(victim, broken))
    check("V6b 牙乙：撤销植入必须回到真实结论（%s=%s）" % (victim, syntax[victim]),
          syntax_of(victim, src) == syntax[victim], "撤销后=%s" % syntax_of(victim, src))

# ---------- 分档（只用真实数据；植入结果不进分布。优先级见 S0'''：C → D → A → B） ----------
buckets, unmeasured = {}, []
for nm in sorted(inst):
    syn, stem = syntax[nm], nm.rsplit(".", 1)[0]
    h = helpres.get(nm)
    if syn == "未测":
        unmeasured.append(nm)
        continue
    if syn.startswith("红") or (h is not None and (h["rc"] != 0 or not h["usage"])):
        b = "C"
    elif ev[nm] == (0, 0):
        b = "D"
    elif stem in linked:
        b = "A"
    else:
        b = "B"
    buckets[nm] = b
dist = {}
for b in buckets.values():
    dist[b] = dist.get(b, 0) + 1
print("V6c 真实分档：A 活且被引用=%d｜B 活但无引用=%d｜C 跑不起来=%d｜D 无证据=%d｜台数=%d｜语法未测=%d"
      % (dist.get("A", 0), dist.get("B", 0), dist.get("C", 0), dist.get("D", 0), len(buckets), len(unmeasured)),
      flush=True)
NOTE.append("V6c 优先级申报：一台只落一档，顺序＝语法红/起不来⇒C，两口径产物都取不到⇒D，"
            "有可执行域代码引用⇒A，其余⇒B；语法未测 %d 台另列（不进四档，也不读成「坏了」）"
            % len(unmeasured))
NOTE.append("B 档里「真起过 --help」%d 台／「只到语法层」%d 台（启动轴见 V4 的〔未测〕申报）"
            % (len(helpres), dist.get("B", 0) - len(helpres)))

# ---------- V7 只读自证 ----------
after_docs = {p.name: sha(p) for p in WATCH_DOCS}
check("V7 仓内两份 docs sha256 跑前跑后逐字相等", before_docs == after_docs,
      "；".join("%s %s vs %s" % (k, v[:12], after_docs[k][:12]) for k, v in before_docs.items()))
after_out = snap([SCR, LOGS])
# 🔴 例外**按前缀申报**，不靠记名字：本探针自己这轮的读数/日志（`r270_*`）必然在跑的过程中被写，
#    其余任何文件（包括别的轮次的旧日志、别人的仪器）动了就是动了 ⇒ 判红。
diff = sorted(k for k in set(before_out) | set(after_out)
              if before_out.get(k) != after_out.get(k)
              and not os.path.basename(k).startswith("r270_"))
check("V7b 输出目录零变动（唯一例外＝本轮 r270_* 前缀的读数与日志，已按前缀申报）",
      not diff, "变动 %s" % ([os.path.relpath(x, str(ROOT)) for x in diff][:4] or "无"))
NOTE.append("V7b 例外名单实际命中：%s（只许是本轮 r270_* 前缀）"
            % sorted(os.path.basename(k) for k in set(after_out) - set(before_out)
                     if os.path.basename(k).startswith("r270_")))

RC = 3 if (len(screen) < 4 or len(inst) < 3) else (2 if FAIL else 0)
OUT.write_text(json.dumps({"denominator": len(screen), "screen": {str(k): v for k, v in screen.items()},
                           "dist": dist, "instruments": {
                               nm: {"rounds": sorted(v["rounds"]), "items": sorted(v["items"]),
                                     "syntax": syntax[nm], "entry": entry[nm],
                                     "help": helpres.get(nm), "evidence_strict": ev[nm][0],
                                     "evidence_loose": ev[nm][1], "bucket": buckets.get(nm, "未测")}
                               for nm, v in sorted(inst.items())},
                           "a_count": len(A), "cfg_count": len(CFG), "doc_count": len(DOCM),
                           "code_hits": acode + ccode + dcode, "prose_hits": real_prose[:60],
                           "linked_stems": sorted(linked), "docs_only_stems": sorted(doc_only),
                           "evidence_files": len(EV_FILES),
                           "evidence_axis": {"strict_hit_items": ev_strict,
                                              "loose_only_hit_items": ev_loose_only,
                                              "no_evidence_items": ev_none},
                           "liveness_axis": "未测（0 台可安全起）"
                           if not helpres else "部分实测", "notes": NOTE},
                          ensure_ascii=False, indent=1), encoding="utf-8")
print("申报：" + chr(10) + chr(10).join(NOTE), flush=True)
print("读数落 %s" % OUT, flush=True)
verdict = {0: "读数成立", 2: "尺子/自证不过", 3: "样本太小，这份分布不充当读数"}[RC]
print("判读：LIVE_RC=%d（%s）" % (RC, verdict), flush=True)
sys.exit(RC)
