r"""轮 289 S1：线上那 36 行 clarify 带角标的正文——角标形态 × 产品清洗步逐行回放（未决 56 的分支判别）。

零模型调用、物理只读、只在容器里跑（本机干跑同一份文件，库换成仓内被跟踪那份的**副本**）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py <本文件绝对路径> <清洗步引入时刻 ISO8601>
  本机干跑：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u ../../输出/scripts/probe_r289_clarify_badge_replay.py 2026-09-21T00:51:31+08:00

为什么这一格值得单独量（背景全是现读，不是回忆）：
  · 轮 285 线上读数（输出/_logs/r285_s2_live.log）：分母 clarify=736、分子=36（宽尺=窄尺，差集 0）、
    Q8「clarify 行 paper_count 取值分布={'None':14,'0':722}，非 0 的行=0」⇒ 分支『落库时 papers 其实非空』
    **已被那条读数排除**（库里那 736 行自己记的 paper_count 没有一条 >0）。剩下的候选只剩两支：
    正文里那颗是清洗步**不认的形态**，或者**落库正文不是清洗步的输出**（有一条绕过它的通道）。
  · 轮 287/288 实测机制：`mentor.strip_dangling_citations`（`companion/conversation/mentor.py:974`）在 `papers=[]`
    时会摘掉 `[n]`／`【n】`，`violations` 对带角标原文两形状都失明。
  · 本轮本地零配额新读到的时刻：`git log -S"def strip_dangling_citations" → fc26563 2026-09-21T00:51:31+08:00`，
    而轮 285 的分子行落在 09-20(2)/09-21(6)/09-22(11)/09-23(16)/10-01(1) ⇒ 「历史行」顶多解释 09-20 那 2 行。

跑前写死的判据（跑完不许改口径）：
  P0 物理只读三件齐：`?mode=ro` ＋ `PRAGMA query_only=ON` ＋ 当场 `CREATE TABLE` 必须被拒 ⇒ `RO_SELFTEST=OK`；
     任一不过 ⇒ **RC=2，一条数都不出**。
  P1 原件未被碰：所有查询打在 `Connection.backup` 出来的临时副本上；对**原件**跑前跑后各算一次 sha256 与
     `st_mtime_ns` 并断言逐字相等。不等 ⇒ RC=2。调任何产品函数前把 `companion.db.DB_PATH` 钉到副本并清空 `_CONN`，
     钉完打印一次证明（`db.get_conn()` 会开写连接并 `executescript(SCHEMA)`）。
  P2 行集＝`role='assistant'` ∧ meta 的 `kind=='clarify'` ∧ 产品窄尺 `mentor._CITE_TRACE.search(正文)` 命中。
     kind 与窄尺 pattern 都从**部署的那份源码**现读（不抄正则、不写死 pattern）；取不到 ⇒ RC=2。
  P3 逐行回放（这一格才是分支判别）：`after = mentor.strip_dangling_citations(正文, [])`。
     S 档＝`after != 正文`（清洗步**会**摘它）；K 档＝一字未动（清洗步**不认**它）。
     🔴 分档只看函数自己的行为，不用我写的正则判 ⇒ 判据与仪器不共尺（§0.10）。
     形态明细用**仪器独立宽尺** WIDE（`[...]`／`【...】`／`《...》` 三类串）报每行标记的多重集，
     并算「before 有而 after 没了的串」＝被摘掉的到底是哪几个字面。
     🔴 自相矛盾检测：K 档行的 after 里若仍留着**精确的** `[数字1~2位]` 或 `【数字】` 形态 ⇒ 说明我对线上那份
     字节里这个函数的假设错了（它本该摘）⇒ **RC=2**（尺子/版本对不上，不读成分布）。
  P4 meta 痕迹（§0.9：要证它开过火，先看被测那侧从哪个字节读得到）：报「meta_json 里有 `clean_deletions` 键的行数」
     「其中含 `strip_dangling_citations` 条目且值 >0 的行数」，并把这类行的「正文里标记仍在/已无」各计一次。
     🔴 该键是轮 216 才引入的机制 ⇒ 历史行没有它**不读成**「清洗没开火」，只报覆盖数。
  P5 时刻对照（argv 传入引入时刻，判据是**单向**的）：S 档行里有多少条的 `created_at` 晚于引入时刻。
     created_at 的时区口径库里没有字节 ⇒ 按 naive-UTC 与 naive+08:00 **两种解释各算一次**：
     两种解释都早于引入时刻 ⇒ 与「历史行」一致（不证明）；两种都晚于 ⇒ 计入「真矛盾行」；
     两种解释落在两侧 ⇒ 那一行记「时刻口径不清」，不猜。
  牙（本机 dry 也必须跑，三句预登记期望）：
     T1 含 `[1]` 的 clarify 形状句 ⇒ 期望 S 档（会摘）；
     T2 只含 `《某标题》` 的句 ⇒ 期望 K 档（不认）；
     T3 含合并形态 `[1, 2]` 的句 ⇒ 期望 K 档**且** residual 里留着 `[1, 2]`（证明 K 档不只由书名号构成）。
     任一不符或三句读成同一个数 ⇒ RC=2（分档没分辨力，P3 作废）。
  地板与退出码：分子 <10 ⇒ **RC=3**（计数照打、**率不写**）；import/签名/窄尺/pattern 取不到 ⇒ RC=2；
     出现「真矛盾行」（S 档且两种解释都晚于引入时刻）⇒ **RC=1**（判据指向不通过＝有一条绕过清洗的落库通道，
     本轮不定位它，只把数摆出来）。0＝每行都进了档 ∧ 三颗牙都咬住 ∧ P0/P1 过。
天花板（写死）：只读副本，不碰线上库；不调任何检索/模型；「现读篇数」这类历史值库里没有字节，本轮不判当时项目里有几篇；
meta 里没有 `clean_deletions` 的行不读成「清洗没跑」；本文不抄现场数字，用例数/HEAD/线上 build 一律仓内现读。
退出码：0 可下结论／1 判据不通过／2 仪器或尺子坏了／3 分母不足（不充当读数）。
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
from datetime import datetime, timedelta, timezone

RC = 3
WIDE = re.compile(r"\[[^\[\]\n]{1,12}\]|【[^】\n]{1,12}】|《[^》\n]{1,40}》")
EXACT = re.compile(r"^\[(\d{1,2})\]$|^【(\d{1,2})】$")


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ R289_RC=%d" % (msg, code))
    sys.exit(code)


def main() -> int:
    global RC
    if len(sys.argv) < 2:
        die(2, "缺一个参数＝清洗步引入时刻（ISO8601 带偏移）⇒ 不猜时刻")
    intro_raw = sys.argv[1]
    try:
        intro = datetime.fromisoformat(intro_raw)
    except Exception as e:
        die(2, "引入时刻解析失败：%r（%s）" % (e, intro_raw))
    if intro.tzinfo is None:
        die(2, "引入时刻必须带偏移，否则 P5 两种解释没法算")

    sys.path.insert(0, str(pathlib.Path("/app") if os.path.isdir("/app")
                           else pathlib.Path(os.getcwd())))
    try:
        from companion import db as cdb
        from companion.conversation import mentor
    except Exception as e:
        die(2, "认路哨兵：import 失败 %r ⇒ 测不了不是线上坏，不读任何结论" % (e,))
    strip = getattr(mentor, "strip_dangling_citations", None)
    narrow = getattr(mentor, "_CITE_TRACE", None)
    if strip is None or narrow is None or not hasattr(narrow, "pattern"):
        die(2, "读不到 strip_dangling_citations 或 _CITE_TRACE（少键＝线上那份和假设的不是同一份）")
    out("P2｜窄尺 _CITE_TRACE.pattern=%s（出处 %s）｜strip=%s" % (narrow.pattern, mentor.__file__, strip.__name__))

    # ── 牙：三句合成 fixture，先证明这把分档尺有分辨力 ──────────────────
    T = [("T1 方括号", "先别急着查文献——这个题目太大了[1]。你先说投哪个会议。", "S"),
         ("T2 书名号", "我看了《图异常检测综述》这一篇，先问你两个问题。", "K"),
         ("T3 合并形态", "给你三篇[1, 2]，你先说手上有没有标注数据。", "K")]
    grades = []
    for name, text, want in T:
        after = strip(text, [])
        got = "S" if after != text else "K"
        resid = WIDE.findall(after)
        grades.append((name, got, want, resid))
        out("牙｜%s 期望 %s 实得 %s｜after 残留标记=%s" % (name, want, got, resid))
    if any(g != w for _, g, w, _ in grades):
        die(2, "三颗牙有没咬住的：%s ⇒ 分档尺不可信" % [(n, g, w) for n, g, w, _ in grades])
    if not any(g == "S" for _, g, _, _ in grades) or not any(g == "K" for _, g, _, _ in grades):
        die(2, "三句读成同一个档 ⇒ 分档尺没分辨力")
    if not any("[1, 2]" in r for _, g, w, r in grades if g == "K"):
        die(2, "合并形态那句没在 K 档残留出 [1, 2] ⇒ P3 的形态明细不可信")
    out("牙｜TEETH=OK｜S/K 两档都有，合并形态在 K 档留住了字面")

    # ── P0/P1 只读三件齐 ＋ 副本 ────────────────────────────────────────
    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "库路径不存在：%s" % src)
    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        st = os.stat(p)
        return hashlib.sha256(b).hexdigest()[:12], st.st_mtime_ns
    sha0, mt0 = stat_of(src)
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r289_probe_write(x)")
            refused = False
        except sqlite3.OperationalError:
            refused = True
        finally:
            pass
        if not refused:
            die(2, "RO 自证失败：CREATE TABLE 居然成功了 ⇒ 这不是物理只读")
        dst_path = os.path.join(tempfile.gettempdir(), "r289_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
        n = dst.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        out("P0｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写｜DB=%s" % src)
        out("P1｜副本已建 %s（原件 %d 字节，messages=%d 行可数）｜原件跑前 sha=%s mtime_ns=%d"
            % (dst_path, os.path.getsize(src), n, sha0, mt0))
    except Exception as e:
        die(2, "只读取数失败：%r" % (e,))
    finally:
        try:
            ro.close()
        except Exception:
            pass
    cdb.DB_PATH = pathlib.Path(dst_path)
    if hasattr(cdb, "_CONN"):
        cdb._CONN = None
    out("P1b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空（此后任何产品函数都碰不到原件）" % cdb.DB_PATH)

    cols = [r[1] for r in dst.execute("PRAGMA table_info(messages)")]
    need = ["content", "meta_json", "created_at", "role"]
    missing = [c for c in need if c not in cols]
    if missing:
        die(2, "messages 列名现读缺 %s（实得 %s）⇒ 别按记忆猜列名" % (missing, cols))
    conv_col = "conversation_id" if "conversation_id" in cols else None
    if conv_col is None:
        out("申报：messages 里没有 conversation_id ⇒ 挂不上项目的行按「够不着」计，不判")

    # 复刻产品那条查询的 WHERE 形状（role='assistant'），kind 从 meta_json 现读
    rows = dst.execute("SELECT id, content, meta_json, created_at FROM messages "
                       "WHERE role='assistant' ORDER BY created_at").fetchall()
    kinds, bad_meta = {}, 0
    clar = []
    for rid, content, meta, created in rows:
        try:
            m = json.loads(meta) if meta else {}
        except Exception:
            bad_meta += 1
            continue
        k = m.get("kind")
        kinds[k] = kinds.get(k, 0) + 1
        if k == "clarify":
            clar.append((rid, content or "", m, created))
    out("P2｜assistant 行 kind 分布=%s（meta 解析失败=%d）｜分母 clarify 行=%d" % (kinds, bad_meta, len(clar)))
    num = [(rid, t, m, c) for rid, t, m, c in clar if narrow.search(t)]
    out("P3｜分子（clarify ∧ 窄尺命中）=%d｜分母 %d｜率=%.3f"
        % (len(num), len(clar), (len(num) / len(clar)) if clar else 0.0))

    s_rows, k_rows, contradiction, unclear = [], [], [], []
    resid_forms, removed_forms = {}, {}
    cd_cov = cd_strip = cd_pos_still = cd_pos_gone = 0
    for rid, t, m, created in num:
        after = strip(t, [])
        changed = after != t
        b, a = WIDE.findall(t), WIDE.findall(after)
        gone = [x for x in b if b.count(x) > a.count(x)]
        for x in a:
            resid_forms[x] = resid_forms.get(x, 0) + 1
        for x in gone:
            removed_forms[x] = removed_forms.get(x, 0) + 1
        if "clean_deletions" in m:
            cd_cov += 1
            v = (m.get("clean_deletions") or {}).get("strip_dangling_citations")
            if isinstance(v, int) and v > 0:
                cd_strip += 1
                if gone:
                    cd_pos_gone += 1
                else:
                    cd_pos_still += 1
        if changed:
            s_rows.append((rid, created, len(b), len(a)))
        else:
            if any(EXACT.match(x) for x in a):
                contradiction.append((rid, [x for x in a if EXACT.match(x)]))
            k_rows.append((rid, created, a))
    if contradiction:
        die(2, "K 档里仍留着精确的 [数字]／【数字】形态（%d 行，例 %s）⇒ 我对线上那份字节里 strip 的假设错了，"
               "分布作废不读" % (len(contradiction), contradiction[:3]))

    # P5 时刻对照（单向判据，两种时区解释都要算）
    def later(ca):
        try:
            d = datetime.fromisoformat(str(ca))
        except Exception:
            return None
        a = d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        b = d if d.tzinfo else d.replace(tzinfo=timezone(timedelta(hours=8)))
        return (a > intro, b > intro)
    both_late, both_early, split = [], [], []
    for rid, created, _nb, _na in s_rows:
        r = later(created)
        if r is None:
            unclear.append((rid, created))
        elif r[0] and r[1]:
            both_late.append((rid, created))
        elif not r[0] and not r[1]:
            both_early.append((rid, created))
        else:
            split.append((rid, created))
    out("P5｜引入时刻=%s｜S 档 %d 行里：两种解释都晚于=%d｜都早于=%d｜落在两侧=%d｜created_at 解析不了=%d"
        % (intro_raw, len(s_rows), len(both_late), len(both_early), len(split), len(unclear)))
    for tag, lst in (("晚于", both_late), ("早于", both_early), ("两侧", split), ("解析不了", unclear)):
        if lst:
            out("P5｜%s 那组前 6 行 id/created_at=%s" % (tag, lst[:6]))

    out("P3｜分档：S 档（清洗步会摘）=%d 行｜K 档（一字未动）=%d 行｜合计=%d（必须等于分子 %d）"
        % (len(s_rows), len(k_rows), len(s_rows) + len(k_rows), len(num)))
    out("P3｜被摘掉的字面（top）=%s" % sorted(removed_forms.items(), key=lambda kv: -kv[1])[:8])
    out("P3｜K 档残留字面（top）=%s" % sorted(resid_forms.items(), key=lambda kv: -kv[1])[:8])
    out("P3｜K 档前 8 行（id/created_at/残留标记）=%s" % [(i, c, r[:3]) for i, c, r in k_rows[:8]])
    out("P4｜meta 覆盖：有 clean_deletions 键=%d/%d｜其中 strip_dangling_citations>0 =%d｜"
        "这类行里「标记已被摘」=%d、「标记仍在」=%d（键是轮 216 才引入 ⇒ 缺席不读成没开火）"
        % (cd_cov, len(num), cd_strip, cd_pos_gone, cd_pos_still))
    d = {}
    for rid, created, _nb, _na in s_rows:
        d[str(created)[:10]] = d.get(str(created)[:10], 0) + 1
    dk = {}
    for rid, created, a in k_rows:
        dk[str(created)[:10]] = dk.get(str(created)[:10], 0) + 1
    out("P6｜时间集中度（§0.13）：S 档按日=%s｜K 档按日=%s" % (d, dk))

    sha1_, mt1_ = stat_of(src)
    if (sha1_, mt1_) != (sha0, mt0):
        die(2, "原件被碰了：跑前 (%s,%d) 跑后 (%s,%d)" % (sha0, mt0, sha1_, mt1_))
    out("P1z｜原件跑后 sha=%s mtime_ns=%d 与跑前逐字相等 ⇒ 线上库未被碰" % (sha1_, mt1_))

    if len(num) != len(s_rows) + len(k_rows):
        die(2, "分档没覆盖全部分子行（%d vs %d）⇒ 有行没进档，读数作废" % (len(num), len(s_rows) + len(k_rows)))
    if len(num) < 10:
        RC = 3
        out("判读：分子 %d < 10 ⇒ 计数照打、**率不写**，这一格记未测 ⇒ R289_RC=3" % len(num))
    elif both_late:
        RC = 1
        out("判读：S 档里有 %d 行**两种时区解释下都晚于**清洗步引入时刻（%s）⇒ 「历史行」解释不成立，"
            "存在一条不经清洗链的落库通道；本轮只摆数不定位 ⇒ R289_RC=1" % (len(both_late), both_late[:5]))
    else:
        RC = 0
        out("判读：分档齐（S=%d K=%d）∧ 三颗牙咬住 ∧ K 档无精确形态 ∧ 无「晚于引入时刻」的 S 档行"
            "（都早于=%d 落在两侧=%d）⇒ 读数成立 ⇒ R289_RC=0" % (len(s_rows), len(k_rows), len(both_early), len(split)))
    out("R289_RC=%d｜零产品代码、零模型调用（strip_dangling_citations 是纯函数，一次外呼都没发）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())
