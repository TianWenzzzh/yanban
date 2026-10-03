# -*- coding: utf-8 -*-
"""轮 273 · S1：把轮 272 那 6 个「改反了没人拦」的侧拆成四档——是断言真不承重，还是**本轮根本没跑到**。

为什么量这个（不另起一把尺）：轮 272 每枚植入只跑了两条命令——`-k <函数名>`（cmd_t）与整文件跑（cmd_w），
而**两条都只指一个文件**；可该键的断言面在 A 族里可能横跨好几个文件。
⇒ 轮 272 那句「两侧都无人拦」有可能是**仪器侧视野窄**（没跑到），不是判据侧没人拦。这正是自家公开过的天花板①。

取数唯一来源＝现役仪器的存档（教训出在轮 272 复测键集 6≠12）：
  输出/_scratch/r272_gate_bites.json —— rows（cmd_t／cmd_w／rc_t／own_red／alias_red／unrelated）＋own_funcs／alias_funcs／decorative／both_sides_red
  输出/_scratch/r272_deep_shape.json —— entry_hits（键 → 盘上 (file, line, func) 逐条）＝「这个键的断言面横跨几份文件」的权威来源

判据（跑前写死；红了只改取数、不放宽判据）：
  W1 每侧现读四个事实：n_face_files（该键断言面涉及的文件数）／n_targeted（cmd_t∪cmd_w 实际跑过的文件数）
     ／collected（**现跑** `--collect-only -q` 用同一条 `-k` 表达式采到的节点数）／collected∩面名。
  W2 四档**互斥**，按 C→D→B→A 优先序判（同一侧只落一档，防重复计数）：
     C「一根都没跑到」＝collected∩面名 为空；
     D「只跑到一部分」＝n_targeted < n_face_files（其余文件里的断言本轮没跑）；
     B「跑到但红在别处」＝覆盖齐、own_red∪alias_red 空、unrelated 非空；
     A「跑到且没红」＝覆盖齐且 own_red∪alias_red 与 unrelated 全空。
  W3 🔴 恒等式：装饰侧四档相加＝装饰侧数；全 24 侧四档相加＝24。不成立＝尺子漏数或重复数。
  W4 牙·甲（可达性）：把 `-k` 换成盘上不存在的名字 ⇒ collected 必须＝0 且必须落 C（证明 C 不是空档）。
  W5 牙·乙（真东西不许判成 C）：取 both_sides_red 任一键，其 cmd_t 现跑采集∩面名必须 ≥1；判成 C ⇒ 尺子对真东西是瞎的。
  W6 牙·丙（跨文件必须报未跑条数）：凡 n_targeted<n_face_files 的侧必须落 D，且印出差集里未跑的断言条数。
  W7 🔴 只读自证：`mentor.py`＋被跟踪的 `data/yanban.db`＋A 族全部 .py 的 sha256 **跑前/跑后**逐字相等；
     输出目录除本轮 `r273_*` 前缀外零变动。
判线（跑前写死，两头都不许静默选）：
  · 某侧落 **C 或 D** ⇒ 轮 272 那句「该侧无人拦」当场改口成「本轮没测到」，未决 47 里该键从「装饰」降级为「未证」，
    并写明是仪器视野窄（只跑一个文件）造成的；🔴 这不放宽任何判据，改的是结论强度。
  · 全部侧落 **A/B** ⇒ 「pin 在场≠断言承重」成立到底，未决 47 措辞保持，S2（跨文件补跑）就没必要做。
  · 两种结果都不动产品代码、不新增用例、不新增闸门。
RC 语义：0＝读数成立（W3 恒等式过、W4/W5/W6 三颗牙开火、W7 只读自证过）／
  2＝恒等式不过／W4 的 C 不可达／W5 把真在场的面判成 C／W6 有跨文件却没落 D 或没报未跑条数／W7 有任何一份文件变了／
  3＝装饰侧 <3（样本太小，这份拆法不充当读数）。
"""
import hashlib
import json
import re
import subprocess
import sys
import pathlib

ROOT = pathlib.Path("E:/AIC智能体迁移包")
REPO = ROOT / "code" / "yanban"
PY = REPO / ".venv" / "Scripts" / "python.exe"
SCR = ROOT / "输出" / "_scratch"
LOGS = ROOT / "输出" / "_logs"
DOCS = REPO / "docs"
FAKE_KEXPR = "_r273_no_such_fn"
FAIL = []


def chk(name, ok, detail=""):
    print(("✅ " if ok else "🔴 ") + name + ("｜" + detail if detail else ""), flush=True)
    if not ok:
        FAIL.append(name)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def watch_set():
    ps = [REPO / "companion/conversation/mentor.py", REPO / "data/yanban.db"]
    ps += [q for d in ("tests", "tests2") for q in (REPO / d).rglob("*.py") if q.is_file()]
    return {str(q): sha(q) for q in ps}


