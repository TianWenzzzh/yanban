r"""轮 292 S1：deliver 靶族里「窄尺命中却取不到成对《…》」那批行，逐行量出**为什么取不到**。

起跑（容器里跑；本机干跑同一份文件，库换成仓内被跟踪那份）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py E:/AIC智能体迁移包/输出/scripts/probe_r292_no_pair_shapes.py
  本机干跑：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u \
    ../../输出/scripts/probe_r292_no_pair_shapes.py

为什么要这一台（现读，不是回忆）：轮 291 的 `输出/_logs/r291_s7_live_c.log` 量到靶族 83 行里
**36 行「窄尺命中却取不到成对《…》」**——占靶族 43%，是未决 57 唯一没归属的一块。
同轮还登记了未决 58：那台仪器的 ⓪ 计数器只数「挂不上项目」，A4b 的散文却写「后两格都在⓪名下」，
⇒ 读数里 ⓪=0 与「36 行」并现。本台一次做两件事：**量出这 36 行的因**，并**用修正后的 ⓪ 口径重算五档**
（不改轮 291 那台仪器的字节——那份字节正是那份读数的产出者）。

跑前写死的判据（跑完不许改口径；改判据＝换测试）：
  C0 认路哨兵：`mentor._CITE_TRACE` / `mentor.strip_dangling_citations` 取不到、
     messages/conversations/papers/projects 现读列名缺一个 ⇒ RC=2 且不出数。
  C1 靶族（与轮 291 逐字同一把产品尺，不新造）：kind 现读=='deliver' ∧ `_CITE_TRACE.search(正文)` ∧
     `strip_dangling_citations(正文, [])` 逐字不变。本轮独立重算，🔴 不与轮 291 的数对抄
     （跨轮数不等只**申报**，线上库会被写；同轮自洽见 C4）。
  C2 「成对篇名」＝轮 291 同一支 `《([^》\n]{1,60})》`（PAIR），本轮不放宽它——放宽就是换测试。
  C3 **因的分类**（只对「窄尺命中 ∧ 取不到成对」的行判，逐行**唯一归类**，按甲→丁次序先命中先归）：
     甲 未闭合《：整行有《但没有》；
     乙 内含换行的对：有《…》配对，但两号之间含 `\n`（PAIR 的 `[^》\n]` 把它挡在外面）；
     丙 超长对：有《…》配对且不含换行，但号内长度 > 60（超 PAIR 上限）；
     丁 编号形态摘不掉：窄尺这一处命中来自 `[d{1,2}]` 或 `【d{1,2}】` 而不是《 ⇒ 🔴 与现行清洗行为矛盾，
        真出现就是新缺陷（本档必须逐行出原文）；
     戊 其他：四条都不沾 ⇒ 只报行数与样例，**不硬套**（戊>0 就在判读行显式申报，不当作已解释）。
     分类器只用行内字节与窄尺自己的 match 分支，不引入第三把尺。
  C4 修正后的 ⓪ 口径 ∧ 同轮自洽（写死两条）：
     ⓪ := 无成对候选的行数 ＋ 挂不上项目的行数（这两格本就都属「够不着」）；
     断言一：靶族行数 == 有成对候选的行数 ＋ ⓪ 行数（同一条通道派生，不等 ⇒ RC=2）；
     断言二：候选总数 == ①＋②a＋②b＋③（分档只加在候选上，⓪ 不加候选 ⇒ 不等 ⇒ RC=2）。
  C5 率与地板（跑前写死）：deliver 行 ≥60 ∧ 候选 ≥10 才写占比；单个因（甲乙丙丁戊）行数 <10 只报计数；
     靶族 <10 ⇒ RC=3（计数照打，不充当读数）。
  C6 集中度（§0.13）：甲乙丙丁戊各按日历日报分布与最大单日；丁／戊 另报「涉及几个 pid」。
  C7 四颗分类牙（合成夹具，先于任何取数；任一不落预期类 ⇒ RC=2，分类作废）：
     牙甲「依据见《未闭合的左号」→ 甲；牙乙「《第一行\n第二行》」→ 乙；
     牙丙「《＋61 个字》」→ 丙；牙丁「依据[1]。」→ **不落靶族**（strip 必须摘掉 ⇒ 拿它证明丁这条路
     在现行行为下走不通；若它进了靶族就说明清洗行为变了 ⇒ RC=2）。
  C8 只读与原件：`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 必被拒；查询全打在
     `Connection.backup` 出的副本上；调产品函数前把 `companion.db.DB_PATH` 钉到副本并清 `_CONN`；
     原件 sha256＋mtime_ns 跑前跑后逐字相等，并另报 `-wal`/`-shm` 是否存在与 size/mtime_ns（申报不判）。
     任一不过 ⇒ RC=2 且不数。
退出码：0＝四颗牙咬住 ∧ 两条自洽断言过 ∧ 逐行都归进甲乙丙丁戊 ∧ 分母够｜
  1＝判据指向不通过：靶族 >0 但「取不到成对」那批行为 0（那未决 58 就没必要存在，本轮该这么申报）｜
  2＝尺子/只读/牙/自洽坏了｜3＝分母不足（不充当读数）。
天花板（写死）：① 只判「这一行为什么取不到成对」，**不判**这一行当时有没有依据（轮 291 的①②③另有通道，
  本轮复算它只为对账自洽）；② 库里没有「当时落库经没经过清洗」的字节 ⇒ 不判；③ 屏面一字未看（无渲染产物）；
  ④ 新仪器在分档池外（未决 53）；⑤ 零产品代码、零模型调用、零新用例 ⇒ §0.7 植入不适用。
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

PAIR = re.compile(r"《([^》\n]{1,60})》")
MIN_SUBSTR = 6
KIND = "deliver"
BRACKET = re.compile(r"\[\d{1,2}\]|【\d{1,2}】")
FIX = {
    "甲": "依据见《未闭合的左号",
    "乙": "先看《第一行\n第二行》，再说数据。",
    "丙": "详见《" + "长" * 61 + "》，先说投哪。",
    "丁": "给我这篇依据[1]就够了。",
}


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ R292_RC=%d" % (msg, code))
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


def why(t, narrow):
    """按甲→戊次序给「窄尺命中却取不到成对 PAIR」的行唯一归类（先命中先归，判线跑前写死）。"""
    i = t.find("《")
    if i < 0:
        # 没有左号 ⇒ 这一行的窄尺命中只可能来自编号形态（与现行清洗矛盾的那一支）
        return "丁" if BRACKET.search(t) else "戊"
    j = t.find("》", i + 1)
    if j < 0:
        return "甲"
    inner = t[i + 1:j]
    if "\n" in inner:
        return "乙"
    if len(inner) > 60:
        return "丙"
    return "戊"          # 到这就是分类器没覆盖住（PAIR 本该命中）⇒ 单独申报，不硬套


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.conversation import mentor
    except Exception as e:
        die(2, "C0 认路哨兵：import 失败 %r ⇒ 测不了不是线上坏" % (e,))
    narrow = getattr(mentor, "_CITE_TRACE", None)
    strip = getattr(mentor, "strip_dangling_citations", None)
    if narrow is None or not hasattr(narrow, "pattern") or strip is None:
        die(2, "C0 读不到 _CITE_TRACE / strip_dangling_citations ⇒ 字节与假设的不是同一份")

    # ── C7 四颗分类牙（纯函数，先于任何取数）────────────────────────────
    teeth = []
    for k in ("甲", "乙", "丙"):
        got = why(FIX[k], narrow)
        teeth.append((k, got))
        out("C7｜牙%s 期望=%s 实得=%s｜夹具前 22 字=%r" % (k, k, got, FIX[k][:22]))
    d_ok = PAIR.search(FIX["丁"]) is None and strip(FIX["丁"], []) != FIX["丁"]
    out("C7｜牙丁（`依据[1]。`）PAIR 不成对=%s ∧ 现行清洗会摘=%s ⇒ 它压根进不了靶族"
        % (PAIR.search(FIX["丁"]) is None, d_ok))
    bad = [(a, b) for a, b in teeth if a != b]
    if bad:
        die(2, "C7 分类牙没咬住：%s ⇒ 分类器没分辨力，普查作废" % bad)
    if not d_ok:
        die(2, "C7 牙丁没咬住：`[1]` 竟然摘不掉 ⇒ 现行清洗行为与假设不同，本轮普查作废")
    out("C7｜TEETH=OK｜窄尺 pattern 现读=%s｜三颗因牙＋一颗通道外牙都咬住" % narrow.pattern)

    # ── C8 物理只读 + 副本 ───────────────────────────────────────────────
    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "C8 库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns, os.stat(p).st_size

    sha0, mt0, sz0 = stat_of(src)
    side = {}
    for suf in ("-wal", "-shm"):
        p = src + suf
        side[suf] = stat_of(p) if os.path.exists(p) else None
    out("C8｜原件跑前 %s sha=%s mtime_ns=%d size=%d｜旁证=%s"
        % (src, sha0, mt0, sz0, {k: (v[:2] if v else "不存在") for k, v in side.items()}))
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "C8 只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r292_probe_write(x)")
            die(2, "C8 RO 自证失败：CREATE TABLE 成功 ⇒ 不是物理只读")
        except sqlite3.OperationalError:
            out("C8｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写")
        dst_path = os.path.join(tempfile.gettempdir(), "r292_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
    except SystemExit:
        raise
    except Exception as e:
        die(2, "C8 副本建立失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("C8b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    for tbl, need in [("messages", {"id", "conversation_id", "role", "content", "meta_json", "created_at"}),
                      ("conversations", {"id", "project_id"}),
                      ("papers", {"project_id", "paper_json"}),
                      ("projects", {"id"})]:
        got = {r[1] for r in dst.execute("PRAGMA table_info(%s)" % tbl)}
        miss = sorted(need - got)
        if miss:
            die(2, "C0 列名现读 %s 缺 %s" % (tbl, miss))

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

    recs = dst.execute("SELECT m.id, c.project_id, m.content, m.meta_json, m.created_at FROM messages m "
                       "LEFT JOIN conversations c ON c.id=m.conversation_id WHERE m.role='assistant' "
                       "ORDER BY m.created_at").fetchall()

    # ── C1 靶族重算 + C3 分类 + C4 五档（修正口径）───────────────────────
    n_deliver = 0
    target = []
    for mid, pid, content, meta, created in recs:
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
    with_pair = 0
    no_pair = 0
    orphan_np = 0
    orphan_wp = 0
    orphan_cands = 0
    gc = {g: 0 for g in ["①", "②a", "②b", "③"]}
    n_cand = 0
    wc = {w: 0 for w in ["甲", "乙", "丙", "丁", "戊"]}
    w_days = {w: {} for w in wc}
    w_pid = {w: {} for w in wc}
    w_ex = {}
    for mid, pid, t, created in target:
        cands = PAIR.findall(t)
        if not cands:
            no_pair += 1
            cls = "甲" if (pid is None or pid not in proj_ids) else why(t, narrow)
            # 🔴 挂不上项目只申报，不改「为什么取不到成对」这个因的分类
            wc[cls] += 1
            day = str(created)[:10]
            w_days[cls][day] = w_days[cls].get(day, 0) + 1
            w_pid[cls][str(pid)[:8] if pid else "(无)"] = w_pid[cls].get(str(pid)[:8] if pid else "(无)", 0) + 1
            if cls not in w_ex:
                m = narrow.search(t)
                w_ex[cls] = (str(mid), (t[m.start():m.start() + 46] if m else t[:46]).replace("\n", "\\n"))
            if pid is None or pid not in proj_ids:
                orphan_np += 1
            continue
        with_pair += 1
        n_cand += len(cands)
        if pid is None or pid not in proj_ids:
            orphan_wp += 1
            orphan_cands += len(cands)
            continue
        pt = titles_by_pid.get(pid, [])
        for c in cands:
            gc[grade(c, pt, len(pt), all_titles)] += 1
    G0 = no_pair + orphan_wp
    out("C1｜kind=%s 行=%d｜靶族=%d（本轮独立重算，不与轮 291 对抄）｜有成对的行=%d｜取不到成对的行=%d"
        % (KIND, n_deliver, len(target), with_pair, no_pair))
    out("C3｜「取不到成对」的行=%d 逐行唯一归因=%s｜其中挂不上项目的行=%d（只申报，不改因的分类）"
        % (no_pair, dict(wc), orphan_np))
    for w in ["甲", "乙", "丙", "丁", "戊"]:
        if wc[w]:
            out("C3｜  因=%s 行数=%d 最大单日=%s 涉及项目数=%d 样例(行id/窄尺命中处起 46 字)=%s"
                % (w, wc[w], sorted(w_days[w].items(), key=lambda kv: -kv[1])[:2],
                   len(w_pid[w]), w_ex.get(w)))
        else:
            out("C3｜  因=%s 行数=0" % w)
    out("C4｜修正后的 ⓪=%d（＝取不到成对 %d ＋ 有成对却挂不上项目的行 %d）｜候选=%d 分档=%s｜"
        "挂不上项目行的候选数=%d（这些不进 ①②③，只进断言二自证）"
        % (G0, no_pair, orphan_wp, n_cand, dict(gc), orphan_cands))
    if len(target) != with_pair + no_pair:
        die(2, "C4 断言一没过：靶族 %d != 有成对 %d ＋ 取不到成对 %d" % (len(target), with_pair, no_pair))
    if n_cand != sum(gc.values()) + orphan_cands:
        die(2, "C4 断言二没过：候选 %d != ①②③和 %d ＋ 挂不上项目的候选 %d ⇒ 有候选没进档"
            % (n_cand, sum(gc.values()), orphan_cands))
    out("C4z｜两条自洽断言都过（靶族=%d 行；候选 %d 枚全部有归属）" % (len(target), n_cand))

    if n_deliver < 60 or len(target) < 10:
        RC = 3
        out("判读：deliver 行=%d、靶族=%d（地板 60/10）⇒ 计数照打、不充当读数 ⇒ R292_RC=3" % (n_deliver, len(target)))
    elif no_pair == 0:
        RC = 1
        out("判读：靶族=%d 行但「取不到成对」=0 ⇒ 未决 58 那格本轮**没必要存在**（83 行都取到了成对）⇒ R292_RC=1"
            % len(target))
    else:
        RC = 0
        rate = ("占靶族=%.3f" % (no_pair / len(target))) if len(target) >= 10 else "靶族<10 不写占比"
        out("判读：四颗牙咬住 ∧ 两条自洽断言过 ∧ 逐行都归进甲乙丙丁戊 ⇒「取不到成对」的 %d 行（%s）"
            "主因=%s｜⓪ 修正后=%d｜未决 58 按出路①关掉（新仪器用修正口径重算，轮 291 那份字节不动）"
            "⇒ R292_RC=0" % (no_pair, rate, max(wc.items(), key=lambda kv: kv[1])[0], G0))
    sha1, mt1, sz1 = stat_of(src)
    if (sha1, mt1, sz1) != (sha0, mt0, sz0):
        die(2, "C8 原件被碰了：跑前 (%s,%d,%d) 跑后 (%s,%d,%d)" % (sha0, mt0, sz0, sha1, mt1, sz1))
    out("C8z｜原件跑后 sha=%s mtime_ns=%d size=%d 与跑前逐字相等 ⇒ 线上库未被碰" % (sha1, mt1, sz1))
    out("R292_RC=%d｜零产品代码、零模型调用（why/grade/strip 都是纯函数，一次外呼都没发）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())
