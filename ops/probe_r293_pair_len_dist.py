r"""轮 293 S1：全库 `《…》` 号内长度的分布——给未决 59 的「上限该定多少」一个可出示的数（零模型、物理只读）。

起跑：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py E:/AIC智能体迁移包/输出/scripts/probe_r293_pair_len_dist.py
  本机干跑：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u \
    ../../输出/scripts/probe_r293_pair_len_dist.py     （分母预期不足 ⇒ 期望 E293_RC=3）

为什么要这一台（现读，不是回忆）：轮 292 的 `输出/_logs/r292_s3_live.log` 量到 deliver 靶族 83 行里有 36 行
「窄尺命中却取不到成对《…》」，且 36/36 全落在**丙档＝成对但号内超仪器上限 60 字** ⇒ 已登记未决 59：
「上限是仪器自设的，两条出路①改成派生自分布的数／②只作敏感性一行」。选哪条都要先有分布，
本轮就只量分布，🔴 不动任何判据（改判据等拍板）。

跑前写死的判据（跑完不许改口径）：
  E0 认路哨兵：`mentor._CITE_TRACE`/`strip_dangling_citations` 取不到、messages/conversations/papers/projects
     现读列名缺一个 ⇒ RC=2 且不出数。
  E1 「成对篇名」的**量法**（与轮 291/292 的 PAIR 明确不同，且先申报差异）：
     `《((?:(?!》)[\s\S]){1,300})》`＝从左到右**遇到第一个 `》` 就闭合**（嵌套串会拆成多枚），上限 300 只是
     防失控，真正要比的是各候选档（60/100/150/200/300）。🔴 申报：轮 291 的 PAIR 是 `[^》\n]{1,60}`
     （不许含换行），所以本轮的枚数**会大于**轮 291 的候选数——这不是矛盾，是两把尺的口径差，两侧都打出来。
  E2 每枚报两个长度：原始字符数 `len(inner)`；归一化字符数 `len(norm(inner))`（norm＝只留 `str.isalnum()` 再
     casefold，与轮 291 命中判定同尺）。分位数按**原始长度**算（要定的是正则上限）。
  E3 按 kind 分档（kind 现读，全集打印，不预设名字）：每档报 行数｜成对枚数｜原始长度 p50/p90/p95/max｜
     被各候选档挡掉的枚数。🔴 地板：该档成对枚数 ≥20 才写 p90/p95，≥50 才写 p99，否则只报计数与 max。
  E4 上限敏感性表（写死五档 60/100/150/200/300）：每档报「挡掉多少枚、涉及多少行」——
     🔴 只报数，不下「所以该用哪档」的产品结论；建议值＝按全库 p99 向上取整到 10 的倍数，
     并在判读行显式写「这是给拍板用的数，不是本轮改的判据」。
  E5 四颗解析牙（合成夹具，先于任何取数；任一不合预期 ⇒ RC=2，分布作废）：
     牙一 45 字段名在 60/100 两档都必须计入（不挡）；
     牙二 120 字段名在 60 档必须被挡、在 200 档必须不挡；
     牙三 `《A》中间《B》` 必须拆成两枚（各 1 字）——闭合优先；
     牙四 `《未闭合` 必须 0 枚。
  E6 最长样例（只截断打印，§0.13 之外另加一条可读性）：全库原始长度最长 5 枚，各打「长度＋前 24 字」，
     让人能判断这些是不是真篇名（而不是《本轮检索统计》这类标签）；🔴 不据此改分档规则。
  E7 只读与原件：`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 必被拒；查询全打在 `Connection.backup`
     出的副本上；调产品函数前把 `companion.db.DB_PATH` 钉到副本并清 `_CONN`；原件 sha256＋mtime_ns＋size
     跑前跑后逐字相等，并申报 `-wal`/`-shm` 的 size/mtime_ns。任一不过 ⇒ RC=2 且不数。
退出码：0＝四牙咬住 ∧ 全库成对枚数 ≥30 ∧ 敏感性表打全｜
  1＝判据指向不通过：全库 p99 ≤ 60（⇒ 未决 59 的出路①「上限不够用」不成立，本轮该这么申报，
     且轮 292 那 36 行的丙档必须是「长尾但极短」以外的东西 ⇒ 需要复核轮 292 的分类器）｜
  2＝尺子/只读/牙坏了｜3＝分母不足（不充当读数）。
天花板（写死）：① 只量长度分布，**不判**这些篇名有没有依据（轮 291 的①②③另有通道）；
  ② 建议上限只是给拍板的数，本轮**没改**任何判据、任何仪器；③ 屏面一字未看（无渲染产物）；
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

CAP = 300
PAIR_ANY = re.compile(r"《((?:(?!》)[\s\S]){1,%d})》" % CAP)
LOOSE = [60, 100, 150, 200, 300]


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ E293_RC=%d" % (msg, code))
    sys.exit(code)


def norm(s):
    return "".join(ch for ch in (s or "") if ch.isalnum()).casefold()


def pct(sorted_vals, q):
    if not sorted_vals:
        return None
    k = int(round((len(sorted_vals) - 1) * q))
    return sorted_vals[k]


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.conversation import mentor
    except Exception as e:
        die(2, "E0 认路哨兵：import 失败 %r" % (e,))
    narrow = getattr(mentor, "_CITE_TRACE", None)
    if narrow is None or not hasattr(narrow, "pattern"):
        die(2, "E0 读不到 _CITE_TRACE ⇒ 线上那份字节与假设的不是同一份")

    # ── E5 四颗解析牙 ────────────────────────────────────────────────────
    def cands(t):
        return [m.group(1) for m in PAIR_ANY.finditer(t)]
    t45 = "详见《" + "名" * 45 + "》。"
    t120 = "详见《" + "名" * 120 + "》。"
    c1, c2 = cands(t45), cands(t120)
    c3 = cands("《A》中间《B》")
    c4 = cands("《未闭合")
    out("E5｜牙一 45 字：枚数=%d 原始长度=%s｜牙二 120 字：枚数=%d 原始长度=%s"
        % (len(c1), [len(x) for x in c1], len(c2), [len(x) for x in c2]))
    out("E5｜牙三 嵌套：枚数=%d 各枚长度=%s｜牙四 未闭合：枚数=%d" % (len(c3), [len(x) for x in c3], len(c4)))
    if not (len(c1) == 1 and len(c1[0]) == 45):
        die(2, "E5 牙一坏：45 字段名应解析成 1 枚 45 字符")
    if not (len(c2) == 1 and len(c2[0]) == 120 and 60 < len(c2[0]) <= 200):
        die(2, "E5 牙二坏：120 字段名必须「被 60 挡住、被 200 放住」")
    if not (len(c3) == 2 and [len(x) for x in c3] == [1, 1]):
        die(2, "E5 牙三坏：嵌套必须拆成两枚（闭合优先），实得 %s" % [len(x) for x in c3])
    if c4:
        die(2, "E5 牙四坏：未闭合不该计枚，实得 %d 枚" % len(c4))
    out("E5｜TEETH=OK｜四颗牙都咬住｜窄尺 pattern 现读=%s" % narrow.pattern)

    # ── E7 物理只读 + 副本 ───────────────────────────────────────────────
    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "E7 库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns, os.stat(p).st_size

    sha0, mt0, sz0 = stat_of(src)
    side0 = {}
    for suf in ("-wal", "-shm"):
        p = src + suf
        side0[suf] = stat_of(p) if os.path.exists(p) else None
    out("E7｜原件跑前 %s sha=%s mtime_ns=%d size=%d｜旁证=%s"
        % (src, sha0, mt0, sz0, {k: (v[:2] if v else "不存在") for k, v in side0.items()}))
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "E7 只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r293_probe_write(x)")
            die(2, "E7 RO 自证失败：CREATE TABLE 成功 ⇒ 不是物理只读")
        except sqlite3.OperationalError:
            out("E7｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写")
        dst_path = os.path.join(tempfile.gettempdir(), "r293_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
    except SystemExit:
        raise
    except Exception as e:
        die(2, "E7 副本建立失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("E7b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    for tbl, need in [("messages", {"id", "conversation_id", "role", "content", "meta_json", "created_at"}),
                      ("conversations", {"id", "project_id"}),
                      ("papers", {"project_id", "paper_json"}),
                      ("projects", {"id"})]:
        got = {r[1] for r in dst.execute("PRAGMA table_info(%s)" % tbl)}
        miss = sorted(need - got)
        if miss:
            die(2, "E0 列名现读 %s 缺 %s" % (tbl, miss))

    recs = dst.execute("SELECT m.content, m.meta_json, m.role FROM messages m "
                       "WHERE m.role='assistant'").fetchall()
    lens = []
    rows_with = 0
    per = {}
    n_pair291 = 0
    for content, meta, role in recs:
        try:
            k = (json.loads(meta) if meta else {}).get("kind")
        except Exception:
            k = None
        t = content or ""
        cs = cands(t)
        inner291 = [x for x in cs if "\n" not in x and len(x) <= 60]
        n_pair291 += len(inner291)
        d = per.setdefault(k, dict(rows=0, rows_with=0, n=0, L=[]))
        if cs:
            d["rows"] += 1
            rows_with += 1
        for x in cs:
            d["n"] += 1
            d["L"].append(len(x))
            lens.append(len(x))
    lens.sort()
    N = len(lens)
    out("E1｜全库 assistant 行=%d｜有成对的行=%d｜成对枚数（到第一个》闭合）=%d｜🔴 同库按轮 291 的 PAIR 口径只=%d 枚"
        "（差 %d 枚＝含换行或超 60 字的，这就是被旧上限挡掉的那批）"
        % (len(recs), rows_with, N, n_pair291, N - n_pair291))

    # ── E3 按 kind 分档 ──────────────────────────────────────────────────
    out("E3｜kind 现读全集=%s" % sorted(str(k) for k in per))
    for k in sorted(per, key=lambda v: str(v)):
        d = per[k]
        L = sorted(d["L"])
        p50, p90, p95 = pct(L, .5), pct(L, .9), pct(L, .95)
        p99 = pct(L, .99) if len(L) >= 50 else None
        s90 = ("p50=%s p90=%s p95=%s" % (p50, p90, p95)) if len(L) >= 20 else "枚数<20 不写分位"
        out("E3｜kind=%-12s 有成对的行=%d 枚数=%d｜%s｜max=%s｜p99=%s"
            % (str(k), d["rows"], d["n"], s90, (L[-1] if L else None), p99))

    # ── E4 敏感性表 ──────────────────────────────────────────────────────
    for lo in LOOSE:
        blocked = [x for x in lens if x > lo]
        out("E4｜上限=%d：挡掉 %d 枚（占候选 %.3f）涉及行=%s"
            % (lo, len(blocked), (len(blocked) / N) if N else 0.0,
               "只到枚数这一层，行级需重跑（本轮不判）" if blocked else "0"))
    p99 = pct(lens, .99) if N >= 50 else None
    sug = (int((p99 + 9) // 10) * 10) if p99 else None
    out("E4｜全库 p50=%s p90=%s p95=%s p99=%s（p99 需枚数≥50，实得 %d）｜建议档（p99 向上取整到 10）=%s"
        % (pct(lens, .5), pct(lens, .9), pct(lens, .95), p99, N, sug))

    # ── E6 最长样例 ──────────────────────────────────────────────────────
    top = sorted(((len(x), t) for t, _m, _r in recs for x in cands(t)), key=lambda kv: -kv[0])[:5]
    out("E6｜全库最长 5 枚（长度／前 24 字）=%s" % [(n, x[:24]) for n, x in top])

    if N < 30:
        RC = 3
        out("判读：全库成对枚数=%d < 30 ⇒ 分布不充当读数 ⇒ E293_RC=3" % N)
    elif p99 is not None and p99 <= 60:
        RC = 1
        out("判读：全库 p99=%s ≤ 60 ⇒ 未决 59 出路①「上限不够用」在这份分布下**不成立**，"
            "轮 292 那 36 行的丙档要复核分类器 ⇒ E293_RC=1" % p99)
    else:
        RC = 0
        out("判读：四牙咬住 ∧ 枚数=%d ≥30 ∧ 五档敏感性表打全 ⇒ 未决 59 拿到分布依据"
            "（60 挡 %d 枚、100 挡 %d 枚、建议档=%s，🔴 本轮没改任何判据，等拍板）⇒ E293_RC=0"
            % (N, len([x for x in lens if x > 60]), len([x for x in lens if x > 100]), sug))
    sha1, mt1, sz1 = stat_of(src)
    if (sha1, mt1, sz1) != (sha0, mt0, sz0):
        die(2, "E7 原件被碰了：跑前 (%s,%d,%d) 跑后 (%s,%d,%d)" % (sha0, mt0, sz0, sha1, mt1, sz1))
    out("E7z｜原件跑后 sha=%s mtime_ns=%d size=%d 逐字等于跑前 ⇒ 线上库未被碰" % (sha1, mt1, sz1))
    out("E293_RC=%d｜零产品代码、零模型调用（正则与分位都是纯计算）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())
