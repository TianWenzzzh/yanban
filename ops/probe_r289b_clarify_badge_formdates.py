r"""轮 289 S1-b（**修尺子后复跑**）：clarify 那 36 行的角标形态 × 各形态自己的覆盖时刻。

为什么有这份 v2（v1 的错留档不删：`输出/_logs/r289_s2_live.log`，R289_RC=1）：
  v1 把判线写成「`strip_dangling_citations` 这个函数进产品的时刻」，据此判「34 行晚于清洗步上线 ⇒ 有一条不经
  清洗链的落库通道」。读码后这句**钥匙拿错了**——本地 git 现读两条：
    · `fc26563 2026-09-21T00:51:31+08:00` 引入该函数，**当时 pattern 只认 ASCII `[n]`**；
    · `778803e 2026-10-01T18:38:14+08:00`（轮 203）才把全角 `【n】` 补进 pattern，
      函数文档串自己写着「而这里过去只认 ASCII 那一种：模型把角标写成全角【1】…照样带着三个看起来能点的编号出厂」。
  而 v1 的读数里被摘掉的字面**恰恰以 `【…】` 为主**（【2】×31、【1】×24、【3】×17、【4】×11、【5】×1，`[1]` 只有 2 次）。
  ⇒ 拿函数引入时刻去判全角标记，等于用错了尺：**结论撤回**，改成按形态各自的覆盖时刻逐行判。
  🔴 提交时刻只是「线上可用」的**下界**（写完不等于上线，上线还得部署）⇒ 本轮只声称「与历史形状一致」，
     不声称「当时确实没有这条通道」；反向的那一格（某形态当时已覆盖却仍留在库里）才是硬矛盾。

零模型调用、物理只读、只在容器里跑：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py <本文件绝对路径> <ASCII 覆盖时刻> <全角覆盖时刻>

跑前写死的判据（跑完不许改口径）：
  P0 物理只读三件齐（`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 被拒）⇒ 否则 RC=2 且不数。
  P1 原件 sha256＋`st_mtime_ns` 跑前跑后逐字相等；查询全打在 `Connection.backup` 出的临时副本上；
     调任何产品函数前把 `companion.db.DB_PATH` 钉到副本并清 `_CONN`。
  P2 kind 与窄尺 pattern 从**部署的那份源码**现读；行集＝`role='assistant'` ∧ `kind=='clarify'` ∧ 窄尺命中。
  P3 逐行回放 `mentor.strip_dangling_citations(正文, [])`（反问轮形状），把「清洗前存在的标记」按形态分三类：
     A＝ASCII `[数字1~2位]`（覆盖时刻＝argv[1]）；F＝全角 `【数字1~2位】`（覆盖时刻＝argv[2]）；
     O＝其它形状（合并形态 `[1, 2]`/`【1, 2】`、书名号《…}》等，**今天也不被 strip 覆盖** ⇒ 不参与时刻判定）。
     每行取其 A/F 标记里「现在会被摘掉的那些」（即 after 里不再出现的），按**该形态自己的覆盖时刻**比 created_at：
       H 档＝该行所有 A/F 被摘标记的形态覆盖时刻都 **不早于** 该行 created_at ⇒ 与「当时这个形态还不认」一致（不证明）；
       X 档＝存在一个形态，覆盖时刻**早于**该行 created_at 而标记当时留在库里 ⇒ 🔴 硬矛盾：有一条绕过清洗的落库通道；
       行里若还有 O 形状 ⇒ 单独计 O 行（属「今天也不认」那一族，处置等拍板，不混进 H/X）。
     created_at 现读带 `+00:00`（v1 已证）⇒ 直接比较；但**仍报**「提交时刻只是下界」这条天花板。
  牙（本机 dry 也必须跑，四句预登记）：
     T1 ASCII `[1]` ⇒ 期望「现在会被摘」且形态归 A；
     T2 全角 `【1】` ⇒ 期望「现在会被摘」且形态归 F；
     T3 合并 `[1, 2]` ⇒ 期望「现在不摘」且归 O；
     T4 书名号《某标题》⇒ 期望「现在不摘」且归 O。
     任一不符，或 A/F 两档读成同一个数 ⇒ RC=2（形态分类尺没分辨力，P3 作废）。
  地板与退出码：分子 <10 ⇒ RC=3（计数照打、率不写）；import/pattern/签名/列名取不到 ⇒ RC=2；
     X 档 >0 ⇒ **RC=1**（判据指向不通过＝存在绕过通道，本轮摆数不定位）；
     0＝分档覆盖全部分子行 ∧ 四颗牙咬住 ∧ P0/P1 过 ∧ X=0。
判读行必须同时报 H/X/O 三个数与「ASCII 与全角各多少行」，不合成一句「接住率」。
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
from datetime import datetime

RC = 2
WIDE = re.compile(r"\[[^\[\]\n]{1,12}\]|【[^】\n]{1,12}】|《[^》\n]{1,40}》")
ASCII_RE = re.compile(r"^\[\d{1,2}\]$")
FULL_RE = re.compile(r"^【\d{1,2}】$")


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ R289B_RC=%d" % (msg, code))
    sys.exit(code)


def form_of(tok):
    if ASCII_RE.match(tok):
        return "A"
    if FULL_RE.match(tok):
        return "F"
    return "O"


def parse_dt(raw, label):
    try:
        d = datetime.fromisoformat(raw)
    except Exception as e:
        die(2, "%s 解析失败：%r（原串 %r）" % (label, e, raw))
    if d.tzinfo is None:
        die(2, "%s 必须带偏移，否则和带 +00:00 的 created_at 不可比" % label)
    return d


def main() -> int:
    global RC
    if len(sys.argv) < 3:
        die(2, "缺两个时刻（ASCII 覆盖时刻、全角覆盖时刻）⇒ 不猜判线")
    dA = parse_dt(sys.argv[1], "ASCII 覆盖时刻")
    dF = parse_dt(sys.argv[2], "全角覆盖时刻")
    out("P3｜判线现读：A（`[n]`）=%s｜F（`【n】`）=%s" % (sys.argv[1], sys.argv[2]))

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
        die(2, "读不到 strip_dangling_citations 或 _CITE_TRACE ⇒ 线上那份字节和假设的不是同一份")
    out("P2｜窄尺 _CITE_TRACE.pattern=%s（出处 %s）" % (narrow.pattern, mentor.__file__))

    T = [("T1 ASCII", "先别急着查文献——这个题目太大了[1]。你先说投哪个会议。", "摘", "A"),
         ("T2 全角", "先别急着查文献——这个题目太大了【1】。你先说投哪个会议。", "摘", "F"),
         ("T3 合并", "给你三篇[1, 2]，你先说手上有没有标注数据。", "不摘", "O"),
         ("T4 书名号", "我看了《图异常检测综述》这一篇，先问你两个问题。", "不摘", "O")]
    for name, text, want, wform in T:
        after = strip(text, [])
        got = "摘" if after != text else "不摘"
        forms = sorted({form_of(t) for t in WIDE.findall(text)})
        out("牙｜%s 期望 %s/%s 实得 %s｜该行形态=%s" % (name, want, wform, got, forms))
        if got != want:
            die(2, "牙 %s 没咬住（期望 %s 实得 %s）⇒ 分档尺不可信" % (name, want, got))
        if wform not in forms:
            die(2, "牙 %s 的形态分类里不含 %s ⇒ 形态尺坏了" % (name, wform))
    if len({form_of(t) for _, text, _, _ in T for t in WIDE.findall(text)}) < 3:
        die(2, "四句 fixture 的形态没分出 A/F/O 三类 ⇒ 形态尺没分辨力")
    out("牙｜TEETH=OK｜A/F/O 三类都分得开")

    src = str(cdb.DB_PATH)
    if not os.path.exists(src):
        die(2, "库路径不存在：%s" % src)

    def stat_of(p):
        b = pathlib.Path(p).read_bytes()
        return hashlib.sha256(b).hexdigest()[:12], os.stat(p).st_mtime_ns

    sha0, mt0 = stat_of(src)
    try:
        ro = sqlite3.connect("file:%s?mode=ro" % src, uri=True)
    except Exception as e:
        die(2, "只读连接开不起来：%r（不许退回写连接）" % (e,))
    try:
        ro.execute("PRAGMA query_only=ON")
        try:
            ro.execute("CREATE TABLE r289b_probe_write(x)")
            die(2, "RO 自证失败：CREATE TABLE 居然成功了 ⇒ 这不是物理只读")
        except sqlite3.OperationalError:
            out("P0｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写｜DB=%s" % src)
        dst_path = os.path.join(tempfile.gettempdir(), "r289b_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
        out("P1｜副本已建 %s（原件 %d 字节，messages=%d 行可数）｜原件跑前 sha=%s mtime_ns=%d"
            % (dst_path, os.path.getsize(src), dst.execute("SELECT COUNT(*) FROM messages").fetchone()[0],
               sha0, mt0))
    except SystemExit:
        raise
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
    out("P1b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    cols = [r[1] for r in dst.execute("PRAGMA table_info(messages)")]
    miss = [c for c in ["content", "meta_json", "created_at", "role"] if c not in cols]
    if miss:
        die(2, "messages 列名现读缺 %s（实得 %s）⇒ 别按记忆猜列名" % (miss, cols))
    rows = dst.execute("SELECT id, content, meta_json, created_at FROM messages "
                       "WHERE role='assistant' ORDER BY created_at").fetchall()
    kinds, bad_meta, clar = {}, 0, []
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
    num = [(rid, t, m, c) for rid, t, m, c in clar if narrow.search(t)]
    out("P2｜kind 分布=%s（meta 解析失败=%d）｜分母 clarify=%d｜分子（窄尺命中）=%d｜率=%.3f"
        % (kinds, bad_meta, len(clar), len(num), (len(num) / len(clar)) if clar else 0.0))

    H, X, O_rows = [], [], []
    cnt_form_rows = {"A": 0, "F": 0, "O": 0}
    removed_total = {"A": 0, "F": 0, "O": 0}
    for rid, t, m, created in num:
        after = strip(t, [])
        b, a = WIDE.findall(t), WIDE.findall(after)
        gone = [x for x in b if b.count(x) > a.count(x)]
        try:
            ct = datetime.fromisoformat(str(created))
        except Exception:
            die(2, "created_at 解析不了（id=%s 原串 %r）⇒ 时刻轴作废" % (rid, created))
        late = []
        for tok in gone:
            f = form_of(tok)
            removed_total[f] += 1
            if f == "A" and ct >= dA:
                late.append(("A", tok))
            elif f == "F" and ct >= dF:
                late.append(("F", tok))
        for f in {form_of(x) for x in b}:
            cnt_form_rows[f] += 1
        rec = (rid, str(created), sorted({form_of(x) for x in b}), len(gone),
               sorted(set(str(x) for x in a)))
        if late:
            X.append((rid, str(created), late))
        elif gone:
            H.append(rec)
        if any(form_of(x) == "O" for x in a):
            O_rows.append(rec)
    out("P3｜逐行分档：H（当时该形态还没覆盖，与历史形状一致）=%d｜🔴X（当时已覆盖却仍在库里＝绕过通道）=%d｜"
        "含 O 形状残留的行=%d｜合计判档=%d（分子 %d）" % (len(H), len(X), len(O_rows), len(H) + len(X), len(num)))
    out("P3｜被摘标记按形态计数：A=%d F=%d O=%d｜含某形态标记的行数：A=%d F=%d O=%d"
        % (removed_total["A"], removed_total["F"], removed_total["O"],
           cnt_form_rows["A"], cnt_form_rows["F"], cnt_form_rows["O"]))
    out("P3｜H 档前 6 行（id/created_at/该行形态/被摘数/清洗后残留）=%s" % H[:6])
    out("P3｜X 档全部（id/created_at/晚于覆盖时刻的形态与字面）=%s" % X[:12])
    out("P3｜O 残留字面（合并形态与书名号，清洗今天也不认）=%s"
        % sorted({tok for rec in O_rows for tok in rec[4]}, key=str)[:12])
    dd = {}
    for rec in H:
        dd[rec[1][:10]] = dd.get(rec[1][:10], 0) + 1
    dx = {}
    for rid, created, late in X:
        dx[created[:10]] = dx.get(created[:10], 0) + 1
    out("P6｜时间集中度（§0.13）：H 档按日=%s｜X 档按日=%s" % (dd, dx))

    sha1_, mt1_ = stat_of(src)
    if (sha1_, mt1_) != (sha0, mt0):
        die(2, "原件被碰了：跑前 (%s,%d) 跑后 (%s,%d)" % (sha0, mt0, sha1_, mt1_))
    out("P1z｜原件跑后 sha=%s mtime_ns=%d 与跑前逐字相等 ⇒ 线上库未被碰" % (sha1_, mt1_))

    if len(num) < 10:
        RC = 3
        out("判读：分子 %d < 10 ⇒ 计数照打、率不写，记未测 ⇒ R289B_RC=3" % len(num))
    elif X:
        RC = 1
        out("判读：X 档 %d 行**在其标记形态已被 strip 覆盖之后**仍带着角标出厂（%s）⇒ 有一条不经清洗链的落库通道；"
            "本轮摆数不定位 ⇒ R289B_RC=1" % (len(X), X[:5]))
    else:
        RC = 0
        out("判读：X=0 ⇒ 这 %d 行的角标全部落在「当时那个形态还没进 pattern」的窗口里（H=%d，含 O 残留行=%d）"
            "⇒ 未决 56 的『形态当时不认』这一支**成立到行级**；🔴 提交时刻只是线上可用的下界，所以这句只声称"
            "『与历史形状一致』，不声称『当时确实没有绕过通道』；新缺陷候选＝合并形态 `[1, 2]`/`【1, 2】`"
            "（清洗到今天也不认，O 行 %d）⇒ R289B_RC=0" % (len(num), len(H), len(O_rows), len(O_rows)))
    out("R289B_RC=%d｜零产品代码、零模型调用（strip_dangling_citations 是纯函数）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())