BEFORE = watch_set()                                   # W7 跑前
BEFORE_DIR = {p.name: sha(p) for p in (SCR.parent / "_logs").glob("r272_*") }

B = json.loads((SCR / "r272_gate_bites.json").read_text(encoding="utf-8"))
D = json.loads((SCR / "r272_deep_shape.json").read_text(encoding="utf-8"))
KEYS = B["keys"]
rows = {(r["key"], r["side"]): r for r in B["rows"] if r["side"] != "等价改写"}
DEC = [tuple(x) for x in B["decorative"]]
BOTH = B["both_sides_red"]
N_SIDE = len(rows)
chk("W0 存档齐形：键 %d／方向侧 %d＝2×键数／装饰侧 %d≥3（否则 RC=3）" % (len(KEYS), N_SIDE, len(DEC)),
    N_SIDE == 2 * len(KEYS) and len(DEC) >= 3 and all(k in rows for k in DEC),
    "SAFE %d｜both_sides_red %d" % (B["safe_implants"], len(BOTH)))

HITS = {k: [tuple(h) for h in D["entry_hits"].get(k, [])] for k in KEYS}
face_names = {k: set(f for _, _, f in HITS[k]) for k in KEYS}
face_files = {k: set(f for f, _, _ in HITS[k]) for k in KEYS}
chk("W0 每键断言面 ≥1 条（空集＝三面并集没接上，后面全部作废）",
    all(len(face_names[k]) >= 1 for k in KEYS),
    "最少 %d 条｜最多 %d 条" % (min(len(v) for v in face_names.values()), max(len(v) for v in face_names.values())))
miss_of = {k: sorted(set(B["own_funcs"].get(k, [])) - face_names[k]) for k in KEYS}
print("W0 对账申报：own_funcs 里不在 entry_hits 面名集内的（逐键）：%s"
      % {k: v for k, v in miss_of.items() if v}, flush=True)

CACHE = {}


