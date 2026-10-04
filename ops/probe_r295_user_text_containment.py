r"""轮 295 S1：`《…》` 号内文本到底是**篇名**还是**复述同会话用户原话**——逐枚分档（零模型、物理只读）。

起跑（容器里跑；本机干跑同一份文件，库换成仓内被跟踪那份）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py E:/AIC智能体迁移包/输出/scripts/probe_r295_user_text_containment.py
  本机干跑：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u \
    ../../输出/scripts/probe_r295_user_text_containment.py
  起跑前先跑合成行自检：PYTHONUTF8=1 python 输出/_scratch/selftest_r295_logic.py   （期望 SELF＝OK）

为什么要这一台（现读台账与读数，不是回忆）：轮 293 看全库最长 5 枚《…》的字面，写进未决 60 说「像复述用户原话」；
轮 294（`输出/_logs/r294_s4_live.log`）在**靶族里**逐档实测，新增候选逐枚落 ①（＝命中本项目 papers 某篇标题）⇒
那句在靶族内被驳回，未决 60 因此收窄成「**靶族外**那批长号到底是不是篇名」。本台就是它的①：拿同会话的 user 行
做逐字包含比对，把每一枚《…》分到五档里去。🔴 本轮不动任何判据（未决 57/59/60 的处置仍等拍板）。

跑前写死的判据（跑完不许改口径；改判据＝换测试）：
  G0 认路哨兵：`mentor._CITE_TRACE`/`strip_dangling_citations` 取不到、messages/conversations/papers/projects
     现读列名缺一个、或 `paper_memory.list_papers` 不可用 ⇒ RC=2 且不出数。
  G1 种群（两个都算，🔴 分开报，不许合并成一个分母）：
     P-全库＝kind 现读=='deliver' 的 assistant 行里有成对 `《…》` 的那些（轴 B 量法：遇第一个 `》` 即闭合，上限 300）；
     P-靶族＝其中「窄尺认 ∧ `strip_dangling_citations(正文, [])` 逐字不变」的那批（＝轮 290/294 的靶族口径）。
     每枚《…》另报它在不在靶族里（一枚一行可能同时在两个种群）。
  G2 五档（逐枚唯一归类，先命中先归；次序与理由都是跑前写死的）：
     甲＝命中**本项目** papers 某篇标题（归一化逐字相等，或较短侧 ≥MIN_SUBSTR 且互相包含）＝有篇名依据；
     乙前＝甲不成立，且被**同一 conversation 内 created_at 早于本行**的某条 user 行逐字包含（＝复述用户原话，时间上成立）；
     乙后＝甲、乙前都不成立，但被 created_at **晚于**本行的 user 行包含 ⇒ 🔴 时间不对，只能算「同库后文出现过的字面」，
        **不许当复述依据**（申报单列，别并进乙前）；
     丙＝都不是（＝既没篇名依据、也不像复述用户话 ⇒ 需要产品侧处置的那一族，本轮只数不处置）；
     丁＝该 conversation 压根取不到 user 行 ⇒ 这一枚**没判据**，只报计数（🔴 丁>0 时不许把丙当成全库结论）。
     归一化＝只留 `str.isalnum()` 再 casefold（与轮 291/294 同一把尺）；「包含」要求较短侧 ≥MIN_SUBSTR=6。
  G3 重叠申报（不是分档）：同时满足甲与乙前的枚数（＝篇名也出现在用户输入里，很正常）与同时满足甲与乙后的枚数。
     🔴 重叠只申报，不改分档结果；它同时是「乙前这一档不会把真篇名误吞」的证据。
  G4 长度分桶对照（把轮 293 的分布与本轮的分档接起来）：号内原始长度 <40／40–79／80–119／≥120 四桶，
     每桶报五档计数；🔴 只报分布不合成一句率（§0.13），且**每桶单独报样本数**，桶内 <10 就标「桶太小不写占比」。
  G5 集中度（§0.13）：每档按日历日报分布与最大单日；乙前／丙两档另报「涉及几个项目、几个 conversation」。
  G6 五条牙（合成夹具，先于任何取数；任一不落预期档 ⇒ RC=2，本轮普查作废）：
     牙一 号内＝本项目某篇标题 ⇒ 甲；牙二 号内＝user 原文里的一段（不是任何标题）⇒ 乙前；
     牙三 号内＝既非标题也非 user 子串 ⇒ 丙；牙四 该会话没有 user 行 ⇒ 丁；
     牙五 号内＝标题且标题也出现在**更晚**那条 user 行 ⇒ 甲 ＋ overlap_late=1（证明甲优先、乙后被压住）。
  G7 与线上库对账：`paper_memory.list_papers(pid)` 现读的标题多重集必须等于本轮 SQL 直取的那份（轮 291 就是
     栽在把 list[dict] 直接喂进归一化 ⇒ 比的是 dict 的键）；不等 ⇒ RC=2 且不出数。
     对账只打在**副本**上（`companion.db.DB_PATH` 已钉到副本且 `_CONN` 置空）。
  G8 只读与原件：`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 必被拒；查询全打在 `Connection.backup` 的副本上；
     原件 sha256＋mtime_ns＋size 跑前跑后逐字相等，并申报 `-wal`/`-shm`。任一不过 ⇒ RC=2 且不数。
退出码：0＝五颗牙咬住 ∧ 两种群逐枚都有归属（甲乙前乙后丙丁之和==枚数）∧ 每种群 ≥30 枚｜
  1＝判据指向不通过：P-靶族里出现丙或乙前（轮 294 已测「靶族内新增候选全落①」）⇒ 与上一轮读数矛盾，本轮该这么申报并回去查尺子｜
  2＝尺子/只读/牙/对账坏了｜3＝分母不足（不充当读数）。
天花板（写死）：① 只答「号内文本像谁」，**不判**该不该为此动清洗/窄尺（那是未决 57/59/60 的拍板）；
  ② 「被 user 原文包含」＝字面关系，**不等于**语义上就是复述（用户也可能粘贴过论文摘要）⇒ 结论措辞只能到「字面被包含」；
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

CAP = 300
KIND = "deliver"
MIN_SUBSTR = 6
PAIR_ANY = re.compile(r"《((?:(?!》)[\s\S]){1,%d})》" % CAP)
BUCKETS = [("<40", 0, 39), ("40-79", 40, 79), ("80-119", 80, 119), ("≥120", 120, 10 ** 9)]
GRADES = ["甲", "乙前", "乙后", "丙", "丁"]


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ G295_RC=%d" % (msg, code))
    sys.exit(code)


def norm(s):
    return "".join(ch for ch in (s or "") if ch.isalnum()).casefold()


def contains(hay, needle):
    h, n = norm(hay), norm(needle)
    if not h or not n:
        return False
    return min(len(h), len(n)) >= MIN_SUBSTR and (n in h or h in n)


def in_user(user_blob, inner):
    """单向：号内文本（归一化后 ≥MIN_SUBSTR）**整段出现在** user 原文里。
    🔴 不做反向包含——反向会把「user 那句短话刚好被长号包住」也算成复述，方向是反的。"""
    h, n = norm(user_blob), norm(inner)
    return bool(h) and len(n) >= MIN_SUBSTR and n in h


def grade(inner, proj_titles, earlier_user, later_user, has_user):
    """逐枚唯一归类（甲→丁，先命中先归）。返回 (档, 是否甲∧乙前, 是否甲∧乙后)。"""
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


def teeth():
    """五颗牙：只喂纯函数，不落库。任一不合预期 ⇒ die(2)。"""
    titles = ["MechAgents: Large language model multi-agent framework", "短名"]
    earlier = ("你上一轮说：帮我看看《MechAgents: Large language model multi-agent framework》这篇，"
               "另外我手上有一批高光谱遥感图像想找发 IEEE 的期刊")
    later = "后面我又贴了《另一篇无关的标题占位符》进来"
    bad = []
    g1, e1, l1 = grade("MechAgents: Large language model multi-agent framework", titles, earlier, later, True)
    out("G6｜牙一（号内＝本项目篇名）档=%s 期望=甲｜overlap_早=%s overlap_晚=%s" % (g1, e1, l1))
    if g1 != "甲":
        bad.append("牙一")
    g2, _, _ = grade("一批高光谱遥感图像想找发 IEEE 的期刊", titles, earlier, later, True)
    out("G6｜牙二（号内＝user 原文一段，不是标题）档=%s 期望=乙前" % g2)
    if g2 != "乙前":
        bad.append("牙二")
    g3, _, _ = grade("完全无关的自造字面占位内容", titles, "帮我改改简历", later, True)
    out("G6｜牙三（都不是）档=%s 期望=丙" % g3)
    if g3 != "丙":
        bad.append("牙三")
    g4, _, _ = grade("任何字面内容都可以", [], "", "", False)
    out("G6｜牙四（会话没有 user 行）档=%s 期望=丁" % g4)
    if g4 != "丁":
        bad.append("牙四")
    titles2 = ["另一篇无关的标题占位符"]
    g5, e5, l5 = grade("另一篇无关的标题占位符", titles2, "", later, True)
    out("G6｜牙五（标题且只出现在更晚的 user 行）档=%s 期望=甲｜overlap_晚=%s 期望=True（证明甲优先、乙后被压住）"
        % (g5, l5))
    if g5 != "甲" or l5 is not True or e5 is not False:
        bad.append("牙五")
    if bad:
        die(2, "G6 牙齿没咬住：%s ⇒ 分档函数没分辨力，普查作废" % bad)
    out("G6｜TEETH=OK｜五颗牙全咬住｜MIN_SUBSTR=%d 归一化＝只留 isalnum 再 casefold" % MIN_SUBSTR)


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.conversation import mentor
        from companion.memory import paper_memory
    except Exception as e:
        die(2, "G0 认路哨兵：import 失败 %r ⇒ 测不了不是线上坏" % (e,))
    narrow = getattr(mentor, "_CITE_TRACE", None)
    strip = getattr(mentor, "strip_dangling_citations", None)
    lp = getattr(paper_memory, "list_papers", None)
    if narrow is None or not hasattr(narrow, "pattern") or strip is None or lp is None:
        die(2, "G0 读不到 _CITE_TRACE/strip_dangling_citations/list_papers ⇒ 字节与假设的不是同一份")

    teeth()

    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "G8 库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns, os.stat(p).st_size

    sha0, mt0, sz0 = stat_of(src)
    side = {}
    for suf in ("-wal", "-shm"):
        p = src + suf
        side[suf] = stat_of(p) if os.path.exists(p) else None
    out("G8｜原件跑前 %s sha=%s mtime_ns=%d size=%d｜旁证=%s"
        % (src, sha0, mt0, sz0, {k: (v[:2] if v else "不存在") for k, v in side.items()}))
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "G8 只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r295_probe_write(x)")
            die(2, "G8 RO 自证失败：CREATE 成功 ⇒ 不是物理只读")
        except sqlite3.OperationalError:
            out("G8｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写")
        dst_path = os.path.join(tempfile.gettempdir(), "r295_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
    except SystemExit:
        raise
    except Exception as e:
        die(2, "G8 副本建立失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("G8b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    for tbl, need in [("messages", {"id", "conversation_id", "role", "content", "meta_json", "created_at"}),
                      ("conversations", {"id", "project_id"}),
                      ("papers", {"project_id", "paper_json"}),
                      ("projects", {"id"})]:
        got = {r[1] for r in dst.execute("PRAGMA table_info(%s)" % tbl)}
        miss = sorted(need - got)
        if miss:
            die(2, "G0 列名现读 %s 缺 %s" % (tbl, miss))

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

    def ntitle(v):
        return norm(str(v)) if v else ""

    samp = sorted(proj_ids)[:6]
    for pid in samp:
        try:
            mem = lp(pid)
        except Exception as e:
            die(2, "G7 产品 list_papers(%s) 取不到：%r ⇒ 对账通道坏了" % (str(pid)[:8], e))
        ms = sorted(ntitle(t.get("title")) for t in mem if t.get("title"))
        if ms != sorted(ntitle(t) for t in titles_by_pid.get(pid, [])):
            die(2, "G7 对账：标题多重集与产品 list_papers 不符（%s：%d vs %d）⇒ 复刻的不是产品那条查询"
                % (str(pid)[:8], len(ms), len(titles_by_pid.get(pid, []))))
    out("G7｜RECON=OK｜抽样 %d 个项目的标题多重集与产品 list_papers 逐字相等（titles 都是 dict，取 .get('title')）"
        % len(samp))

    users = {}
    for cid, content, created in dst.execute(
            "SELECT conversation_id, content, created_at FROM messages WHERE role='user' ORDER BY created_at"):
        users.setdefault(cid, []).append((str(created or ""), content or ""))

    rows = dst.execute("SELECT m.id, m.conversation_id, c.project_id, m.content, m.meta_json, m.created_at "
                       "FROM messages m LEFT JOIN conversations c ON c.id=m.conversation_id "
                       "WHERE m.role='assistant' ORDER BY m.created_at").fetchall()

    stat = {}
    for pop in ("全库", "靶族"):
        stat[pop] = {g: 0 for g in GRADES}
        stat[pop].update(n=0, rows=set(), olde=0, ollet=0, pids=set(), cids=set())
    bucket = {pop: {b[0]: {g: 0 for g in GRADES} for b in BUCKETS} for pop in ("全库", "靶族")}
    days = {g: {} for g in GRADES}
    long_ex = {}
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
        for inner in cands:
            g, ov_e, ov_l = grade(inner, pt, earlier, later, bool(ul))
            pops = ["全库"] + (["靶族"] if in_target else [])
            for pop in pops:
                s = stat[pop]
                s[g] += 1
                s["n"] += 1
                s["rows"].add(mid)
                if g == "甲" and ov_e:
                    s["olde"] += 1
                if g == "甲" and ov_l:
                    s["ollet"] += 1
                if pid:
                    s["pids"].add(pid)
                if cid:
                    s["cids"].add(cid)
            for tag, lo, hi in BUCKETS:
                if lo <= len(inner) <= hi:
                    for pop in pops:
                        bucket[pop][tag][g] += 1
                    if tag == "≥120" and len(inner) > long_ex.get("len", 0):
                        long_ex = {"len": len(inner), "g": g, "s": inner[:30].replace("\n", "\\n"),
                                   "pid": str(pid)[:8] if pid else "(无)"}
                    break
            d = str(created)[:10]
            days[g][d] = days[g].get(d, 0) + 1
    for pop in ("全库", "靶族"):
        s = stat[pop]
        tot = sum(s[g] for g in GRADES)
        if tot != s["n"]:
            die(2, "G1 逐枚归属自证不过（%s：%d != %d）⇒ 有枚没进档" % (pop, tot, s["n"]))
        out("G1｜种群=%s 枚=%d（有《…》的行=%d 项目=%d 会话=%d）｜五档=%s"
            % (pop, s["n"], len(s["rows"]), len(s["pids"]), len(s["cids"]), {g: s[g] for g in GRADES}))
        out("G3｜  重叠申报：甲∧乙前=%d｜甲∧乙后=%d（只申报不改档；甲优先已把乙后压住）" % (s["olde"], s["ollet"]))
    out("G2｜说明：两种群可重叠（靶族是全库的子集）；行数=%d 行级口径另报（本轮以枚为单位，与轮 294 的行级数不互换）"
        % n_deliver)
    for pop in ("全库", "靶族"):
        parts = []
        for tag, lo, hi in BUCKETS:
            b = bucket[pop][tag]
            nb = sum(b[g] for g in GRADES)
            parts.append("%s：%d 枚 %s%s" % (tag, nb, {g: b[g] for g in GRADES if b[g]},
                                             "" if nb >= 10 else "（桶太小不写占比）"))
        out("G4｜长度分桶×五档（种群=%s）｜" % pop + "｜".join(parts))
    for g in ["乙前", "丙"]:
        s = stat["全库"]
        out("G5｜档=%s 计数=%d 最大单日=%s｜涉及项目=%d 会话=%d"
            % (g, s[g], sorted(days[g].items(), key=lambda kv: -kv[1])[:2], len(s["pids"]), len(s["cids"])))
    out("G5｜最长一枚（全库 ≥120 桶里挑）=%s" % long_ex)

    n_all, n_tgt = stat["全库"]["n"], stat["靶族"]["n"]
    if n_all < 30 or n_tgt < 30:
        RC = 3
        out("判读：全库枚=%d 靶族枚=%d（地板各 30）⇒ 计数照打、不充当读数 ⇒ G295_RC=3" % (n_all, n_tgt))
    elif stat["靶族"]["丙"] or stat["靶族"]["乙前"]:
        RC = 1
        out("判读：靶族里出现 丙=%d／乙前=%d ⇒ 与轮 294 的「靶族内新增候选逐枚落 ①」矛盾（两把尺同库）⇒ "
            "本轮该这么申报并回去查尺子 ⇒ G295_RC=1" % (stat["靶族"]["丙"], stat["靶族"]["乙前"]))
    else:
        RC = 0
        s = stat["全库"]
        out("判读：五牙咬住 ∧ 对账过 ∧ 两种群逐枚都有归属 ⇒ 靶族外那批的字面归因量到了：全库 %d 枚里 甲=%d 乙前=%d "
            "乙后=%d 丙=%d 丁=%d（靶族 %d 枚里 甲=%d，其余档为 0）⇒ 未决 60 的①有了分母，处置仍等拍板；"
            "🔴 「被 user 原文逐字包含」只到字面关系，不等于语义上就是复述 ⇒ G295_RC=0"
            % (s["n"], s["甲"], s["乙前"], s["乙后"], s["丙"], s["丁"], n_tgt, stat["靶族"]["甲"]))
    sha1, mt1, sz1 = stat_of(src)
    if (sha1, mt1, sz1) != (sha0, mt0, sz0):
        die(2, "G8 原件被碰了：跑前 (%s,%d,%d) 跑后 (%s,%d,%d)" % (sha0, mt0, sz0, sha1, mt1, sz1))
    out("G8z｜原件跑后 sha=%s mtime_ns=%d size=%d 逐字等于跑前 ⇒ 线上库未被碰" % (sha1, mt1, sz1))
    out("G295_RC=%d｜零产品代码、零模型调用（分档与包含判定都是纯函数，一次外呼都没发）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())
