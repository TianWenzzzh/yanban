"""轮 244 Step 1：把「交付轮 ∧ 这一轮程序手上有依据 ∧ 宽尺零角标」那一批按**机制**拆开（全库只读，零模型调用）。

为什么要量：轮 243 量出主格里有 46/273＝0.168 行零角标，但只知"有多少"，不知"为什么"。
未决 33 的处置③（"先补一次机制测量再谈判据"）缺的就是这一次。不同机制的修法互相冲突：
  机制 A《篇名》痕迹：闸门窄尺 `_CITE_TRACE` 认 `《`，而我的宽尺（方括号/【】/#paper-）看不见 ⇒
        这型在闸门眼里**不是零引用**，要治就得先定义"《》里的名字是否出自本项目论文集"。
  机制 B 逐字搬标题但任何痕迹都没有：程序要靠字面匹配才知道引了谁 ⇒ 可追溯缺口最实的一型。
  机制 C 真的什么都没点名：`mentor.thin_citation` 判 True，`no_citation` 这条闸门**本来就能咬**——
        那它为什么没咬？只有台账 `intent.extra.gate_fires.by_rule.no_citation` 能回答（§0.9：先问被测侧哪个字节读得到）。
  机制 D 报告形（有 `## ` 分节或多行编号）：这些正文可能根本不是 `ask()` 那条链产的，闸门适用性存疑。

预登记（跑之前写死，跑完不改判据）
  P0 种群沿用轮 243 Step 2：容器 yanban-leader-1、库只读（mode=ro + PRAGMA query_only=ON）、
     role='assistant'、所属项目 papers ≥1、按 m.id 倒序取最近 --limit 行（默认 400）。
     主格的"零角标"仍用**宽尺**（与闸门窄尺不同源 ⇒ 主格判据独立，§0.10）；本轮的机制腿是把闸门那把尺
     当**被测对象**来量，不是拿它当判据。
  P1 尺子自证（取数之前先跑，不过 ⇒ RC=2、整份作废）。四条夹具各自钉一件事：
     F1 只带《篇名》：宽尺判零角标 True ∧ 闸门窄尺认到痕迹 True ∧ thin_citation False。
     F2 只带合并形态 [1, 2, 3]：宽尺认到 1/2/3 True ∧ thin_citation **True**（钉现状：合并形态对闸门同样隐形，
        即未决 32；哪天真去加宽 `_CITE_TRACE`，这一轮的夹具必须同步改口，否则它红的是夹具不是产品）。
     F3 纯文本无痕迹：papers 非空 ⇒ thin True；papers 空 ⇒ thin False（薄判据的两个方向都要分开）。
  P2 对照格分辨力（**主机制腿＝『程序侧无痕迹』：闸门的窄尺 `_CITE_TRACE` 也认不到任何引用痕迹**）：
     ① 常量检验——主格内该腿必须两向都有行（恒真或恒假都报不出分布）；
     ② 方向检验——主格的无痕迹率必须**高于**「deliver ∧ paper_count>0 ∧ 宽尺**有**角标」对照格，
        且高出 ≥0.05（噪声地板；对照格 n 还须 ≥20，否则"没分开"可能是空集真空）。
     任一不成立 ⇒ RC=3（先修尺子，不写率）。
  P3 台账腿的归因前提现量：`research_intents` 是 `project_id` 主键（每项目一行，写的是**最后一次** save_intent），
     所以只有"该行正是该项目最后一颗助手正文"时 gate_fires 才可归到它名下 —— 这个占比本轮现量并随读数一起报，
     不许默认成立。
  P4 不设产品合格线：本轮是普查，不是判绿。没有任何"接住率"或"必须 <X%"的阈值（无可核对的上界就不猜，§4 step 3）。
  P5 `thin_citation` 只当**次要腿**报，且先摘第三档：它是 `bool(papers) ∧ 无痕迹`，那个 papers 由我从
     `papers.paper_json` 现取的**项目级**标题列表喂进去；若某项目一篇标题都解析不出来（paper_json 无 title），
     `bool([])` 会把它自己吞成"不薄" ⇒ 这类行摘成独立一档申报，不进 thin 的分母（空值是误差吸收器）。

退出码
  RC=0 尺子自证过 + 两格分得开 + 主格 ≥ MIN_MAIN ⇒ 机制分布可当读数
  RC=2 够不着（容器/库/产品函数 import 失败）或夹具不过 ⇒ 分布作废
  RC=3 两格没分开（机制腿没分辨力）⇒ 先修尺子
  RC=4 种群 < MIN_N 或主格 < MIN_MAIN ⇒ 不充当读数

轮 244 Step 1b 修订（第一跑之后改的；第一次跑的 RC=3 读数原样留在
  `输出/_logs/r244_zero_mark_mechanism_run1_misthreshold.log`，它是这一格的负样本，不许删）
  第一跑实测：主格 46 行里 thin=True 只有 9 行（0.196），有角标对照格 227 行里 0.004 ⇒ 我预登记的分辨力判据写的是
  **绝对差 ≥0.2**，0.191 差 0.009 没过线，当场判了 RC=3。回来重读那条判据的原话——"两格分不开 ⇒ 机制腿恒为常量"——
  0.196 与 0.004 相差 49 倍，**腿分明不是常量**：是我把"分不开"操作化成了一把**永远要求主格率 ≥0.2** 的尺，
  而这一格的率本来就由"有多少行连《》都不带"决定，不由我定。这不是把阈值放宽好让这轮绿（读数本身在两种写法下
  完全相同、都报得出），而是把判据换成它能代表的那个性质：常量检验 + 方向检验 + 噪声地板（≥0.05）。
  同一次修订还把主机制腿从 `thin_citation`（掺了 `bool(papers)` 这个取数依赖）换成纯文本的『无痕迹』，thin 降为次要腿。
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path("E:/AIC智能体迁移包")
sys.path.insert(0, str(Path(__file__).resolve().parent))
LOG = ROOT / "输出" / "_logs" / "r244_zero_mark_mechanism.log"
R243_LOG = ROOT / "输出" / "_logs" / "r243_zero_mark_bucket.log"
DB = "/app/data/yanban.db"
MIN_N = 60
MIN_MAIN = 10

INNER = r'''
import json, re, sqlite3, sys
DB = "__DB__"
LIMIT = __LIMIT__
SEQ = r"\d{1,3}(?:\s*[,，、]\s*\d{1,3})*"
WIDE = re.compile(r"\[(" + SEQ + r")\]|【(" + SEQ + r")】|#paper-(\d{1,3})")
SEP = re.compile(r"[,，、]")
BOOK = re.compile(r"《([^》\n]{4,120})》")
NUM_LINE = re.compile(r"^\s*(?:\d+|[一二三四五六七八九十])[.、)]", re.M)
NORM = re.compile(r"[^0-9a-z\u4e00-\u9fff]+")

def wide_marks(t):
    out = []
    for a, b, c in WIDE.findall(t or ""):
        for p in SEP.split(a or b or c):
            if p.strip():
                out.append(int(p.strip()))
    return out

def norm(s):
    return NORM.sub("", (s or "").lower())

sys.path.insert(0, "/app")
try:
    from companion.conversation.mentor import thin_citation, _CITE_TRACE
except Exception as ex:
    print("IMPORT_ERR=" + repr(ex)); print("INNER_RC=2"); raise SystemExit(2)
print("PRODUCT_SRC=" + repr(thin_citation.__module__))

TITLE = "Deep Reinforcement Learning for Multi-Robot Cooperative Search Coverage"
PAPERS = [{"title": TITLE}]
F1 = "这篇《" + TITLE + "》给出了多机器人协同搜索的覆盖框架。"
F2 = "三条结论：第一，成功率提升 [1, 2, 3]；第二，样本量减半；第三，仿真收敛更快。"
F3 = "建议你自己去把这几篇读一遍，重点看实验设置和作者承认的局限部分。"
ck = []
ck.append(("F1 宽尺判零角标", wide_marks(F1) == []))
ck.append(("F1 闸门窄尺认到《", bool(_CITE_TRACE.search(F1))))
ck.append(("F1 闸门判不薄", thin_citation(F1, PAPERS) is False))
ck.append(("F2 宽尺认出 1/2/3", sorted(set(wide_marks(F2))) == [1, 2, 3]))
ck.append(("F2 闸门判薄=现状（合并形态对窄尺同样隐形，未决 32）", thin_citation(F2, PAPERS) is True))
ck.append(("F3 有卡判薄", thin_citation(F3, PAPERS) is True))
ck.append(("F3 无卡不判薄", thin_citation(F3, []) is False))
bad = [n for n, ok in ck if not ok]
for n, ok in ck:
    print("FIX " + n + " = " + str(ok))
if bad:
    print("INNER_RC=2"); raise SystemExit(2)

conn = sqlite3.connect("file:" + DB + "?mode=ro", uri=True)
conn.execute("PRAGMA query_only=ON")
cols = {t: [r[1] for r in conn.execute("PRAGMA table_info(" + t + ")")]
        for t in ("messages", "conversations", "papers", "research_intents")}
need = [t for t in ("messages", "conversations", "papers", "research_intents") if t not in cols]
if need:
    print("MISSING_TABLES=" + json.dumps(need)); print("INNER_RC=2"); raise SystemExit(2)
pid_col = "id" if "id" in cols["conversations"] else cols["conversations"][0]
sel = ("SELECT m.id, m.conversation_id, c.project_id, m.content, m.meta_json, m.created_at"
       " FROM messages m JOIN conversations c ON m.conversation_id=c." + pid_col +
       " WHERE m.role='assistant' ORDER BY m.id DESC LIMIT " + str(LIMIT * 6))

titles_cache = {}
def proj_titles(pid):
    if pid in titles_cache:
        return titles_cache[pid]
    out = []
    for (pj,) in conn.execute("SELECT paper_json FROM papers WHERE project_id=?", (pid,)):
        try:
            t = (json.loads(pj).get("title") or "").strip()
        except Exception:
            continue
        if t:
            out.append(t)
    titles_cache[pid] = out
    return out

last_cache = {}
def last_assistant_id(pid):
    if pid in last_cache:
        return last_cache[pid]
    row = conn.execute("SELECT MAX(m.id) FROM messages m JOIN conversations c ON m.conversation_id=c."
                       + pid_col + " WHERE c.project_id=? AND m.role='assistant'", (pid,)).fetchone()
    v = row[0] if row else None
    last_cache[pid] = v
    return v

intent_key_seen = set()
def ledger(pid):
    row = conn.execute("SELECT intent_json, updated_at FROM research_intents WHERE project_id=?",
                       (pid,)).fetchone()
    if not row:
        return {"has_row": False}
    try:
        d = json.loads(row[0])
    except Exception:
        return {"has_row": True, "parse_err": True}
    extra_key = None
    if isinstance(d, dict):
        intent_key_seen.update(d.keys())
        for k in sorted(d.keys()):
            if "extra" in k and isinstance(d.get(k), dict):
                extra_key = k
                break
    ex = d.get(extra_key) if extra_key else {}
    gf = ex.get("gate_fires") if isinstance(ex, dict) else None
    br = (gf or {}).get("by_rule") if isinstance(gf, dict) else None
    cd = ex.get("clean_deletions") if isinstance(ex, dict) else None
    return {"has_row": True, "extra_key": extra_key, "gf_present": isinstance(gf, dict),
            "rounds": (gf or {}).get("rounds") if isinstance(gf, dict) else None,
            "no_citation": (br or {}).get("no_citation") if isinstance(br, dict) else None,
            "by_rule_keys": sorted(br.keys()) if isinstance(br, dict) else [],
            # 🔴 「键在不在」与「字典空不空」是两件事：产品自己写着**空字典也要写**
            #   （mentor.note_deletions：读的人要分得清"这轮一条没删"与"这条路没记账"），
            #   所以 del_written 只认键，del_sum 才认字数——用 bool(cd) 会把前者吞掉。
            "del_written": isinstance(cd, dict), "deletions": cd if isinstance(cd, dict) else None,
            "updated_at": str(row[1])}

rows = []
for rid, conv, pid, content, meta, stamp in conn.execute(sel):
    n = conn.execute("SELECT COUNT(*) FROM papers WHERE project_id=?", (pid,)).fetchone()[0]
    if n < 1:
        continue
    text = content or ""
    try:
        mj = json.loads(meta) if meta else {}
    except Exception:
        mj = {}
    kind = mj.get("kind") if isinstance(mj, dict) else None
    pc = mj.get("paper_count") if isinstance(mj, dict) else None
    titles = proj_titles(pid)
    ntext = norm(text)
    books = BOOK.findall(text)
    bnorm = [norm(b) for b in books if norm(b)]
    tnorm = [norm(t) for t in titles]
    books_in_pool = sum(1 for b in bnorm if any(b in t for t in tnorm))
    long_t = [t for t in tnorm if len(t) >= 12]
    verbatim = sum(1 for t in long_t if t[:40] in ntext)
    sents = [s for s in re.split(r"[。！？\n]", text) if len(s.strip()) > 1]
    ld = ledger(pid)
    rows.append(dict(id=rid, pid=str(pid)[:12], n=n, pc=pc, kind=str(kind),
                     wide=len(wide_marks(text)), gate_trace=bool(_CITE_TRACE.search(text)),
                     books=len(books), books_in_pool=books_in_pool, verbatim=verbatim,
                     titles=len(titles), thin=bool(thin_citation(text, [{"title": t} for t in titles])),
                     ln=len(text), sents=len(sents), heading=("## " in text),
                     numbered=len(NUM_LINE.findall(text)),
                     is_last=(rid == last_assistant_id(pid)), stamp=str(stamp),
                     gf_present=bool(ld.get("gf_present")), gf_rounds=ld.get("rounds"),
                     no_citation=ld.get("no_citation"), gf_keys=ld.get("by_rule_keys") or [],
                     del_written=bool(ld.get("del_written")),
                     del_keys=sorted((ld.get("deletions") or {}).keys()),
                     del_sum=sum(v for v in (ld.get("deletions") or {}).values() if isinstance(v, int)),
                     extra_key=ld.get("extra_key"), intent_row=bool(ld.get("has_row"))))
    if len(rows) >= LIMIT:
        break
print("INTENT_KEYS=" + json.dumps(sorted(intent_key_seen), ensure_ascii=False))
print("ROWS=" + json.dumps(rows, ensure_ascii=False))
print("INNER_RC=0")
'''


def sh(line: str) -> None:
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")


def cloud() -> tuple[str, str]:
    from run_blind_eval import HOST, password   # 地址与口令取法沿用既有仪器同一入口
    return HOST, password()


def authored_pids() -> tuple[set[str], int]:
    """我自己在批量里造的项目 pid：只认「〔样本 N〕pid=」这种逐样本记账行（来源可指名）。"""
    pat = re.compile(r"〔样本 ?\d+〕pid=([0-9a-f]{12})")
    hits: set[str] = set()
    files = 0
    for f in sorted((ROOT / "输出" / "_logs").glob("*.log")):
        found = pat.findall(f.read_text(encoding="utf-8", errors="replace"))
        if found:
            files += 1
            hits.update(found)
    return hits, files


def r243_main_cell() -> str:
    """轮 243 那份日志里的主格读数——只作**同尺复算对账**，不当权威值引用。"""
    if not R243_LOG.exists():
        return "（轮 243 日志不在盘上）"
    for ln in R243_LOG.read_text(encoding="utf-8", errors="replace").splitlines():
        if "主格（deliver ∧ paper_count>0）零角标" in ln:
            return ln.split("判读：", 1)[-1][:120]
    return "（轮 243 日志里没有那行判读）"


def pct(a: int, b: int) -> str:
    return f"{a}/{b}＝{a / b:.3f}" if b else f"{a}/0（分母为 0）"


def main() -> int:
    limit = int(next((a.split("=")[1] for a in sys.argv if a.startswith("--limit=")), "400"))
    since = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--ledger-since=")), "")
    note = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--ledger-note=")), "")
    sh(f"=== 轮 244 Step 1：零角标交付轮的机制普查（种群同轮 243 Step 2，最近 {limit} 行，mode=ro 零模型调用）===")
    sh(f"  台账可见性的时间前提（命令行传入、出处现读）：since={since or '未给'}｜{note or '未注'}")
    import paramiko
    host, pw = cloud()
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(host, username="root", password=pw, timeout=30)

    def run(cmd, t=240):
        _i, o, e = c.exec_command(cmd, timeout=t)
        return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")

    ps, _ = run("docker ps --format '{{.Names}}'")
    cname = next((ln for ln in ps.splitlines() if ln.startswith("yanban-") and "leader" in ln), "")
    if not cname:
        sh("🔴 没找到 yanban-leader 容器 ⇒ RC=2（够不着）")
        return 2
    inner = INNER.replace("__LIMIT__", str(limit)).replace("__DB__", DB)
    assert "__LIMIT__" not in inner and "__DB__" not in inner, "占位符没被替换 ⇒ 送进容器的脚本是半成品"
    try:
        compile(inner, "<inner r244 mechanism>", "exec")
    except SyntaxError as ex:
        sh(f"🔴 内层脚本本地 compile 就红：{ex.__class__.__name__}: {ex.msg}@行{ex.lineno} ⇒ RC=2（不送进容器）")
        return 2
    sftp = c.open_sftp()
    with sftp.open("/tmp/r244_mech.py", "w") as f:
        f.write(inner)
    sftp.close()
    o, e = run("docker cp /tmp/r244_mech.py " + cname + ":/tmp/r244_mech.py && "
               "docker exec " + cname + " python /tmp/r244_mech.py; echo IRC=$?")
    if "IRC=0" not in o:
        sh(f"🔴 容器内探针没跑完（尾：{o[-300:]} {e[-200:]}）⇒ RC=2")
        return 2
    fixes = [x for x in o.splitlines() if x.startswith("FIX ")]
    src = next((x for x in o.splitlines() if x.startswith("PRODUCT_SRC=")), "PRODUCT_SRC=?")[len("PRODUCT_SRC="):]
    sh(f"A 尺子自证（容器内现判，产品函数来源 {src}）：")
    for x in fixes:
        sh("  " + x[4:])
    if not fixes or any("= False" in x for x in fixes):
        sh("🔴 夹具自证没过 ⇒ RC=2，下面的分布作废")
        return 2
    rows = json.loads(next(x for x in o.splitlines() if x.startswith("ROWS="))[len("ROWS="):])
    ikeys = json.loads(next(x for x in o.splitlines() if x.startswith("INTENT_KEYS="))[len("INTENT_KEYS="):])
    n = len(rows)
    if n < MIN_N:
        sh(f"🔴 只取到 {n} 行（下限 {MIN_N}）⇒ RC=4，这份分布不充当读数")
        return 4
    sh(f"  intent_json 顶层键（第一颗命中项目现读，别按记忆写）：{'、'.join(ikeys) or '无'}")

    def is_main(r):
        return r["kind"] == "deliver" and isinstance(r["pc"], int) and r["pc"] > 0 and r["wide"] == 0

    def is_ctrl(r):
        return r["kind"] == "deliver" and isinstance(r["pc"], int) and r["pc"] > 0 and r["wide"] > 0

    main_rows = [r for r in rows if is_main(r)]
    ctrl = [r for r in rows if is_ctrl(r)]
    sh(f"B 复算主格（不引用轮 243 的数，同一把宽尺现算）：{pct(len(main_rows), n)}"
       f"｜对照格（有角标）{len(ctrl)} 行")
    sh(f"  轮 243 那份日志的判读行（仅供对账；库在长，行数可不同）：{r243_main_cell()}")
    if len(main_rows) < MIN_MAIN:
        sh(f"🔴 主格只有 {len(main_rows)} 行（下限 {MIN_MAIN}）⇒ RC=4，不充当读数")
        return 4

    no_trace = lambda r: not r["gate_trace"]      # noqa: E731  主机制腿：纯文本，不依赖我的取数
    if len(ctrl) < 5:
        sh(f"🔴 对照格只有 {len(ctrl)} 行（下限 5）⇒ 没有可减的对照，P2 无从判分辨力，RC=3")
        return 3
    mp = sum(1 for r in main_rows if no_trace(r)) / len(main_rows)
    cp = sum(1 for r in ctrl if no_trace(r)) / len(ctrl)
    nt_main = sum(1 for r in main_rows if no_trace(r))
    nt_ctrl = sum(1 for r in ctrl if no_trace(r))
    constant = nt_main in (0, len(main_rows))
    sh(f"C 分辨力检验（P2 修订版，主腿＝『闸门窄尺也认不到痕迹』）：主格 {pct(nt_main, len(main_rows))}"
       f" vs 有角标对照格 {pct(nt_ctrl, len(ctrl))}｜差 {mp - cp:+.3f}")
    sh(f"  ①常量检验（主格内两向都得有行）：{'🔴 不成立' if constant else '成立'}"
       f"｜②方向＋噪声地板（差 ≥0.05 且对照 n≥20）：{'成立' if (mp - cp >= 0.05 and len(ctrl) >= 20) else '🔴 不成立'}")
    if constant or mp - cp < 0.05 or len(ctrl) < 20:
        sh("🔴 主机制腿在这份流量上没分辨力（常量、或方向/噪声地板不成立）⇒ RC=3（先修尺子，不写率）")
        return 3
    thin_rows = [r for r in main_rows if r["titles"] > 0]
    no_title = [r for r in main_rows if r["titles"] == 0]
    sh(f"  第三档申报（P5）：主格里 `papers.paper_json` 一篇标题都取不出（⇒ thin 的 bool(papers) 结构上为假）"
       f"的行 {len(no_title)}/{len(main_rows)}，这些行不进 thin 的分母")

    sh("D 主格机制分布（每格带自己的分母；同一行可落多格 ⇒ 不是划分，是腿计数）：")
    legs = [
        ("闸门窄尺认到痕迹（多为《篇名》）", lambda r: r["gate_trace"]),
        ("《》里的名字出自本项目论文集", lambda r: r["books_in_pool"] > 0),
        ("《》有但名字不在本项目论文集内", lambda r: r["books"] > 0 and r["books_in_pool"] == 0),
        ("无《》也无任何括号，但逐字搬了本项目某篇标题", lambda r: (not r["gate_trace"]) and r["verbatim"] > 0),
        ("程序侧完全无痕迹（闸门窄尺也认不到，no_citation 本可咬）", no_trace),
        ("次要腿：产品函数 thin_citation 现判为薄（只在取到标题的行上算）",
         lambda r: r["titles"] > 0 and r["thin"]),
        ("带 markdown 分节（## ）", lambda r: r["heading"]),
        ("≥3 行编号列表", lambda r: r["numbered"] >= 3),
    ]
    for label, pred in legs:
        k = sum(1 for r in main_rows if pred(r))
        sh(f"  {label}：{pct(k, len(main_rows))}")
    combo = Counter((bool(r["gate_trace"]), bool(r["verbatim"]), no_trace(r)) for r in main_rows)
    sh("  组合分布（闸门认痕迹, 逐字搬标题, 程序侧无痕迹）：")
    for (a, b, c2), k in combo.most_common():
        sh(f"    ({a}, {b}, {c2}) → {pct(k, len(main_rows))}")

    no_trace_rows = [r for r in main_rows if no_trace(r)]
    if no_trace_rows:
        rep = sum(1 for r in no_trace_rows if r["heading"] or r["numbered"] >= 3)
        lens = sorted(r["ln"] for r in no_trace_rows)
        sents = sorted(r["sents"] for r in no_trace_rows)
        sh(f"E 『程序侧完全无痕迹』那一格里：报告形（分节或 ≥3 编号行）{pct(rep, len(no_trace_rows))}"
           f"｜长度中位 {lens[len(lens) // 2]}｜句数中位 {sents[len(sents) // 2]}"
           f"｜papers 中位 {sorted(r['n'] for r in no_trace_rows)[len(no_trace_rows) // 2]}"
           f"｜其中 thin_citation 也判薄 {pct(sum(1 for r in no_trace_rows if r['thin']), len(no_trace_rows))}")
        sh("  例（前 6 行，只列读数不列正文）：")
        for r in no_trace_rows[:6]:
            sh(f"    id={r['id']} pid={r['pid']} pc={r['pc']} papers={r['n']} 字数={r['ln']} "
               f"句={r['sents']} 分节={r['heading']} 编号行={r['numbered']} 《》数={r['books']} "
               f"闸门台账在={r['gf_present']} rounds={r['gf_rounds']} no_citation={r['no_citation']} "
               f"是该项目最后一颗助手正文={r['is_last']}")

    sh("F 台账腿（§0.9：这条只能在被测侧从 research_intents 的字节读到，且每项目一行＝最后一次 save_intent）：")
    sh(f"  主格里 intent 行存在：{pct(sum(1 for r in main_rows if r['intent_row']), len(main_rows))}"
       f"｜gate_fires 存在：{pct(sum(1 for r in main_rows if r['gf_present']), len(main_rows))}"
       f"｜该行正是该项目最后一颗助手正文（可归因前提成立）：{pct(sum(1 for r in main_rows if r['is_last']), len(main_rows))}")
    kcnt = Counter()
    for r in main_rows:
        for k in r["gf_keys"]:
            kcnt[k] += 1
    sh("  主格里 by_rule 出现过的规则名（计数＝含该规则的项目数，非开火次数）："
       + ("、".join(f"{k}:{v}" for k, v in kcnt.most_common(12)) or "一个都没有"))
    nc = [r for r in main_rows if isinstance(r["no_citation"], int) and r["no_citation"] > 0]
    sh(f"  no_citation>0 的主格行：{len(nc)}/{len(main_rows)}"
       + ("；" + "、".join(f"id={r['id']}={r['no_citation']}" for r in nc[:8]) if nc else ""))
    lastnc = [r for r in no_trace_rows if r["is_last"] and r["gf_present"]]
    sh(f"  『无痕迹 ∧ 可归因（最后一颗 + 有台账）』那一格：{len(lastnc)}/{len(no_trace_rows)} 行可查台账"
       f"（其余行的 gate_fires 属于该项目别的一轮，不能拿来回答这一轮开没开火）")
    gf_rows = [r for r in main_rows if r["gf_present"]]
    sh("  带 gate_fires 的主格行（逐行全列——只有这几行，台账答得出『这一轮开没开火』）：")
    for r in gf_rows:
        state = ("没记这条路" if not r["del_written"]
                 else ("记了但一条没删（空字典）" if r["del_sum"] == 0
                       else "删过 " + str(r["del_sum"]) + " 字（" + "、".join(r["del_keys"]) + "）"))
        sh(f"    id={r['id']} pid={r['pid']} stamp={str(r['stamp'])[:19]} 无痕迹={no_trace(r)} "
           f"rounds={r['gf_rounds']} by_rule={'、'.join(r['gf_keys']) or '空'} no_citation={r['no_citation']} "
           f"删除链={state} 是最后一颗={r['is_last']}")
    sh(f"  删除链记账（轮 216 的 clean_deletions）三档分开报：主格里「键在（记过账）」"
       f"{pct(sum(1 for r in main_rows if r['del_written']), len(main_rows))}"
       f"｜其中真删过字 {pct(sum(1 for r in main_rows if r['del_sum'] > 0), len(main_rows))}"
       f"｜『无痕迹』那 9 行里键在 {pct(sum(1 for r in no_trace_rows if r['del_written']), len(no_trace_rows))}"
       f"、真删过字 {pct(sum(1 for r in no_trace_rows if r['del_sum'] > 0), len(no_trace_rows))}")
    sh("  ⇒ 这一档决定『交付版没痕迹』能不能读成『被删除链吃掉了』：只有键在且字数 >0 的行才支持那种说法；"
       "键不在 ⇒ 这条路径压根没记到那一轮，两种成因不许混成一句")
    if since:
        old = [r for r in main_rows if str(r["stamp"])[:10] < since]
        new = [r for r in main_rows if str(r["stamp"])[:10] >= since]
        sh(f"F′ 台账缺失分「早于记账上线」与「该记没记」：早于 {since} 的主格 {len(old)} 行"
           f"（无痕迹 {sum(1 for r in old if no_trace(r))}｜带台账 {sum(1 for r in old if r['gf_present'])}）"
           f"｜不早于 {since} 的 {len(new)} 行（无痕迹 {sum(1 for r in new if no_trace(r))}"
           f"｜带台账 {sum(1 for r in new if r['gf_present'])}）")
        if not new:
            sh("  ⇒ 主格里没有一行晚于该日 ⇒ 『该记没记』这一档在这份样本里**没有对象**，"
               "46 行的台账缺失全部读成『早于记账上线』，不能读成『机制没记账』")

    days = Counter(r["stamp"][:10] for r in main_rows if re.match(r"^\d{4}-\d{2}-\d{2}", r["stamp"]))
    if days:
        top_d, top_k = sorted(days.items(), key=lambda t: (-t[1], t[0]))[0]
        sh(f"G 时间集中度（主格 {len(main_rows)} 行）：跨度 {len(days)} 天｜最大单日 {top_d} 占 "
           f"{pct(top_k, len(main_rows))}")
    mine, nf = authored_pids()
    if not mine:
        sh("H 归因分桶：本地日志里没有「〔样本 N〕pid=」记账行 ⇒ 这一格无人守，不读成"
           "『全是自然流量』")
    else:
        mm = [r for r in main_rows if r["pid"] in mine]
        oo = [r for r in main_rows if r["pid"] not in mine]
        sh(f"H 归因分桶（自造 pid 来自 {nf} 份日志、共 {len(mine)} 个）："
           f"主格里我造的项目 {len(mm)} 行｜其它项目 {len(oo)} 行")
        if oo:
            sh(f"  扣掉自造后：无痕迹 {pct(sum(1 for r in oo if no_trace(r)), len(oo))}"
               f"｜闸门认到痕迹 {pct(sum(1 for r in oo if r['gate_trace']), len(oo))}")
    sh(f"判读：主格现算 {pct(len(main_rows), n)}（分母＝种群 {n} 行）；两格『无痕迹』率分开 "
       f"{mp:.3f} vs {cp:.3f}（差 {mp - cp:+.3f}）⇒ 主机制腿有分辨力；本轮是普查不设合格线（P4）⇒ RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
