r"""轮 291 诊断台（B 档）：主仪器 R291_RC=2 停在与产品 list_papers 的标题多重集对账上——
这一台不重算普查，只做两件事：①证明线上原件有没有被 `list_papers` 这条路碰过；
②把「我复刻的那条 SQL」与「产品那条查询」在两（多）侧的差**逐枚打到能看见的形状**，再决定改哪一侧。

起跑：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py E:/AIC智能体迁移包/输出/scripts/probe_r291b_reconcile_diff.py

跑前写死的判据（判读只到"诊断读数是否拿到"，不替普查下结论）：
  B0 安全线：`/app/data/yanban.db`（现读 cdb.DB_PATH）的 sha256 前 12 位＋mtime_ns，
     在**调用产品函数之前**取一次、**之后**再取一次，两次数值必须逐字相等 ⇒ 才允许写「原件未被碰」。
     不等 ⇒ B_RC=2 并把两个数都打出来（这是事故，不是读数）。
     同时打印 yanban.db-wal / -shm 的 size+mtime_ns（产品连接一开就会建 WAL，这是最直接的旁证）。
  B1 产品那条查询连的是哪个文件：调用 `db.get_conn()` 后执行 `PRAGMA database_list`，
     把第三列（file）打出来，与副本路径逐字比；不相等 ⇒ B_RC=2（说明"钉到副本"没生效，普查作废）。
  B2 逐 pid 对账明细：按主仪器同样的抽样规则取最多 5 个靶族项目，每个项目打四格
     papers 行数｜我复刻的有标题条数｜产品 list_papers 条数｜产品结果里有标题的条数，
     再用 Counter 差集打「只在我这侧」与「只在产品那侧」的归一化标题（各前 3 枚，每枚截 48 字符）。
     🔴 两侧都必须**用同一个"是否算有标题"的判据**（bool(value)），否则比的是两把不同的尺。
  B3 判线（跑前写死）：
     产品条数 == 我的条数 ∧ 差集两侧都为空 ⇒ 主仪器那条对账是**被别的东西咬住的**（例如抽样 pid 与
       papers.project_id 的键形不同）⇒ 打 RECON=OK_DIFF_EMPTY，B_RC=0，改进方向＝把键形打出来；
     差集非空 ⇒ 打 RECON=DIFF_NONEMPTY ∧ 差在哪几枚，B_RC=0（诊断目的达成）；
     条数不等 ⇒ 打 RECON=COUNT_DIFF，B_RC=0（这就是主仪器该改的那一格）；
     任何"连不上/import 失败/原件被碰/连的不是副本" ⇒ B_RC=2。
退出码：0＝诊断读数拿到（差什么一目了然，普查仍欠一次复跑）｜2＝够不着或原件被碰。
天花板（写死）：本台**不产出**未决 57 的任何分档读数；它只回答"主仪器为什么红"。
  标题是公开论文名，只截断打印，不涉及凭据。
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sqlite3
import sys
import tempfile
from collections import Counter


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ R291B_RC=%d" % (msg, code))
    sys.exit(code)


def stat_of(p):
    b = pathlib.Path(p).read_bytes()
    return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns, os.stat(p).st_size


def norm(s):
    return "".join(ch for ch in (s or "") if ch.isalnum()).casefold()


def main() -> int:
    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.memory import paper_memory
    except Exception as e:
        die(2, "B0 认路哨兵：import 失败 %r" % (e,))
    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "B0 库路径不存在：%s" % src)
    sha0, mt0, sz0 = stat_of(src)
    out("B0｜原件跑前（调用任何产品函数之前）%s sha=%s mtime_ns=%d size=%d" % (src, sha0, mt0, sz0))
    for suf in ("-wal", "-shm"):
        p = src + suf
        if os.path.exists(p):
            _, m, s = stat_of(p)
            out("B0｜旁证 %s mtime_ns=%d size=%d" % (p, m, s))
        else:
            out("B0｜旁证 %s 不存在（本轮没量过就不声称它相等）" % p)

    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "B0 只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r291b_probe_write(x)")
            die(2, "B0 RO 自证失败：CREATE TABLE 成功 ⇒ 不是物理只读")
        except sqlite3.OperationalError:
            out("B0｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写")
        dst_path = os.path.join(tempfile.gettempdir(), "r291b_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
    except SystemExit:
        raise
    except Exception as e:
        die(2, "B0 副本建立失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("B0｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    # 靶族 pid 的抽样规则与主仪器一致（窄尺认 ∧ 清洗摘不掉 ∧ kind=deliver）
    from companion.conversation import mentor
    narrow = mentor._CITE_TRACE
    strip = mentor.strip_dangling_citations
    recs = dst.execute("SELECT c.project_id, m.content, m.meta_json FROM messages m "
                       "LEFT JOIN conversations c ON c.id=m.conversation_id "
                       "WHERE m.role='assistant'").fetchall()
    pids = []
    n_target = 0
    for pid, content, meta in recs:
        try:
            k = (json.loads(meta) if meta else {}).get("kind")
        except Exception:
            k = None
        if k != "deliver":
            continue
        t = content or ""
        if narrow.search(t) and strip(t, []) == t:
            n_target += 1
            if pid:
                pids.append(pid)
    out("B1｜靶族行数（主仪器同名口径复算）=%d｜其中挂得上 pid 的行=%d" % (n_target, len(pids)))

    uniq = sorted(set(pids))
    samp = uniq[:: max(1, len(uniq) // 5)][:5]
    conn = cdb.get_conn()
    got = conn.execute("PRAGMA database_list").fetchone()
    live_file = str(got[2]) if got and len(got) > 2 else ""
    same = os.path.abspath(live_file) == os.path.abspath(dst_path)
    out("B1｜产品 get_conn() 连的文件=%s｜副本=%s｜同一份=%s" % (live_file, dst_path, same))
    if not same:
        die(2, "B1 产品连接连的不是副本 ⇒ 后面所有读数都可能是线上原件的，普查作废")

    for pid in samp:
        rows_all = dst.execute("SELECT COUNT(*) FROM papers WHERE project_id=?", (pid,)).fetchone()[0]
        mine = []
        for (pj,) in dst.execute("SELECT paper_json FROM papers WHERE project_id=?", (pid,)):
            try:
                v = json.loads(pj or "{}").get("title")
            except Exception:
                v = None
            if v:
                mine.append(str(v))
        mem = paper_memory.list_papers(pid)
        theirs = [str(p.get("title")) for p in mem if p.get("title")]
        ca, cb = Counter(norm(x) for x in mine), Counter(norm(x) for x in theirs)
        only_mine = list((ca - cb).elements())
        only_theirs = list((cb - ca).elements())
        out("B2｜pid=%s｜papers 行=%d｜我有标题=%d｜产品条数=%d｜产品有标题=%d｜"
            "差集：只在我=%d 只在产品=%d"
            % (str(pid)[:8], rows_all, len(mine), len(mem), len(theirs), len(only_mine), len(only_theirs)))
        for x in only_mine[:3]:
            out("B2｜  只在我这侧=%s" % x[:48])
        for x in only_theirs[:3]:
            out("B2｜  只在产品那侧=%s" % x[:48])
        if rows_all != len(mem):
            out("B2｜  RECON=COUNT_DIFF（行数与产品条数不等）")
        elif not only_mine and not only_theirs:
            out("B2｜  RECON=OK_DIFF_EMPTY")
        else:
            raw_mine = [x for x in mine if norm(x) in set(only_mine)][:1]
            raw_theirs = [x for x in theirs if norm(x) in set(only_theirs)][:1]
            out("B2｜  RECON=DIFF_NONEMPTY｜原始串样例 我=%s 产品=%s｜len 我=%s 产品=%s"
                % ([v[:60] for v in raw_mine], [v[:60] for v in raw_theirs],
                   [len(v) for v in raw_mine], [len(v) for v in raw_theirs]))

    sha1, mt1, sz1 = stat_of(src)
    out("B0z｜原件跑后 sha=%s mtime_ns=%d size=%d（跑前 sha=%s mtime_ns=%d size=%d）"
        % (sha1, mt1, sz1, sha0, mt0, sz0))
    if (sha1, mt1, sz1) != (sha0, mt0, sz0):
        die(2, "B0 原件被碰了 ⇒ 这是事故不是读数")
    for suf in ("-wal", "-shm"):
        p = src + suf
        if os.path.exists(p):
            _, m, s = stat_of(p)
            out("B0z｜旁证（跑后）%s mtime_ns=%d size=%d" % (p, m, s))
        else:
            out("B0z｜旁证（跑后）%s 仍不存在" % p)
    out("R291B_RC=0｜原件未被碰 ∧ 产品连的是副本 ∧ 逐 pid 差集已打到能看见的形状（普查仍欠一次复跑）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
