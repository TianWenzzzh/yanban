r"""轮 294 S1：靶族（窄尺认 ∧ 现行清洗摘不掉）的**行级**候选数随上限怎么变——补轮 293 欠的那格。

起跑（容器里跑；本机干跑同一份文件，库换成仓内被跟踪那份）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py E:/AIC智能体迁移包/输出/scripts/probe_r294_target_rows_by_cap.py
  本机干跑：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u \
    ../../输出/scripts/probe_r294_target_rows_by_cap.py

为什么要这一台（现读台账与读数，不是回忆）：
- 轮 292 的 `输出/_logs/r292_s3_live.log` 量到靶族 83 行里 **36 行取不到成对《…》**，36/36 全是「丙＝号内超仪器自设的 60 字上限」；
- 轮 293 的 `输出/_logs/r293_s3_live.log` 量到**枚级**长度分布（deliver 全库 756 枚，p99=141、max=164，60 档挡 562 枚）
  ⇒ 给出「建议档 150」，但**没答行级**：未决 59 出路②原话要的是「候选数从 73 变多少」，且轮 293 已在未决 59 行内写明那一格仍属未测。
- 本台就只补这一格：**同一把产品尺定义的靶族，逐档报行数/枚数/归因档**，并把「上限」与「号内是否含换行」拆成两条轴分开报
  （轮 292 的 PAIR 是 `[^》\n]{1,60}`，同时挡了这两件事；只抬上限而不申报换行轴，就会把「两轴的功劳」记到一轴头上）。

跑前写死的判据（跑完不许改口径；改判据＝换测试）：
  F0 认路哨兵：`mentor._CITE_TRACE` / `mentor.strip_dangling_citations` 取不到、messages/conversations/papers/projects
     现读列名缺一个 ⇒ RC=2 且不出数。
  F1 靶族（与轮 291/292 逐字同一把产品尺，不新造、不放宽）：kind 现读=='deliver' ∧ `_CITE_TRACE.search(正文)` ∧
     `strip_dangling_citations(正文, [])` 逐字不变。🔴 本轮独立重算，跨轮数不等只**申报**（线上库会被别人写）。
  F2 两条轴（写死，不许合并）：
     轴 A＝只动长度上限：`《[^》\n]{1,C}》`（与轮 291/292 同形，C∈{60,100,150,200,300}）；
     轴 B＝同时允许号内含换行：`《((?:(?!》)[\s\S]){1,C})》`（＝轮 293 的量法，遇第一个 `》` 即闭合）。
     🔴 判读一律以**轴 A**为准（它才是现行仪器那一把），轴 B 只报「两轴各差多少」，不拿 B 的枚数去替换 A 的分母。
  F3 逐档主表（两轴各一张）：候选枚数｜有候选的行数｜零候选的行数（⓪ 的第一格）｜分档计数 ①／②a／②b／③｜
     挂不上项目的行数与候选数（这些不进 ①②③，只进自证）。归因用轮 291 的通道（norm＝只留 isalnum 再 casefold；
     命中＝归一后逐字相等，或较短侧 ≥ MIN_SUBSTR 且互相包含；③＝该项目 paper_count==0；②a/②b＝命中全库其它标题/都不命中）。
  F4 「36 行的归宿」专表：对**轴 A cap=60 时零候选**的那批行，逐档报「变成有候选的行数」「新增枚数」「新增枚数的分档」，
     并打最长样例（长度＋前 40 字）。🔴 若这批行在 150/200 档下新增的候选绝大多数落 ②a/②b 而不是 ①，
     就说明「抬上限」抬进来的是没依据的痕迹——这句话只有本轮的数能支撑，不许提前写成结论。
  F5 自洽断言（写死，每条对每个上限都过）：
     断言一：靶族行数 == 有候选行数 + 零候选行数；
     断言二：候选总数 == ①+②a+②b+③ + 挂不上项目的候选数；
     断言三（单调性）：轴 A 随 C 增大，候选枚数与有候选行数**不减**（有一档减小 ⇒ 尺子坏了，RC=2）。
  F6 五颗牙（合成夹具，先于任何取数；任一不落预期 ⇒ RC=2，本轮普查作废）：
     牙一 61 字段名（无换行）：轴 A 在 60 不命中、在 100 命中；
     牙二 20 字含换行的对：轴 A **任何上限都不命中**、轴 B 在 60 就命中（证明两轴确实分岔）；
     牙三 `《A》中间《B》`：两轴都拆成 2 枚且各 1 字（闭合优先）；
     牙四 一枚 301 字＋一枚 120 字同行：轴 A 在 300 只命中 1 枚（证明上限真的会挡）；
     牙五 `依据[1]。`：现行清洗会摘 ⇒ 进不了靶族（通道外对照）。
  F7 率与地板（跑前写死）：靶族 ≥10 才写占比；单档候选 ≥10 才写分档率，否则只报计数；
     靶族 <10 ⇒ RC=3（计数照打，不充当读数）。集中度（§0.13）：每档「新增纳入的行」按日历日报分布与最大单日。
  F8 只读与原件：`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 必被拒；查询全打在 `Connection.backup` 的副本上；
     调产品函数前把 `companion.db.DB_PATH` 钉到副本并清 `_CONN`；原件 sha256＋mtime_ns＋size 跑前跑后逐字相等，
     并申报 `-wal`/`-shm` 的 size/mtime_ns。任一不过 ⇒ RC=2 且不数。
退出码：0＝五颗牙咬住 ∧ 三条自洽断言逐档过 ∧ 靶族与候选都够地板｜
  1＝判据指向不通过：所有上限档的候选枚数与有候选行数都等于 cap=60 那一档 ⇒ 「抬上限」对行级毫无影响，
     未决 59 的出路①「上限不够用」在行级**不成立**（本轮必须这么申报，并回头复核轮 292 的丙档分类器）｜
  2＝尺子/只读/牙/自洽坏了｜3＝分母不足（不充当读数）。
天花板（写死）：① 只答「行级候选数随上限怎么变」与「那 36 行的归宿」，**不判**这些痕迹该不该被产品摘掉
  （那是未决 57/59/60 的拍板）；② 「最长那批《…》是复述用户原话」本轮仍**没有程序判据**（未决 60 的①没做），
  样例只用于人读；③ 库里没有「当时落库经没经过清洗」的字节 ⇒ 不判；④ 屏面一字未看（无渲染产物）；
  ⑤ 分档池＝轮 270 存档那 30 台（未决 53，本台新仪器仍在池外）；⑥ 零产品代码、零模型调用、零新用例 ⇒ §0.7 不适用。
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

CAPS = [60, 100, 150, 200, 300]
KIND = "deliver"
MIN_SUBSTR = 6
GRADES = ["①", "②a", "②b", "③"]
FILLER61 = "长" * 61
FILLER120 = "标" * 120
FILLER301 = "超" * 301


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ F294_RC=%d" % (msg, code))
    sys.exit(code)


def rxA(c):
    return re.compile(r"《[^》\n]{1,%d}》" % c)


def rxB(c):
    return re.compile(r"《((?:(?!》)[\s\S]){1,%d})》" % c)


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


def cells(text, rx):
    """成对枚的号内文本：捕获组存在用组（轴 B），没组就剥掉两侧书名号（轴 A 没写捕获组）。"""
    got = []
    for m in rx.finditer(text):
        inner = m.group(1) if m.groups() else m.group(0)[1:-1]
        got.append(inner)
    return got


def census(rows, rx, titles_by_pid, proj_ids, all_titles):
    """逐档：枚数｜有候选行｜零候选行｜分档｜挂不上项目的行与候选（纯计数，不开新尺）。"""
    n_cand = rows_with = orphan_rows = orphan_cands = 0
    gc = {g: 0 for g in GRADES}
    for pid, t in rows:
        cands = cells(t, rx)
        if not cands:
            continue
        rows_with += 1
        n_cand += len(cands)
        if pid is None or pid not in proj_ids:
            orphan_rows += 1
            orphan_cands += len(cands)
            continue
        pt = titles_by_pid.get(pid, [])
        for c in cands:
            gc[grade(c, pt, len(pt), all_titles)] += 1
    return dict(n_cand=n_cand, rows_with=rows_with, rows_zero=len(rows) - rows_with,
                gc=gc, orphan_rows=orphan_rows, orphan_cands=orphan_cands)


def teeth(narrow, strip):
    """五颗牙：两轴分岔、闭合优先、上限真会挡、通道外对照。任一不合预期就 die(2)。"""
    f1 = "详见《" + FILLER61 + "》，先说投哪。"
    f2 = "先看《第一行\n第二行》，再说数据。"
    f3 = "《A》中间《B》。"
    f4 = "《" + FILLER301 + "》与《" + FILLER120 + "》"
    f5 = "给我这篇依据[1]就够了。"
    bad = []
    a60, a100 = len(cells(f1, rxA(60))), len(cells(f1, rxA(100)))
    out("F6｜牙一 61 字段名：轴A 60=%d（期望 0）轴A 100=%d（期望 1）" % (a60, a100))
    if (a60, a100) != (0, 1):
        bad.append("牙一")
    aany = sum(len(cells(f2, rxA(c))) for c in CAPS)
    b60 = len(cells(f2, rxB(60)))
    out("F6｜牙二 含换行的对：轴A 五档合计=%d（期望 0）轴B 60=%d（期望 1）⇒ 两轴确实分岔" % (aany, b60))
    if (aany, b60) != (0, 1):
        bad.append("牙二")
    a3, b3 = len(cells(f3, rxA(60))), len(cells(f3, rxB(60)))
    out("F6｜牙三 嵌套：轴A=%d 轴B=%d（各期望 2）枚长=%s／%s"
        % (a3, b3, [len(x) for x in cells(f3, rxA(60))], [len(x) for x in cells(f3, rxB(60))]))
    if (a3, b3) != (2, 2):
        bad.append("牙三")
    a300 = len(cells(f4, rxA(300)))
    out("F6｜牙四 301 字＋120 字同行：轴A 300=%d（期望 1，证明上限真会挡）" % a300)
    if a300 != 1:
        bad.append("牙四")
    d5 = cells(f5, rxA(60)) == [] and strip(f5, []) != f5 and narrow.search(f5) is not None
    out("F6｜牙五 `依据[1]。`：不成对=%s ∧ 现行清洗会摘=%s ∧ 窄尺认=%s ⇒ 进不了靶族"
        % (cells(f5, rxA(60)) == [], strip(f5, []) != f5, bool(narrow.search(f5))))
    if not d5:
        bad.append("牙五")
    if bad:
        die(2, "F6 牙齿没咬住：%s ⇒ 尺子没分辨力，普查作废" % bad)
    out("F6｜TEETH=OK｜窄尺 pattern 现读=%s｜五颗牙全咬住" % narrow.pattern)


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.conversation import mentor
    except Exception as e:
        die(2, "F0 认路哨兵：import 失败 %r ⇒ 测不了不是线上坏" % (e,))
    narrow = getattr(mentor, "_CITE_TRACE", None)
    strip = getattr(mentor, "strip_dangling_citations", None)
    if narrow is None or not hasattr(narrow, "pattern") or strip is None:
        die(2, "F0 读不到 _CITE_TRACE / strip_dangling_citations ⇒ 字节与假设的不是同一份")

    teeth(narrow, strip)

    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "F8 库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns, os.stat(p).st_size

    sha0, mt0, sz0 = stat_of(src)
    side = {}
    for suf in ("-wal", "-shm"):
        p = src + suf
        side[suf] = stat_of(p) if os.path.exists(p) else None
    out("F8｜原件跑前 %s sha=%s mtime_ns=%d size=%d｜旁证=%s"
        % (src, sha0, mt0, sz0, {k: (v[:2] if v else "不存在") for k, v in side.items()}))
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "F8 只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r294_probe_write(x)")
            die(2, "F8 RO 自证失败：CREATE TABLE 成功 ⇒ 不是物理只读")
        except sqlite3.OperationalError:
            out("F8｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写")
        dst_path = os.path.join(tempfile.gettempdir(), "r294_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
    except SystemExit:
        raise
    except Exception as e:
        die(2, "F8 副本建立失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("F8b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    for tbl, need in [("messages", {"id", "conversation_id", "role", "content", "meta_json", "created_at"}),
                      ("conversations", {"id", "project_id"}),
                      ("papers", {"project_id", "paper_json"}),
                      ("projects", {"id"})]:
        got = {r[1] for r in dst.execute("PRAGMA table_info(%s)" % tbl)}
        miss = sorted(need - got)
        if miss:
            die(2, "F0 列名现读 %s 缺 %s" % (tbl, miss))

    proj_ids = {r[0] for r in dst.execute("SELECT id FROM projects")}
    titles_by_pid = {}
    for pid, pj in dst.execute("SELECT project_id, paper_json FROM papers"):
        try:
            t = json.loads(pj or "{}").get("title")
        except Exception:
            t = None
        titles_by_pid.setdefault(pid, [])
        if t:
            titles_by_pid[pid].append(str(t))
    all_titles = [t for v in titles_by_pid.values() for t in v]

    n_deliver = 0
    target = []
    for mid, pid, content, meta, created in dst.execute(
            "SELECT m.id, c.project_id, m.content, m.meta_json, m.created_at FROM messages m "
            "LEFT JOIN conversations c ON c.id=m.conversation_id WHERE m.role='assistant' "
            "ORDER BY m.created_at").fetchall():
        try:
            k = (json.loads(meta) if meta else {}).get("kind")
        except Exception:
            k = None
        if k != KIND:
            continue
        n_deliver += 1
        t = content or ""
        if narrow.search(t) and strip(t, []) == t:
            target.append((mid, pid, t, created))
    rows = [(pid, t) for _mid, pid, t, _c in target]
    out("F1｜kind=%s 行=%d｜靶族=%d（本轮独立重算，🔴 不与轮 292 的数对抄）｜涉及项目=%d"
        % (KIND, n_deliver, len(target), len({p for p, _ in rows if p})))
    if not target:
        die(3, "F1 靶族=0 ⇒ 本轮没有任何行可数（不充当读数）")

    A = {c: census(rows, rxA(c), titles_by_pid, proj_ids, all_titles) for c in CAPS}
    B = {c: census(rows, rxB(c), titles_by_pid, proj_ids, all_titles) for c in CAPS}
    for c in CAPS:
        a, b = A[c], B[c]
        out("F3｜轴A cap=%d：枚=%d 有候选行=%d 零候选行=%d 分档=%s｜挂不上项目：行=%d 枚=%d"
            % (c, a["n_cand"], a["rows_with"], a["rows_zero"], dict(a["gc"]), a["orphan_rows"], a["orphan_cands"]))
    out("F3｜轴A 现读候选集（cap=60）＝%d 枚｜轴B cap=%d 同数对照：枚=%d 行=%d（两轴差额＝含换行的那批）"
        % (A[60]["n_cand"], CAPS[-1], B[CAPS[-1]]["n_cand"], B[CAPS[-1]]["rows_with"]))
    for c in CAPS:
        b = B[c]
        out("F3｜轴B cap=%d：枚=%d 有候选行=%d 零候选行=%d 分档=%s" % (c, b["n_cand"], b["rows_with"],
                                                                   b["rows_zero"], dict(b["gc"])))

    for c in CAPS:
        if A[c]["n_cand"] < A[60]["n_cand"] or A[c]["rows_with"] < A[60]["rows_with"]:
            die(2, "F5 断言三（单调性）没过：cap=%d 比 cap=60 还少（枚 %d/%d、行 %d/%d）⇒ 尺子坏了"
                % (c, A[c]["n_cand"], A[60]["n_cand"], A[c]["rows_with"], A[60]["rows_with"]))
        if A[c]["rows_with"] + A[c]["rows_zero"] != len(target):
            die(2, "F5 断言一没过（轴A cap=%d）：%d+%d != 靶族 %d" % (c, A[c]["rows_with"], A[c]["rows_zero"], len(target)))
        if A[c]["n_cand"] != sum(A[c]["gc"].values()) + A[c]["orphan_cands"]:
            die(2, "F5 断言二没过（轴A cap=%d）：枚 %d != ①②③和 %d ＋ 挂不上项目 %d"
                % (c, A[c]["n_cand"], sum(A[c]["gc"].values()), A[c]["orphan_cands"]))
    out("F5｜三条自洽断言对五个档都过（单调性、行覆盖、枚归属）")

    zero60 = [(mid, pid, t, created) for mid, pid, t, created in target if not cells(t, rxA(60))]
    out("F4｜轴A cap=60 零候选的行=%d（＝轮 292 的丙/乙/甲那块，本轮逐档追归宿）" % len(zero60))
    for c in CAPS[1:]:
        gained_rows = [z for z in zero60 if cells(z[2], rxA(c))]
        gained = [(z[1], cells(z[2], rxA(c))) for z in gained_rows]
        # 这批行在 cap=60 下本就零候选 ⇒ 它们现在拿到的每一枚都是「上限抬进来才出现的」新增枚
        new_cands = [x for _p, lst in gained for x in lst]
        gc = {g: 0 for g in GRADES}
        for pid, lst in gained:
            if pid is None or pid not in proj_ids:
                continue
            pt = titles_by_pid.get(pid, [])
            for x in lst:
                gc[grade(x, pt, len(pt), all_titles)] += 1
        longest = max(((len(x), x[:40].replace("\n", "\\n")) for _p, lst in gained for x in lst),
                      default=(0, "(无)"))
        day = {}
        for z in gained_rows:
            d = str(z[3])[:10]
            day[d] = day.get(d, 0) + 1
        out("F4｜  cap=%d：变成有候选的行=%d（占该批 %s）｜新增枚=%d 分档=%s｜最长一枚=%d 字｜最大单日=%s"
            % (c, len(gained_rows), ("%.3f" % (len(gained_rows) / len(zero60))) if len(zero60) >= 10 else "该批<10 不写占比",
               len(new_cands), gc, longest[0], sorted(day.items(), key=lambda kv: -kv[1])[:2]))
        out("F4｜  cap=%d 最长一枚前 40 字=%r" % (c, longest[1]))

    if n_deliver < 60 or len(target) < 10:
        RC = 3
        out("判读：deliver 行=%d、靶族=%d（地板 60/10）⇒ 计数照打、不充当读数 ⇒ F294_RC=3" % (n_deliver, len(target)))
    else:
        flat = all(A[c]["n_cand"] == A[60]["n_cand"] and A[c]["rows_with"] == A[60]["rows_with"] for c in CAPS)
        if flat:
            RC = 1
            out("判读：轴A 五档的枚数与有候选行数**逐档相等**（都是 %d 枚／%d 行）⇒ 抬上限对行级毫无影响，"
                "未决 59 的出路①「上限不够用」在行级不成立 ⇒ 该回头复核轮 292 的丙档分类器 ⇒ F294_RC=1"
                % (A[60]["n_cand"], A[60]["rows_with"]))
        else:
            RC = 0
            c150 = A[150]
            out("判读：五颗牙咬住 ∧ 三条自洽断言逐档过 ⇒ 行级读数成立：候选从 cap60 的 %d 枚／%d 行，"
                "到 cap150 的 %d 枚／%d 行（轮 293 的建议档），36 行那块在 150 档变成有候选的行见 F4 专表。"
                "🔴 本轮没改任何判据，未决 59 的①②仍等拍板；轴 B 只申报不判对错 ⇒ F294_RC=0"
                % (A[60]["n_cand"], A[60]["rows_with"], c150["n_cand"], c150["rows_with"]))
    sha1, mt1, sz1 = stat_of(src)
    if (sha1, mt1, sz1) != (sha0, mt0, sz0):
        die(2, "F8 原件被碰了：跑前 (%s,%d,%d) 跑后 (%s,%d,%d)" % (sha0, mt0, sz0, sha1, mt1, sz1))
    out("F8z｜原件跑后 sha=%s mtime_ns=%d size=%d 逐字等于跑前 ⇒ 线上库未被碰" % (sha1, mt1, sz1))
    out("F294_RC=%d｜零产品代码、零模型调用（两把形态尺与归因都是纯函数，一次外呼都没发）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())