def collect(kexpr, files):
    key = (kexpr, tuple(files))
    if key in CACHE:
        return CACHE[key]
    cmd = [str(PY), "-m", "pytest", "-q", "-p", "no:cacheprovider", "--collect-only"] + list(files)
    if kexpr:
        cmd += ["-k", kexpr]
    r = subprocess.run(cmd, cwd=str(REPO), capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    ids = [l.strip() for l in out.splitlines() if "::" in l and re.match(r"^(tests|tests2|companion)", l.strip())]
    # 🔴 首跑挂在自家口径上：`-q --collect-only` 的末行是 `1/143 tests collected (142 deselected…)`，
    #    斜杠**前**才是被 `-k` 选中的条数；我原先的 `(\d+) tests? collected` 抓到的是 143（过滤前的全量）。
    m2 = re.search(r"(\d+)/(\d+) tests? collected", out)
    m1 = re.search(r"(\d+) tests? collected", out)
    if m2:
        sel, tot = int(m2.group(1)), int(m2.group(2))
    elif "no tests collected" in out:
        sel, tot = 0, 0
    else:
        sel = int(m1.group(1)) if m1 else None
        tot = sel
    names = set(i.split("::", 1)[1].split("[")[0].strip() for i in ids)
    res = (len(ids), sel, tot, names, " ".join(cmd), r.returncode)
    CACHE[key] = res
    return res


def kexpr_of(cmd):
    parts = cmd.split(" -k ")
    return parts[-1].strip() if len(parts) > 1 else ""


def classify(k, side):
    r = rows[(k, side)]
    targeted = sorted(set(re.findall(r"tests2[\\/][\w.\-]+\.py", r["cmd_t"])
                          + re.findall(r"tests2[\\/][\w.\-]+\.py", r["cmd_w"])))
    ke = kexpr_of(r["cmd_t"])
    n, sel, tot, names, cmd, crc = collect(ke, targeted)
    inter = sorted(names & face_names[k])
    red_face = sorted(set(r["own_red"]) | set(r["alias_red"]))
    missed = sum(1 for f_, l_, nm in HITS[k] if f_ not in targeted)
    if not inter:
        bucket = "C"
    elif len(targeted) < len(face_files[k]):
        bucket = "D"
    elif r["unrelated"]:
        bucket = "B"
    else:
        bucket = "A"
    chk("W1 采集自证：节点行数＝末行选中数（`%s`/%s，跑 pytest RC=%d）" % (k, side, crc),
        sel is not None and n == sel, "节点 %d／选中 %s／该文件全量 %s" % (n, sel, tot))
    return dict(key=k, side=side, bucket=bucket, n_face_files=len(face_files[k]),
                n_face_hits=len(HITS[k]), n_targeted=len(targeted), collected=n,
                collected_total=tot, n_inter=len(inter), inter=inter, red_face=red_face,
                unrelated=sorted(r["unrelated"]),
                missed_hits=missed, targeted=targeted, face_files=sorted(face_files[k]), cmd=cmd)


WATCH = {}
for k, side in sorted(rows):
    WATCH["%s/%s" % (k, side)] = classify(k, side)
for nm in sorted(WATCH):
    v = WATCH[nm]
    print("W2 %-28s → %s｜面文件 %d／跑到 %d｜采集 %d∩面 %d｜面内红 %d｜无关红 %d｜未跑命中 %d"
          % (nm, v["bucket"], v["n_face_files"], v["n_targeted"], v["collected"], v["n_inter"],
             len(v["red_face"]), len(v["unrelated"]), v["missed_hits"]), flush=True)

cnt_all, cnt_dec = {}, {}
for nm, v in WATCH.items():
    cnt_all[v["bucket"]] = cnt_all.get(v["bucket"], 0) + 1
    if tuple(nm.split("/")) in DEC:
        cnt_dec[v["bucket"]] = cnt_dec.get(v["bucket"], 0) + 1
chk("W3 恒等式：装饰侧四档相加＝%d" % len(DEC), sum(cnt_dec.values()) == len(DEC), str(cnt_dec))
chk("W3 恒等式：全部方向侧四档相加＝%d" % N_SIDE, sum(cnt_all.values()) == N_SIDE, str(cnt_all))

one_file = sorted({f for v in WATCH.values() for f in v["targeted"]})[:1]
n0, s0, t0, _, cmd0, _ = collect(FAKE_KEXPR, one_file)
chk("W4 牙·甲：假 `-k` 选中 0 条 ⇒ C 档可达", n0 == 0 and s0 == 0,
    "节点 %d／选中 %s／全量 %s｜%s" % (n0, s0, t0, cmd0))
pos = sorted(BOTH)[0]
pvs = [WATCH["%s/%s" % (pos, s)] for s in ("恒不判", "恒判")]
chk("W5 牙·乙：真两侧键 `%s` 两侧采集∩面名都 ≥1 且都不落 C" % pos,
    all(v["n_inter"] >= 1 and v["bucket"] != "C" for v in pvs),
    "∩ %s／档 %s" % ([v["n_inter"] for v in pvs], [v["bucket"] for v in pvs]))
span = [v for v in WATCH.values() if v["n_targeted"] < v["n_face_files"]]
chk("W6 牙·丙：凡横跨多文件的侧都落 D 且报了未跑命中条数（共 %d 侧跨文件）" % len(span),
    all(v["bucket"] == "D" and v["missed_hits"] > 0 for v in span),
    "落 D %d／报了条数的 %d" % (sum(1 for v in span if v["bucket"] == "D"),
                                sum(1 for v in span if v["missed_hits"] > 0)))

AFTER = watch_set()
bad = [p for p in BEFORE if BEFORE[p] != AFTER.get(p)]
chk("W7 只读自证：mentor.py＋被跟踪库＋A 族全部 .py 的 sha256 跑前跑后逐字相等", not bad,
    "变了 %s" % [p.split("yanban")[-1] for p in bad])
after_dir = {p.name: sha(p) for p in (SCR.parent / "_logs").glob("r272_*")}
chk("W7b 上一轮的 r272_* 读数文件本轮没被改过", BEFORE_DIR == after_dir,
    "差 %s" % ([n for n in BEFORE_DIR if BEFORE_DIR[n] != after_dir.get(n)] or "无"))

RC = 3 if len(DEC) < 3 else (2 if FAIL else 0)
(SCR / "r273_three_way.json").write_text(json.dumps(
    {"rows": WATCH, "bucket_all": cnt_all, "bucket_decorative": cnt_dec, "decorative": [list(x) for x in DEC],
     "both_sides_red": BOTH, "keys": KEYS, "fake_kexpr": FAKE_KEXPR, "rc_declared": RC},
    ensure_ascii=False, indent=1), encoding="utf-8")
dec_rows = {nm: WATCH[nm]["bucket"] for nm in WATCH if tuple(nm.split("/")) in DEC}
print("分档汇总：全侧 %s｜装饰侧 %s" % (cnt_all, cnt_dec), flush=True)
print("装饰侧逐档：%s" % dec_rows, flush=True)
print("跨文件（D 型）侧数：%d｜其未跑命中条数合计：%d"
      % (len(span), sum(v["missed_hits"] for v in span)), flush=True)
print("读数落 %s" % (SCR / "r273_three_way.json"), flush=True)
if RC == 3:
    print("判读：THREE_RC=3（装饰侧 <3，这份拆法不充当读数）"); sys.exit(3)
if RC == 2:
    print("判读：THREE_RC=2（恒等式／三颗牙／只读自证不过）"); sys.exit(2)
print("判读：THREE_RC=0（读数成立）"); sys.exit(0)
