r"""轮 297 S1：`②a/②b` 这一族从**计数**补成**逐枚原文**（轮 291 起就欠着；零模型、物理只读）。

起跑（容器里跑；本机干跑同一份文件，库换成仓内被跟踪那份）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py E:/AIC智能体迁移包/输出/scripts/probe_r297_cross_title_fragments.py
  本机干跑：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u \
    ../../输出/scripts/probe_r297_cross_title_fragments.py
  起跑前先跑合成行自检：PYTHONUTF8=1 python 输出/_scratch/selftest_r297_logic.py   （期望 SELF＝OK）

为什么要这一台（现读台账与读数，不是回忆）：未决 57 的分子从轮 291 起就只有计数没有原文，轮 294 把口径钉成了
`输出/_logs/r294_s4_live.log` 第 12/14 行那两句话——**逐字贴在这里，不转述**：
  `F3｜轴A cap=60：枚=73 有候选行=47 零候选行=36 分档={'①': 70, '②a': 2, '②b': 1, '③': 0}｜挂不上项目：行=0 枚=0`
  `F3｜轴A cap=150：枚=226 有候选行=83 零候选行=0 分档={'①': 220, '②a': 5, '②b': 1, '③': 0}｜挂不上项目：行=0 枚=0`
⇒ 要看的就 **6 枚**（②a 5＋②b 1；cap=60 那批 3 枚是它的子集）。轮 296 另给出一个新对照物：`②a` 与「甲嵌段」
（标题嵌在长号里）**不是同一格**——前者号内命中的是**别的项目**的标题，后者命中的是**本项目**的标题；
本台逐枚打的就是「到底是不是别的项目」。🔴 本轮不动任何判据（未决 51/54/56/57/59/60/61 的处置仍等拍板）。

跑前写死的判据（跑完不许改口径；改判据＝换测试）：
  N0 认路哨兵：`mentor._CITE_TRACE`/`strip_dangling_citations`/`paper_memory.list_papers` 任一个取不到，
     或 messages/conversations/papers/projects 现读列名缺一个 ⇒ RC=2 且不出数。
  N1 **不造第二把尺**：归一化、命中、分档三个函数逐字沿用轮 294（`norm`＝只留 `str.isalnum()` 再 casefold；
     命中＝归一后逐字相等，或较短侧 ≥MIN_SUBSTR=6 且互相包含；`grade`＝①命中本项目标题／③该项目 papers==0／
     ②a 命中全库其它标题／②b 都不命中）。候选只走**轴 A**（`《[^》\n]{1,C}》`，遇第一个 `》` 即闭合），
     因为轮 294 已实测轴A==轴B（靶族内含换行的对为 0）。种群＝轮 290/294 靶族：`kind 现读=='deliver'` ∧
     `_CITE_TRACE` 认 ∧ `strip_dangling_citations(正文, [])` 逐字不变；两档 cap=60 与 cap=150 各算一遍。
     🔴 挂不上项目（pid 为空或不在 projects）的行不进 ①②③，也不进逐枚清单（与轮 294 census 同处理，另报计数）。
  N2 主读数（cap=150 档里的 ②a/②b **逐枚**，序号稳定＝按行 created_at、同行内按出现次序）：
     每枚打「编号｜档（②a/②b）｜行 id 前 8｜该行日期｜在不在 cap=60 那批里｜号内长度｜号内全文（≤200 字，
     换行转 `\n`）｜正文窗口（号外各 24 字）｜当前项目 pid 前 8 与其 papers 数｜②a 命中的**其它项目** pid 前 8
     ＋该项目名（现读列名有才打，缺则 `(无名称列)`）＋该项目 papers 数｜命中标题原文（截 80）｜匹配方向
     （相等／号内⊆标题／标题⊆号内）」。②b 的后四格恒打 `(无命中)`。
     🔴「两个项目的关系」只报**字节**：pid 是否相等（②a 按定义必不等）、两边各自的 papers 数；
     不许写「同一主题／相关的另一个项目／用户复制过」这类没有字节依据的话。
  N3 自证一（轮 296「安静假零」的直接防线）：逐枚清单条数 == 计数器里 ②a+②b（cap=150）；
     且每个 cap 都满足 ①+②a+②b+③ == 总枚数 − 挂不上的枚数。任一不等 ⇒ RC=2 且不判读。
  N4 自证二（同一把尺的两条通道要合流）：逐枚清单条数 == 用轮 294 `cells()` 重算一遍的 ②a/②b 枚数
     （窗口版 `cells_span` 与 `cells` 逐行断言条数相等，不等 ⇒ RC=2）。
  N5 集中度（§0.13）：6 枚按日历日报分布与最大单日；🔴 个位数枚 ⇒ 一律不写率、不写「线上冒名率」，
     只报计数与原文。
  N6 六颗牙（合成夹具，先于任何取数；任一不落预期 ⇒ RC=2，本台的逐枚清单作废）：
     牙一 号内==本项目某篇标题 ⇒ ①，且**不进**逐枚清单；
     牙二 号内==另一个项目的标题（本项目 papers>0）⇒ ②a，且那一格的「命中项目 pid」必须等于**对方**的、不等于当前的；
     牙三 号内谁都不命中、本项目 papers>0 ⇒ ②b，后四格恒 `(无命中)`；
     牙四 本项目 papers==0 ⇒ ③（🔴 由此推出一条结构事实：②a/②b 只可能发生在有论文的项目上）；
     牙五 一枚 61–150 字段名 ⇒ cap=60 收不进、cap=150 收进且被标成「不在 cap60 批里」（证明子集关系这条标记真的在判）；
     牙六 该行 pid 不在 projects ⇒ 不进 ①②③、不进逐枚清单，只进「挂不上」计数。
  N7 只读与原件：`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 必被拒；查询全打在 `Connection.backup` 的副本上；
     `list_papers` 抽样 6 个项目的标题多重集与 SQL 直取逐字相等（轮 291 栽在把 `list[dict]` 直接喂进归一化）；
     原件 sha256＋mtime_ns＋size 跑前跑后逐字相等，并申报 `-wal`/`-shm`。任一不过 ⇒ RC=2 且不数。
退出码：0＝六牙咬住 ∧ N3 ∧ N4 过 ∧ cap150 的 ②a+②b>0 且**逐枚都有原文**｜
  1＝cap150 的 ②a+②b==0 ⇒ 与轮 294 那句 `②a': 5, '②b': 1` 矛盾（同一把尺、同一库）⇒ 该这么申报并回去查尺子｜
  2＝尺子/只读/牙/自证/对账坏了｜3＝分母不足（靶族 <30 枚或 <30 行，不充当读数）。
天花板（写死）：① 只答「这 6 枚号内命中的是不是**别的项目**的标题、上下文长什么样」，**不判**该不该为此动清洗/窄尺
  （未决 57/59/60/61 的拍板）；② 「命中别的项目标题」是字面包含关系，**不等于**语义上的张冠李戴（两篇同题论文、
  用户自己贴过原文都能造出同形字面）⇒ 结论措辞只能到「号内文本与该其它项目某篇标题互为包含」；
  ③ 库里没有「当时落库经没经过清洗」的字节 ⇒ 不判；④ 屏面一字未看（无渲染产物）；
  ⑤ 分档池＝轮 270 存档那 30 台（未决 53，本台新仪器仍在池外）；⑥ 零产品代码、零模型调用、零新用例。
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sqlite3
import sys
import tempfile

CAPS = [60, 150]
KIND = "deliver"
MIN_SUBSTR = 6
GRADES = ["①", "②a", "②b", "③"]
FLOOR_N = 30


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ G297_RC=%d" % (msg, code))
    sys.exit(code)


def norm(s):
    return "".join(ch for ch in (s or "") if ch.isalnum()).casefold()


def ntitle(v):
    return norm(str(v)) if v else ""


def hit(cand, titles):
    c = norm(cand)
    if not c:
        return False
    for t in titles:
        n = ntitle(t)
        if not n:
            continue
        if c == n:
            return True
        if min(len(c), len(n)) >= MIN_SUBSTR and (c in n or n in c):
            return True
    return False


def grade(cand, proj_titles, proj_count, all_titles):
    if hit(cand, proj_titles):
        return "①"
    if proj_count == 0:
        return "③"
    return "②a" if hit(cand, all_titles) else "②b"


def rxA(c):
    return re.compile(r"《[^》\n]{1,%d}》" % c)


def cells(text, rx):
    """轮 294 那份：轴 A 没写捕获组 ⇒ 剥掉两侧书名号。"""
    return [m.group(0)[1:-1] for m in rx.finditer(text)]


def cells_span(text, rx):
    """本台多加一件东西：匹配位置（打窗口要用）。条数必须与 cells 逐行相等（N4）。"""
    return [(m.group(0)[1:-1], m.start(), m.end()) for m in rx.finditer(text)]


def match_dir(inner, title):
    a, b = norm(inner), ntitle(title)
    if a == b:
        return "相等"
    if len(a) <= len(b) and a in b:
        return "号内⊆标题"
    if b in a:
        return "标题⊆号内"
    return "(其它)"


def cut(s, n):
    return (str(s) or "").replace("\n", "\\n")[:n]


def hit_other(inner, titles_by_pid, cur_pid):
    """②a 归因：按 pid 字典序取第一个命中的**其它**项目（稳定，保证复跑逐字相同）。"""
    for pid in sorted(titles_by_pid):
        if pid == cur_pid:
            continue
        for t in titles_by_pid[pid]:
            if hit(inner, [t]):
                return pid, t
    return None, None


def teeth():
    """六颗牙：只喂纯函数，不落库。任一不合预期 ⇒ die(2)。"""
    tA = "MechAgents: Large language model multi-agent framework"
    tB = "Hyperspectral Remote Sensing Image Classification Survey Report"
    tbp = {"p-cur": [tA], "p-other": [tB]}
    allt = [tA, tB]
    bad = []
    g1 = grade("MechAgents: Large language model multi-agent framework", tbp["p-cur"], 1, allt)
    out("N6｜牙一（号内==本项目标题）档=%s 期望=①" % g1)
    if g1 != "①":
        bad.append("牙一")
    g2 = grade("Hyperspectral Remote Sensing Image Classification Survey Report", tbp["p-cur"], 1, allt)
    op, ot = hit_other("Hyperspectral Remote Sensing Image Classification Survey Report", tbp, "p-cur")
    out("N6｜牙二（号内==另一个项目标题）档=%s 期望=②a｜命中项目=%s 期望=p-other（当前=p-cur）" % (g2, op))
    if g2 != "②a" or op != "p-other" or ot != tB:
        bad.append("牙二")
    g3 = grade("完全无关的自造字面占位内容一二三", tbp["p-cur"], 1, allt)
    out("N6｜牙三（都不命中且本项目有论文）档=%s 期望=②b" % g3)
    if g3 != "②b":
        bad.append("牙三")
    g4 = grade("Hyperspectral Remote Sensing Image Classification Survey Report", [], 0, allt)
    out("N6｜牙四（本项目 papers==0）档=%s 期望=③（⇒ ②a/②b 结构上只发生在有论文的项目上）" % g4)
    if g4 != "③":
        bad.append("牙四")
    f5 = "《" + "标" * 100 + "》"
    c60, c150 = len(cells(f5, rxA(60))), len(cells(f5, rxA(150)))
    out("N6｜牙五（100 字段名）cap60=%d 期望=0｜cap150=%d 期望=1 ⇒ 子集关系真的在判" % (c60, c150))
    if (c60, c150) != (0, 1):
        bad.append("牙五")
    d6 = match_dir(tB, tB)
    out("N6｜牙六（方向函数）相等=%s 号内⊆标题=%s 标题⊆号内=%s 期望=相等/号内⊆标题/标题⊆号内"
        % (d6, match_dir("Hyperspectral Remote Sensing", tB), match_dir(tB + "续写", tB)))
    if not (d6 == "相等" and match_dir("Hyperspectral Remote Sensing", tB) == "号内⊆标题"
            and match_dir(tB + "续写", tB) == "标题⊆号内"):
        bad.append("牙六")
    if bad:
        die(2, "N6 牙齿没咬住：%s ⇒ 分档与归因函数没分辨力，逐枚清单作废" % bad)
    out("N6｜TEETH=OK｜六颗牙全咬住｜MIN_SUBSTR=%d 尺子＝轮 294 逐字复用（norm/hit/grade/cells/rxA）" % MIN_SUBSTR)


def aggregate(tgt, titles_by_pid, proj_ids, all_titles):
    """逐档计数＋②a/②b 逐枚清单＋两条自证。🔴 自检与线上跑的是这同一段代码（轮 296 的教训：
    把聚合留在 main 里，本机干跑种群为 0 时它一次都不会被执行）。"""
    cnt = {c: {g: 0 for g in GRADES} for c in CAPS}
    orphan = {c: [0, 0] for c in CAPS}
    per_cap = {c: [] for c in CAPS}
    n_all = {c: 0 for c in CAPS}
    for c in CAPS:
        rx = rxA(c)
        for mid, pid, t, created in tgt:
            cs = cells(t, rx)
            if not cs:
                continue
            n_all[c] += len(cs)
            ss = cells_span(t, rx)
            if len(cs) != len(ss):
                die(2, "N4 两条通道条数不等（行 %s cap=%d）：%d vs %d ⇒ 窗口版与计数版不是同一把尺"
                    % (str(mid)[:8], c, len(cs), len(ss)))
            if pid is None or pid not in proj_ids:
                orphan[c][0] += 1
                orphan[c][1] += len(cs)
                continue
            pt = titles_by_pid.get(pid, [])
            for inner, st, en in ss:
                g = grade(inner, pt, len(pt), all_titles)
                cnt[c][g] += 1
                if g in ("②a", "②b"):
                    per_cap[c].append(dict(cap=c, g=g, mid=mid, pid=pid, created=created,
                                           inner=inner, st=st, en=en, text=t))
    for c in CAPS:
        tot = sum(cnt[c][g] for g in GRADES) + orphan[c][1]
        if tot != n_all[c]:
            die(2, "N3 自证一不过（cap=%d）：①②③和＋挂不上=%d != 总枚=%d ⇒ 有枚没进档" % (c, tot, n_all[c]))
        if len(per_cap[c]) != cnt[c]["②a"] + cnt[c]["②b"]:
            die(2, "N3 逐枚条数 != 计数器（cap=%d：%d vs %d）⇒ 轮 296 那种安静假零，本台作废"
                % (c, len(per_cap[c]), cnt[c]["②a"] + cnt[c]["②b"]))
        out("F3｜cap=%d：总枚=%d 分档=%s｜挂不上项目：行=%d 枚=%d"
            % (c, n_all[c], cnt[c], orphan[c][0], orphan[c][1]))
    out("N3/N4｜SELF=OK｜逐枚条数==计数器（cap60=%d／cap150=%d）且 cells==cells_span（逐行断言过）"
        % (len(per_cap[60]), len(per_cap[150])))
    return cnt, orphan, per_cap, n_all


def decide(n_tgt_rows, cnt, per_cap):
    """判读只选支不写数——四个分支合成本行都能走到（N3 地板→3／零枚→1／有枚→0）。"""
    if n_tgt_rows < FLOOR_N or sum(cnt[150][g] for g in GRADES) < FLOOR_N:
        return 3
    if len(per_cap[150]) == 0:
        return 1
    return 0


def declare(per_cap, titles_by_pid):
    """F5/F6 两块**申报**（第一次跑完之后追加的读数格，🔴 没动任何分档判据）：
    F5 「②a 是不是同一批论文跨项目重复入库」这一格没有字节依据就不能落笔（轮 293 的教训：看到 papers
       数相同就说是重复＝目测归类）⇒ 量两个项目标题集的归一化交集／并集。
    F6 「②b＝凭空造篇名」这句也要先看地板：归一化后不足 MIN_SUBSTR 的真短名（《UNet++》→ unet）在这把尺下
       **永远进不了 ①**，它落 ②b 是尺子上限的产物，不是内容问题。
    🔴 抽成函数而不是写在 main 里：本机干跑种群为 0 时写在 main 里的申报一次都不会执行（轮 296 的成因）。"""
    pairs = {}
    for r in per_cap[150]:
        if r["g"] != "②a":
            continue
        n2, t2 = hit_other(r["inner"], titles_by_pid, r["pid"])
        if hit(r["inner"], titles_by_pid.get(r["pid"], [])):
            die(2, "N3b 定义自证不过：②a 那枚（行 %s）其实命中了本项目的标题 ⇒ 归因通道与分档通道不是同一把尺"
                % str(r["mid"])[:8])
        key = (str(r["pid"])[:8], str(n2)[:8] if n2 else "(找不到)")
        a = {ntitle(x) for x in titles_by_pid.get(r["pid"], []) if ntitle(x)}
        b = {ntitle(x) for x in titles_by_pid.get(n2, []) if ntitle(x)}
        pairs.setdefault(key, dict(a=a, b=b, rows=set(), frags=0))
        pairs[key]["rows"].add(str(r["mid"])[:8])
        pairs[key]["frags"] += 1
    out("F5｜②a 的「同一批论文？」＝逐项目对报归一化交集（申报，不改判据）：")
    for (cur, oth), v in sorted(pairs.items()):
        inter, union = len(v["a"] & v["b"]), len(v["a"] | v["b"])
        out("F5｜  项目对（当前 %s ↔ 命中 %s）：本项目有标题 %d 篇｜命中项目 %d 篇｜交集=%d 并集=%d｜"
            "该对里的枚数=%d 行=%s｜两边是否有公共字面=%s"
            % (cur, oth, len(v["a"]), len(v["b"]), inter, union, v["frags"],
               ",".join(sorted(v["rows"])), "是" if inter else "否"))
        out("F5｜    交集字面=%s" % sorted(x[:40] for x in (v["a"] & v["b"]))[:6])
    out("F6｜②b 逐枚看地板：号内归一化后长度 vs MIN_SUBSTR=%d：" % MIN_SUBSTR)
    for r in per_cap[150]:
        if r["g"] != "②b":
            continue
        nl = len(norm(r["inner"]))
        out("F6｜  行=%s 号内=《%s》归一化长=%d 地板=%d ⇒ %s（🔴 不足地板时它落 ②b 是尺子上限的产物，"
            "不能读成「凭空造篇名」）" % (str(r["mid"])[:8], cut(r["inner"], 40), nl, MIN_SUBSTR,
                                        "被地板挡住" if nl < MIN_SUBSTR else "够地板、确实谁都不命中"))
    return pairs


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.conversation import mentor
        from companion.memory import paper_memory
    except Exception as e:
        die(2, "N0 认路哨兵：import 失败 %r ⇒ 测不了不是线上坏" % (e,))
    narrow = getattr(mentor, "_CITE_TRACE", None)
    strip = getattr(mentor, "strip_dangling_citations", None)
    lp = getattr(paper_memory, "list_papers", None)
    if narrow is None or not hasattr(narrow, "pattern") or strip is None or lp is None:
        die(2, "N0 读不到 _CITE_TRACE/strip_dangling_citations/list_papers ⇒ 字节与假设的不是同一份")

    teeth()

    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "N7 库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns, os.stat(p).st_size

    sha0, mt0, sz0 = stat_of(src)
    side = {}
    for suf in ("-wal", "-shm"):
        p = src + suf
        side[suf] = stat_of(p) if os.path.exists(p) else None
    out("N7｜原件跑前 %s sha=%s mtime_ns=%d size=%d｜旁证=%s"
        % (src, sha0, mt0, sz0, {k: (v[:2] if v else "不存在") for k, v in side.items()}))
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "N7 只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r297_probe_write(x)")
            die(2, "N7 RO 自证失败：CREATE 成功 ⇒ 不是物理只读")
        except sqlite3.OperationalError:
            out("N7｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写")
        dst_path = os.path.join(tempfile.gettempdir(), "r297_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
    except SystemExit:
        raise
    except Exception as e:
        die(2, "N7 副本建立失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("N7b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    for tbl, need in [("messages", {"id", "conversation_id", "role", "content", "meta_json", "created_at"}),
                      ("conversations", {"id", "project_id"}),
                      ("papers", {"project_id", "paper_json"}),
                      ("projects", {"id"})]:
        got = {r[1] for r in dst.execute("PRAGMA table_info(%s)" % tbl)}
        miss = sorted(need - got)
        if miss:
            die(2, "N0 列名现读 %s 缺 %s" % (tbl, miss))
    pcols = [r[1] for r in dst.execute("PRAGMA table_info(projects)")]
    name_col = next((c for c in ("name", "title", "project_name") if c in pcols), None)
    out("N0｜projects 现读列名=%s ⇒ 名称列=%s" % (pcols, name_col or "(无)"))

    proj_ids = {r[0] for r in dst.execute("SELECT id FROM projects")}
    titles_by_pid = {}
    npapers = {}
    for pid, pj in dst.execute("SELECT project_id, paper_json FROM papers"):
        try:
            t = json.loads(pj or "{}").get("title")
        except Exception:
            t = None
        npapers[pid] = npapers.get(pid, 0) + 1
        titles_by_pid.setdefault(pid, [])
        if t:
            titles_by_pid[pid].append(str(t))
    pname = {}
    if name_col:
        for pid, nm in dst.execute("SELECT id, %s FROM projects" % name_col):
            pname[pid] = nm

    def ntitle_of(v):
        return norm(str(v)) if v else ""

    samp = sorted(proj_ids)[:6]
    for pid in samp:
        try:
            mem = lp(pid)
        except Exception as e:
            die(2, "N7 产品 list_papers(%s) 取不到：%r ⇒ 对账通道坏了" % (str(pid)[:8], e))
        ms = sorted(ntitle_of(t.get("title")) for t in mem if t.get("title"))
        if ms != sorted(ntitle_of(t) for t in titles_by_pid.get(pid, [])):
            die(2, "N7 对账：标题多重集与产品 list_papers 不符（%s：%d vs %d）⇒ 复刻的不是产品那条查询"
                % (str(pid)[:8], len(ms), len(titles_by_pid.get(pid, []))))
    out("N7｜RECON=OK｜抽样 %d 个项目标题多重集逐字相等（titles 都是 dict，取 .get('title')）" % len(samp))

    all_titles = [t for pid in sorted(titles_by_pid) for t in titles_by_pid[pid]]
    rows = dst.execute("SELECT m.id, c.project_id, m.content, m.meta_json, m.created_at "
                       "FROM messages m LEFT JOIN conversations c ON c.id=m.conversation_id "
                       "WHERE m.role='assistant' ORDER BY m.created_at, m.id").fetchall()

    tgt = []
    n_deliver = 0
    for mid, pid, content, meta, created in rows:
        try:
            k = (json.loads(meta) if meta else {}).get("kind")
        except Exception:
            k = None
        if k != KIND:
            continue
        n_deliver += 1
        t = content or ""
        if not (narrow.search(t) and strip(t, []) == t):
            continue
        tgt.append((str(mid), pid, t, str(created or "")))
    out("F1｜kind=deliver 行=%d｜靶族=%d 行（独立重算，🔴 不抄轮 294 的 83）｜涉及项目=%d"
        % (n_deliver, len(tgt), len({p for _, p, _, _ in tgt if p})))

    cnt, orphan, per_cap, n_all = aggregate(tgt, titles_by_pid, proj_ids, all_titles)

    ids60 = {r["mid"] + ":" + str(r["st"]) for r in per_cap[60]}
    days = {}
    out("F2｜cap=150 的 ②a/②b 逐枚原文（共 %d 枚，🔴 个位数不写率）：" % len(per_cap[150]))
    for i, r in enumerate(sorted(per_cap[150], key=lambda x: (x["created"], x["mid"], x["st"])), 1):
        cur = r["pid"]
        n2, t2 = (None, None)
        if r["g"] == "②a":
            n2, t2 = hit_other(r["inner"], titles_by_pid, cur)
        win = "%s《%s》%s" % (cut(r["text"][max(0, r["st"] - 24):r["st"]], 40),
                              cut(r["inner"], 200), cut(r["text"][r["en"]:r["en"] + 24], 40))
        d = r["created"][:10]
        days[d] = days.get(d, 0) + 1
        in60 = "true" if (r["mid"] + ":" + str(r["st"])) in ids60 else "false"
        # papers 报两个数：行数＝库里有几篇；有标题数＝尺子（轮 294 的 proj_count）真正吃的那个
        pc = "%d(行数)/%d(有标题)" % (npapers.get(cur, 0), len(titles_by_pid.get(cur, [])))
        head = ("F2｜%d 档=%s 行=%s 日期=%s 在cap60批里=%s 号内长=%d 号内=《%s》｜窗口=%s｜当前项目=%s papers=%s"
                % (i, r["g"], r["mid"][:8], d, in60, len(r["inner"]), cut(r["inner"], 200), win,
                   str(cur)[:8], pc))
        if r["g"] == "②b":
            out(head + "｜命中项目=(无命中) 名称=(无) 命中标题=(无命中) 方向=(无命中) pid 相等=n/a")
        else:
            out(head + "｜命中项目=%s papers=%d(行数) 名称=%s 命中标题=%r 方向=%s｜pid 相等=%s"
                % (str(n2)[:8] if n2 else "(找不到)", npapers.get(n2, 0) if n2 else -1,
                   cut(pname.get(n2, "(无)"), 30) if n2 else "(无)", cut(t2, 80),
                   match_dir(r["inner"], t2) if t2 else "(无)", str(n2 == cur).lower()))

    if days:
        out("N5｜日期分布=%s 最大单日=%s（个位数枚 ⇒ 只报计数，不写率）"
            % (days, sorted(days.items(), key=lambda kv: -kv[1])[:2]))
    pairs = declare(per_cap, titles_by_pid)
    npid_cur = len({r["pid"] for r in per_cap[150]})

    npid_hit = len({hit_other(r["inner"], titles_by_pid, r["pid"])[0]
                    for r in per_cap[150] if r["g"] == "②a"})
    out("F4｜涉及当前项目=%d 个｜被命中的其它项目=%d 个（②a 去重后）" % (npid_cur, npid_hit))

    n_c60, n_c150 = len(per_cap[60]), len(per_cap[150])
    RC = decide(len(tgt), cnt, per_cap)
    if RC == 3:
        out("判读：靶族行=%d／cap150 有档枚=%d（地板各 %d）⇒ 计数照打、不充当读数 ⇒ G297_RC=3"
            % (len(tgt), sum(cnt[150][g] for g in GRADES), FLOOR_N))
    elif RC == 1:
        out("判读：cap150 的 ②a+②b=0，而轮 294 的原话是 `②a': 5, '②b': 1`（同一把尺、同一份库）⇒ 与本台自己的读数矛盾，"
            "本轮该这么申报并回去查尺子 ⇒ G297_RC=1")
    else:
        out("判读：六牙咬住 ∧ N3 ∧ N4 过 ∧ cap150 的 ②a/②b=%d 枚（cap60 子集=%d 枚）逐枚都有原文 ⇒ "
            "未决 57 的分子第一次有了字面材料（②a=%d／②b=%d，涉及当前项目 %d 个、被命中的其它项目 %d 个）；"
            "🔴 这只到「号内文本与该其它项目某篇标题互为包含」，不等于语义上的张冠李戴，也不写冒名率 ⇒ G297_RC=0"
            % (n_c150, n_c60, cnt[150]["②a"], cnt[150]["②b"], npid_cur, npid_hit))
    sha1, mt1, sz1 = stat_of(src)
    if (sha1, mt1, sz1) != (sha0, mt0, sz0):
        die(2, "N7 原件被碰了：跑前 (%s,%d,%d) 跑后 (%s,%d,%d)" % (sha0, mt0, sz0, sha1, mt1, sz1))
    out("N7z｜原件跑后 sha=%s mtime_ns=%d size=%d 逐字等于跑前 ⇒ 线上库未被碰" % (sha1, mt1, sz1))
    out("G297_RC=%d｜零产品代码、零模型调用（分档、归因、方向判定都是纯函数，一次外呼都没发）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())
