r"""轮 296 S1：把「甲/① 这一档」按**包含方向**拆成三份，并把丙档逐枚原文打出来（零模型、物理只读）。

起跑（容器里跑；本机干跑同一份文件，库换成仓内被跟踪那份）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py E:/AIC智能体迁移包/输出/scripts/probe_r296_bing_bucket_and_jia_split.py
  本机干跑：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u \
    ../../输出/scripts/probe_r296_bing_bucket_and_jia_split.py
  起跑前先跑合成行自检：PYTHONUTF8=1 python 输出/_scratch/selftest_r296_logic.py   （期望 SELF＝OK）

为什么要这一台（现读台账，不是回忆）：轮 295 新登**未决 61**——归因尺的命中判定是**双向包含**，
所以长《…》只要**嵌着**某篇标题就算甲 ⇒ 轮 291/294 报的 ①＝70／221 **不能读成**「号内就是篇名」。
未决 61 给了三条出路（拆档／整段硬键／措辞降格）都等拍板，而拍板缺的就是两份数：甲这一档里
「号内 ⊆ 标题」与「标题 ⊆ 号内」各多少枚。本台一次给这两份数，并把**丙档那 9 枚**（轮 295：全库 9／靶族 6，
未决 60 唯一还没解释的一格）逐枚原文打出来。🔴 本轮不动任何判据、不替未决 61 选出路。

跑前写死的判据（跑完不许改口径；改判据＝换测试）：
  H0 认路哨兵：`mentor._CITE_TRACE`/`strip_dangling_citations` 取不到、`paper_memory.list_papers` 不可用、
     messages/conversations/papers/projects 现读列名缺一个 ⇒ RC=2 且不出数。
  H1 种群（两个都算，🔴 分开报）：全库＝kind=='deliver' 且行内有成对 `《…》`（遇第一个 `》` 即闭合，上限 300）；
     靶族＝其中「窄尺认 ∧ `strip_dangling_citations(正文, [])` 逐字不变」的那批（＝轮 290/294/295 口径）。
     归一化＝只留 `str.isalnum()` 再 casefold；「包含」要求较短侧 ≥MIN_SUBSTR=6（与轮 291/294/295 同一把尺）。
  H2 **甲这一档按方向拆三份**（只对已判为甲的枚拆；先命中先归，次序跑前写死）：
     甲全等＝存在某标题 norm 后与号内 norm **逐字相等**；
     甲子集＝甲全等不成立，且号内 norm 是某标题 norm 的**子串**（号内整段都落在标题里＝截短/别称）；
     甲嵌段＝前两者都不成立，但某标题 norm 出现在号内里（🔴 标题嵌在长号里，正是未决 61 说的那一支）。
     自证一：甲全等＋甲子集＋甲嵌段 **== 本轮自己算的甲**（逐值；不等 ⇒ RC=2「拆档尺对甲不闭合」）。
     自证二：甲整段 := 甲全等＋甲子集；逐种群报「甲整段＋甲嵌段 == 甲」。
     🔴 「甲子集」也算「号内 ⊆ 标题」＝整段方向；只有**甲嵌段**是「号内 ⊅ 标题」那一支。
  H3 敏感性一行（出路②的影响，🔴 只申报不改本轮结论、不改判据）：若采纳「必须整段（甲全等/甲子集）才算有依据」，
     有依据那一档从 甲 掉到 甲整段——逐种群报「掉多少枚、涉及几个项目、几个会话」，并按长度桶报掉的那批分布。
  H4 **丙档逐枚原文**（未决 60 的②）：逐枚打「行 id／pid 前 8／在不在靶族／长度／该行日期／窄尺命中的是哪个字符
     （《 还是 [n] 还是 【n】）／号内全文（截 200 字，`\n` 显式转义）」。🔴 只**申报形态**，不许硬套分类；
     丙 <10 枚 ⇒ 只报计数不写率（本轮预期就是 9 枚）。丁档若 >0 同样逐枚打。
  H5 长度分桶 × 子档（<40／40–79／80–119／≥120，桶内 <10 标「桶太小不写占比」）：每桶报
     {甲全等,甲子集,甲嵌段,乙前,乙后,丙,丁}；两种群各一份。
  H6 集中度（§0.13）：甲嵌段与丙两档各按日历日报分布与最大单日，另报涉及项目数/会话数。
     H6z（**首跑崩掉后补的同轮自证**，崩掉那份留档在 `输出/_logs/r296_s4_live_fail1.log`）：判读行误拿
     `stat[「全库][甲嵌段]` 取值（甲嵌段是**子档**，住在 `sub` 里）⇒ KeyError；同一台里 H6 那行又写错成
     「按 `grade` 的档名累加」，而 grade 只会返回 甲/乙前/乙后/丙/丁 ⇒ 甲嵌段永远计到 0，把真 23 枚读成「没有」。
     修法＝判读改拿 `sub`，并钉死一条自证：**甲嵌段/丙 的日历日之和必须等于计数器**，不等 ⇒ RC=2。
     🔴 这台首跑时全部数据行都打完了才崩，看上去「有读数」，但那两份聚合数其实是错的 ⇒ 崩掉的跑批不能当读数用。
  H7 六颗牙（合成夹具，先于任何取数；任一不落预期 ⇒ RC=2，拆档尺作废）：
     牙一 号内逐字==标题 ⇒ 甲全等；牙二 号内＝标题的前若干字（真子集）⇒ 甲子集（且≠甲全等）；
     牙三 号内＝前缀＋整条标题＋后缀 ⇒ 甲嵌段（🔴 不落甲子集，这就是本轮要量那一支）；
     牙四 号内与任何标题互不包含 ⇒ 丙；
     牙五 甲优先：号内＝标题嵌在长号里，且这段字面也出现在**更早**的 user 行 ⇒ 仍记甲嵌段（不许记乙前）；
     牙六 短号（norm 后 <MIN_SUBSTR）但逐字相等 ⇒ 甲全等（证明「相等」这一支不被 6 字地板吃掉）。
  H8 只读与原件：`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 必被拒；查询全打在 `Connection.backup` 副本上；
     调产品函数前把 `companion.db.DB_PATH` 钉到副本并清 `_CONN`；`list_papers(pid)` 抽样标题多重集与 SQL 直取逐字相等；
     原件 sha256＋mtime_ns＋size 跑前跑后逐字相等，并申报 `-wal`/`-shm`。任一不过 ⇒ RC=2 且不数。
退出码：0＝六牙咬住 ∧ 拆档两份自证过 ∧ 两种群各 ≥30 枚 ∧ 丙逐枚都有原文｜
  1＝判据指向不通过：**甲嵌段=0** ⇒ 未决 61 那条方向告警在实测上没有分子（该这么申报，并把措辞改回「甲就是号内≈标题」）｜
  2＝尺子/只读/牙/对账坏了｜3＝分母不足（不充当读数）。
天花板（写死）：① 本轮**不选**未决 61 的出路，只出它需要的两份数＋敏感性一行；
  ② 「号内 ⊆ 标题」不等于「这条引用可点」——可追溯（未接成编号）是另一码事（未决 57）；
  ③ 丙档逐枚只申报形态，「它到底是什么」需要人读，本轮不下结论；
  ④ 库里没有「当时落库经没经过清洗」的字节 ⇒ 不判；⑤ 屏面一字未看（无渲染产物）；
  ⑥ 分档池＝轮 270 存档那 30 台（未决 53，本台仍在池外）；⑦ 零产品代码、零模型调用、零新用例 ⇒ §0.7 植入不适用。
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

CAP = 300
KIND = "deliver"
MIN_SUBSTR = 6
PAIR_ANY = re.compile(r"《((?:(?!》)[\s\S]){1,%d})》" % CAP)
BRACKET = re.compile(r"\[\d{1,2}\]|【\d{1,2}】")
BUCKETS = [("<40", 0, 39), ("40-79", 40, 79), ("80-119", 80, 119), ("≥120", 120, 10 ** 9)]
SUBS = ["甲全等", "甲子集", "甲嵌段"]
GRADES = ["甲", "乙前", "乙后", "丙", "丁"]


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ H296_RC=%d" % (msg, code))
    sys.exit(code)


def norm(s):
    return "".join(ch for ch in (s or "") if ch.isalnum()).casefold()


def contains(hay, needle):
    h, n = norm(hay), norm(needle)
    if not h or not n:
        return False
    return min(len(h), len(n)) >= MIN_SUBSTR and (n in h or h in n)


def in_user(user_blob, inner):
    h, n = norm(user_blob), norm(inner)
    return bool(h) and len(n) >= MIN_SUBSTR and n in h


def grade(inner, proj_titles, earlier_user, later_user, has_user):
    hit_title = any(contains(inner, t) or norm(inner) == norm(t) for t in proj_titles)
    e = bool(earlier_user) and in_user(earlier_user, inner)
    l = bool(later_user) and in_user(later_user, inner)
    if hit_title:
        return "甲", e, l
    if not has_user:
        return "丁", False, False
    if e:
        return "乙前", False, False
    if l:
        return "乙后", False, False
    return "丙", False, False


def subgrade(inner, proj_titles):
    """只对已判为甲的枚拆三份（次序＝H2 跑前写死：全等 → 子集 → 嵌段）。"""
    n_in = norm(inner)
    n_t = [norm(t) for t in proj_titles if norm(t)]
    if n_in and any(n_in == t for t in n_t):
        return "甲全等"
    if n_in and any(n_in in t for t in n_t):
        return "甲子集"
    if any(t in n_in for t in n_t):
        return "甲嵌段"
    return None


def teeth():
    titles = ["MechAgents: Large language model multi-agent framework for remote sensing", "短名"]
    earlier = ("你上一轮说：详见《MechAgents: Large language model multi-agent framework for remote sensing》"
               "这篇后面的长段落，另外我手上有一批高光谱遥感图像想找发 IEEE 的期刊")
    bad = []

    def chk(tag, got, want, extra=""):
        out("H7｜%s 实得=%s 期望=%s%s" % (tag, got, want, extra))
        if got != want:
            bad.append(tag)

    chk("牙一 号内逐字==标题", subgrade(titles[1], titles), "甲全等")
    chk("牙二 号内==标题前若干字", subgrade("MechAgents: Large language model multi", titles), "甲子集")
    chk("牙三 标题嵌在长号里",
        subgrade("综述部分提到 " + titles[0] + " 这一框架时还补了两句背景说明", titles), "甲嵌段")
    chk("牙四 互不包含", subgrade("完全无关的自造字面占位内容内容", titles), None, "（None＝压根不该进拆档尺，丙走另一支）")
    inner5 = "先看一段引入 " + titles[0] + " 然后继续讲别的事情"
    g5, e5, _ = grade(inner5, titles, earlier, "", True)
    chk("牙五 甲优先（嵌段＋同段也出现在更早 user 行）",
        "%s/%s" % (g5, subgrade(inner5, titles)), "甲/甲嵌段", "｜overlap_早=%s（甲优先把乙前压住）" % e5)
    chk("牙六 短号逐字相等", subgrade("短名A", ["短名 a"]), "甲全等",
        "（norm 后 3 字 <MIN_SUBSTR=%d，靠「相等」那一支接住，不被 6 字地板吃掉）" % MIN_SUBSTR)
    if bad:
        die(2, "H7 牙齿没咬住：%s ⇒ 拆档尺没分辨力，本轮作废" % bad)
    out("H7｜TEETH=OK｜六颗牙全咬住｜MIN_SUBSTR=%d 归一化＝只留 isalnum 再 casefold" % MIN_SUBSTR)


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.conversation import mentor
        from companion.memory import paper_memory
    except Exception as e:
        die(2, "H0 认路哨兵：import 失败 %r ⇒ 测不了不是线上坏" % (e,))
    narrow = getattr(mentor, "_CITE_TRACE", None)
    strip = getattr(mentor, "strip_dangling_citations", None)
    lp = getattr(paper_memory, "list_papers", None)
    if narrow is None or not hasattr(narrow, "pattern") or strip is None or lp is None:
        die(2, "H0 读不到 _CITE_TRACE/strip_dangling_citations/list_papers ⇒ 字节与假设的不是同一份")

    teeth()

    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "H8 库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns, os.stat(p).st_size

    sha0, mt0, sz0 = stat_of(src)
    side = {}
    for suf in ("-wal", "-shm"):
        p = src + suf
        side[suf] = stat_of(p) if os.path.exists(p) else None
    out("H8｜原件跑前 %s sha=%s mtime_ns=%d size=%d｜旁证=%s"
        % (src, sha0, mt0, sz0, {k: (v[:2] if v else "不存在") for k, v in side.items()}))
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "H8 只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r296_probe_write(x)")
            die(2, "H8 RO 自证失败：CREATE 成功 ⇒ 不是物理只读")
        except sqlite3.OperationalError:
            out("H8｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写")
        dst_path = os.path.join(tempfile.gettempdir(), "r296_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
    except SystemExit:
        raise
    except Exception as e:
        die(2, "H8 副本建立失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("H8b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    for tbl, need in [("messages", {"id", "conversation_id", "role", "content", "meta_json", "created_at"}),
                      ("conversations", {"id", "project_id"}),
                      ("papers", {"project_id", "paper_json"}),
                      ("projects", {"id"})]:
        got = {r[1] for r in dst.execute("PRAGMA table_info(%s)" % tbl)}
        miss = sorted(need - got)
        if miss:
            die(2, "H0 列名现读 %s 缺 %s" % (tbl, miss))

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

    samp = sorted(proj_ids)[:6]
    for pid in samp:
        try:
            mem = lp(pid)
        except Exception as e:
            die(2, "H8 产品 list_papers(%s) 取不到：%r" % (str(pid)[:8], e))
        ms = sorted(norm(str(t.get("title"))) for t in mem if t.get("title"))
        if ms != sorted(norm(t) for t in titles_by_pid.get(pid, [])):
            die(2, "H8 对账：标题多重集与产品 list_papers 不符（%s）⇒ 复刻的不是产品那条查询" % str(pid)[:8])
    out("H8c｜RECON=OK｜抽样 %d 个项目标题多重集与 list_papers 逐字相等" % len(samp))

    users = {}
    for cid, content, created in dst.execute(
            "SELECT conversation_id, content, created_at FROM messages WHERE role='user' ORDER BY created_at"):
        users.setdefault(cid, []).append((str(created or ""), content or ""))

    rows = dst.execute("SELECT m.id, m.conversation_id, c.project_id, m.content, m.meta_json, m.created_at "
                       "FROM messages m LEFT JOIN conversations c ON c.id=m.conversation_id "
                       "WHERE m.role='assistant' ORDER BY m.created_at").fetchall()

    stat, sub, bucket = {}, {}, {}
    for pop in ("全库", "靶族"):
        stat[pop] = {g: 0 for g in GRADES}
        sub[pop] = {s: 0 for s in SUBS}
        sub[pop]["未闭合"] = 0
        bucket[pop] = {b[0]: {s: 0 for s in SUBS + ["丙"]} for b in BUCKETS}
        stat[pop].update(n=0, rows=set(), pids=set(), cids=set())
        sub[pop + "_drop"] = {"pids": set(), "cids": set(), "rows": set()}
    days = {"甲嵌段": {}, "丙": {}}
    bing = []
    n_deliver = 0
    for mid, cid, pid, content, meta, created in rows:
        try:
            k = (json.loads(meta) if meta else {}).get("kind")
        except Exception:
            k = None
        if k != KIND:
            continue
        n_deliver += 1
        t = content or ""
        cands = PAIR_ANY.findall(t)
        if not cands:
            continue
        in_target = bool(narrow.search(t)) and strip(t, []) == t
        ul = users.get(cid, [])
        earlier = "\n".join(c for s, c in ul if s < str(created or ""))
        later = "\n".join(c for s, c in ul if s > str(created or ""))
        pt = titles_by_pid.get(pid, [])
        m_hit = narrow.search(t)
        hit_char = (m_hit.group(0)[:6] if m_hit else "(无)")
        for inner in cands:
            g, _, _ = grade(inner, pt, earlier, later, bool(ul))
            sg = subgrade(inner, pt) if g == "甲" else None
            if g == "甲" and sg is None:
                die(2, "H2 拆档不闭合：一枚甲既不是全等/子集/嵌段（行 %s 号内前 30 字 %r）"
                    % (str(mid), inner[:30]))
            pops = ["全库"] + (["靶族"] if in_target else [])
            for pop in pops:
                stat[pop][g] += 1
                stat[pop]["n"] += 1
                stat[pop]["rows"].add(mid)
                if pid:
                    stat[pop]["pids"].add(pid)
                if cid:
                    stat[pop]["cids"].add(cid)
                if sg:
                    sub[pop][sg] += 1
                if g == "甲" and sg == "甲嵌段":
                    d = sub[pop + "_drop"]
                    d["pids"].add(pid)
                    d["cids"].add(cid)
                    d["rows"].add(mid)
                for tag, lo, hi in BUCKETS:
                    if lo <= len(inner) <= hi:
                        bucket[pop][tag][sg or g] += 1
                        break
            if sg == "甲嵌段":
                days["甲嵌段"][str(created)[:10]] = days["甲嵌段"].get(str(created)[:10], 0) + 1
            if g in ("丙", "丁") and len(bing) < 12:
                bing.append(dict(g=g, in_t=in_target, mid=str(mid), pid=(str(pid)[:8] if pid else "(无)"),
                                 len=len(inner), day=str(created)[:10], ch=hit_char.replace("\n", "\\n"),
                                 s=inner[:200].replace("\n", "\\n")))
            if g == "丙":
                days["丙"][str(created)[:10]] = days["丙"].get(str(created)[:10], 0) + 1

    for pop in ("全库", "靶族"):
        s, sb = stat[pop], sub[pop]
        tot = sum(s[g] for g in GRADES)
        if tot != s["n"]:
            die(2, "H1 逐枚归属自证不过（%s：%d != %d）" % (pop, tot, s["n"]))
        if sb["甲全等"] + sb["甲子集"] + sb["甲嵌段"] != s["甲"] or sb["未闭合"] != 0:
            die(2, "H2 自证一不过（%s：全等%d＋子集%d＋嵌段%d != 甲%d）⇒ 拆档尺漏枚"
                % (pop, sb["甲全等"], sb["甲子集"], sb["甲嵌段"], s["甲"]))
        out("H1｜种群=%s 枚=%d（有《…》的行=%d 项目=%d 会话=%d）｜五档=%s"
            % (pop, s["n"], len(s["rows"]), len(s["pids"]), len(s["cids"]), {g: s[g] for g in GRADES}))
        out("H2｜  拆档=%s｜甲整段（全等＋子集）=%d｜自证一过（三份之和==甲）"
            % ({k: sb[k] for k in SUBS}, sb["甲全等"] + sb["甲子集"]))
        d = sub[pop + "_drop"]
        out("H3｜  敏感性（若采纳整段硬键，只申报不改判据）：%s 有依据档 %d → %d，掉 %d 枚｜涉及项目=%d 会话=%d 行=%d"
            % (pop, s["甲"], sb["甲全等"] + sb["甲子集"], sb["甲嵌段"],
               len(d["pids"]), len(d["cids"]), len(d["rows"])))

    # 🔴 同轮自证（首跑就是因为缺这一格，把 `if g == "甲嵌段"` 写错着也没被发现）：
    # 日历日之和必须等于计数器之和，否则 H6 那两行是假的「0」。
    if sum(days["甲嵌段"].values()) != sub["全库"]["甲嵌段"]:
        die(2, "H6 集中度自证不过：甲嵌段按日之和=%d != 计数器=%d ⇒ 那行读数作废（键错或漏计）"
            % (sum(days["甲嵌段"].values()), sub["全库"]["甲嵌段"]))
    if sum(days["丙"].values()) != stat["全库"]["丙"]:
        die(2, "H6 集中度自证不过：丙按日之和=%d != 计数器=%d" % (sum(days["丙"].values()), stat["全库"]["丙"]))
    out("H6z｜自证过：甲嵌段 %d 枚铺在 %d 天｜丙 %d 枚铺在 %d 天（日之和==计数器）"
        % (sub["全库"]["甲嵌段"], len(days["甲嵌段"]), stat["全库"]["丙"], len(days["丙"])))

    for pop in ("全库", "靶族"):
        parts = []
        for tag, lo, hi in BUCKETS:
            b = bucket[pop][tag]
            nb = sum(b.values())
            parts.append("%s：%d 枚 %s%s" % (tag, nb, dict((k, v) for k, v in b.items() if v),
                                             "" if nb >= 10 else "（桶太小不写占比）"))
        out("H5｜长度分桶×子档（种群=%s）｜" % pop + "｜".join(parts))
    for k in ("甲嵌段", "丙"):
        out("H6｜%s 最大单日=%s（全库计数=%d）" % (k, sorted(days[k].items(), key=lambda kv: -kv[1])[:2],
                                                days[k] and sum(days[k].values()) or 0))
    out("H4｜丙／丁逐枚原文（最多打 12 枚，全库计数=%d 靶族内=%d）"
        % (stat["全库"]["丙"], sum(1 for x in bing if x["g"] == "丙" and x["in_t"])))
    for x in bing:
        out("H4｜  枚=%s 档=%s 在靶族=%s｜pid=%s 行=%s len=%d 日=%s 窄尺命中=%r｜号内=%r"
            % (bing.index(x) + 1, x["g"], x["in_t"], x["pid"], x["mid"], x["len"], x["day"], x["ch"], x["s"]))

    n_all, n_tgt = stat["全库"]["n"], stat["靶族"]["n"]
    if n_all < 30 or n_tgt < 30:
        RC = 3
        out("判读：全库枚=%d 靶族枚=%d（地板各 30）⇒ 计数照打、不充当读数 ⇒ H296_RC=3" % (n_all, n_tgt))
    elif sub["全库"]["甲嵌段"] == 0 and sub["靶族"]["甲嵌段"] == 0:
        RC = 1
        out("判读：甲嵌段=0（两种群都是）⇒ 未决 61 那条方向告警**在实测上没有分子**，甲这一档实际全是「号内 ⊆ 标题」那一支；"
            "本轮该这么申报并把台账措辞按这一格改口 ⇒ H296_RC=1")
    else:
        RC = 0
        sa, st = stat["全库"], sub["全库"]
        out("判读：六牙咬住 ∧ 拆档两份自证过 ∧ 丙逐枚有原文 ⇒ 未决 61 要的两份数有了：全库 甲=%d 里 "
            "甲全等=%d／甲子集=%d／甲嵌段=%d（甲整段=%d）；靶族 甲=%d 里 甲嵌段=%d ⇒ 若采纳整段硬键，"
            "有依据档从 %d 掉到 %d（掉 %d 枚）——🔴 本轮没选出路，只出数；丙档 %d 枚原文已打，措辞仍未下结论 ⇒ H296_RC=0"
            % (sa["甲"], st["甲全等"], st["甲子集"], st["甲嵌段"], st["甲全等"] + st["甲子集"],
               stat["靶族"]["甲"], sub["靶族"]["甲嵌段"], sa["甲"], st["甲全等"] + st["甲子集"], st["甲嵌段"],
               sa["丙"]))
    sha1, mt1, sz1 = stat_of(src)
    if (sha1, mt1, sz1) != (sha0, mt0, sz0):
        die(2, "H8 原件被碰了：跑前 (%s,%d,%d) 跑后 (%s,%d,%d)" % (sha0, mt0, sz0, sha1, mt1, sz1))
    out("H8z｜原件跑后 sha=%s mtime_ns=%d size=%d 逐字等于跑前 ⇒ 线上库未被碰" % (sha1, mt1, sz1))
    out("H296_RC=%d｜零产品代码、零模型调用（拆档与包含判定都是纯函数，一次外呼都没发）｜行级口径：kind=%s 行=%d"
        % (RC, KIND, n_deliver))
    return RC


if __name__ == "__main__":
    sys.exit(main())
