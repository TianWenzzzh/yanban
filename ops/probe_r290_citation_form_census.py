r"""轮 290 S1：全库 assistant 行的编号痕迹普查——三把尺各认什么（给未决 57 一个分母）。

零模型调用、物理只读、只在容器里跑；本机干跑同一份文件（库换成仓内被跟踪那份的**副本**）：
  MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python \
    输出/scripts/run_cloud_probe.py <本文件绝对路径>
  只量三把尺的覆盖面、不连库（本机也能跑，给未决 57 的措辞当凭据）：
  cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u ../../输出/scripts/probe_r290_citation_form_census.py --rulers

为什么要这一台（全部现读，不是回忆）：
  · 轮 289 在 `docs/UNDERMIND_BORROW.md` 新登未决 57 时写了一句「窄尺 `_CITE_TRACE` 认合并形态」——
    而轮 285 的 Q7 牙（`输出/_logs/r285_s1_localdry3.log`）实测「宽有窄无 = [fx_方括号合并 `[1, 2]`, fx_锚点式 `#paper-7`]」，
    也就是**窄尺不认合并形态**。那句话的强度超过了它自己的证据 ⇒ 本轮先把三把尺对各形态的覆盖面**逐格量出来**，
    再按实测改口（跨文件更正），最后才谈占比。
  · 未决 57 真正要的分母是：**有多少行的编号痕迹是清洗步摘不掉的**（按 kind 分档，不看历史，只看现行行为）。

跑前写死的判据（跑完不许改口径）：
  R0 三把尺的定义（都不写死 pattern，从部署那份源码现读）：
     尺①「产品窄尺」＝ `mentor._CITE_TRACE`（现读 pattern 打印一次）；
     尺②「产品清洗」＝ `mentor.strip_dangling_citations(正文, [])` 前后是否变化（**黑盒**，不解析它的正则）；
     尺③「仪器宽尺」＝ 本文件自己的 WIDE（`[...]`／`【...】`／`《...》`／`#paper-N` 四类串），
        🔴 这把尺只用来报「人眼看着像编号痕迹」的分布，**不用来判产品对不对**（§0.10：判据不许与仪器共一把尺）。
  R1 覆盖面矩阵（7 句合成 fixture，逐句打印 尺①/尺②/尺③ 三列布尔）＋两颗预登记牙：
     牙甲：`依据[1]` 与 `依据【1】` 必须三列全 True（否则本轮对现行行为的假设错了 ⇒ RC=2）；
     牙乙：必须**至少一句**是「尺③ True ∧ 尺② 不摘」，且必须**至少一句**是「尺③ True ∧ 尺① False」
           （合并形态／`#paper-N` 属哪一格由实测决定，不预设）；两句都缺 ⇒ RC=2（尺子没分辨力，普查作废）。
     矩阵的实测值就是未决 57 措辞的依据，🔴 打印原样，不改写成"看起来对"的版本。
  R2 普查（逐行，全库 `role='assistant'`）：按 kind 分档（kind 从 `meta_json` 现读，全集打印），每档报
     行数｜尺① 命中行｜尺③ 命中行｜差集两个方向（宽有窄无／窄有宽无）｜
     🔴 **靶族行＝尺③ 命中 ∧ 尺② 不摘**（＝现行清洗永远摘不掉的那一族，未决 57 的分母）。
  R3 率与地板（写死）：某档 分母 ≥60 ∧ 靶族分子 ≥10 才写率（三位小数），否则**只报计数**并显式写
     「这一格不充当率」；全库 assistant 行 <30 ⇒ RC=3（本轮没有可用分母）。
  R4 O 形态明细：靶族行里清洗后仍残留的宽尺字面，去重计次打 top 20（这就是「要扩 pattern 就得扩哪些字面」的靶子）。
  R5 时间集中度（§0.13）：靶族行按 `created_at` 日历日报分布，最大单日与占比一起报，不合成一句率。
  R6 只读与原件：`?mode=ro` ∧ `PRAGMA query_only=ON` ∧ 当场 CREATE 被拒；查询全打在 `Connection.backup` 出的副本上；
     原件 sha256＋mtime_ns 跑前跑后逐字相等；调产品函数前把 `companion.db.DB_PATH` 钉到副本并清 `_CONN`。
     任一不过 ⇒ RC=2 且不数。
退出码：0＝牙咬住 ∧ 分母够 ∧ 逐行都判进档｜1＝判据指向不通过（本台的"不通过"＝靶族分子为 0 却声称未决 57 成立）
  ｜2＝尺子/只读/签名坏了｜3＝分母不足（计数照打，不充当读数）。
天花板（写死）：尺② 是黑盒前后对比，不解释它内部为什么认/不认；尺③ 是我造的宽尺，它的命中不等于产品认；
  「当时落库有没有经过清洗」库里没有字节，本轮**不判**（只量现行行为）；不碰线上库、不花配额。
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

WIDE = re.compile(r"\[[^\[\]\n]{1,12}\]|【[^】\n]{1,12}】|《[^》\n]{1,40}》|#paper-\d+")
FIX = ["给我这篇依据[1]就够了。", "给我这篇依据【1】就够了。",
       "三篇依据[1, 2]，你先说数据。", "三篇依据【1, 2】，你先说数据。",
       "我看了《图异常检测综述》，先问两件事。", "详见 #paper-7，先说投哪。",
       "纯文字回答，没有任何编号。"]


def out(s):
    print(s, flush=True)


def die(code, msg):
    out("🔴 %s ⇒ R290_RC=%d" % (msg, code))
    sys.exit(code)


def main() -> int:
    rulers_only = "--rulers" in sys.argv[1:]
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
    out("R0｜产品窄尺 pattern 现读=%s（出处 %s）｜清洗函数=%s" % (narrow.pattern, mentor.__file__, strip.__name__))

    # ── R1 三把尺覆盖面矩阵 ＋ 两颗牙 ──────────────────────────────────
    out("R1｜覆盖面矩阵（尺①窄＝%s｜尺②清洗会摘｜尺③宽＝%s）" % (narrow.pattern, WIDE.pattern))
    rows = []
    for t in FIX:
        n_hit = bool(narrow.search(t))
        after = strip(t, [])
        s_hit = after != t
        w_toks = WIDE.findall(t)
        resid = WIDE.findall(after)
        rows.append((t[:16], n_hit, s_hit, bool(w_toks), resid))
        out("R1｜%-18s 窄=%s 摘=%s 宽=%s｜清洗后残留=%s" % (t[:16], n_hit, s_hit, bool(w_toks), resid))
    a_ok = rows[0][1] and rows[0][2] and rows[0][3]
    b_ok = rows[1][1] and rows[1][2] and rows[1][3]
    if not (a_ok and b_ok):
        die(2, "牙甲没咬住：`[1]`／`【1】` 三列应当全 True，实得 %s / %s" % (rows[0][1:4], rows[1][1:4]))
    tooth_y1 = any(w and not s for _, _, s, w, _ in rows)
    tooth_y2 = any(w and not n for _, n, _, w, _ in rows)
    if not (tooth_y1 and tooth_y2):
        die(2, "牙乙缺向：宽有窄不认=%s ∧ 宽有清洗不摘=%s 必须同时成立，否则这把尺没分辨力" % (tooth_y1, tooth_y2))
    out("R1｜TEETH=OK｜牙甲两句三列全真；牙乙两向都在（清洗不摘的宽尺形态存在，且窄尺漏认的形态也存在）")

    if rulers_only:
        out("R1｜--rulers：只量覆盖面，不连库 ⇒ R290_RC=0")
        return 0

    # ── R6 物理只读 ＋ 副本 ───────────────────────────────────────────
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
            ro.execute("CREATE TABLE r290_probe_write(x)")
            die(2, "RO 自证失败：CREATE TABLE 成功了 ⇒ 这不是物理只读")
        except sqlite3.OperationalError:
            out("R6｜RO_SELFTEST=OK｜mode=ro＋query_only＋当场拒写｜DB=%s" % src)
        dst_path = os.path.join(tempfile.gettempdir(), "r290_copy.db")
        dst = sqlite3.connect(dst_path)
        ro.backup(dst)
        out("R6｜副本已建 %s（原件 %d 字节）｜原件跑前 sha=%s mtime_ns=%d"
            % (dst_path, os.path.getsize(src), sha0, mt0))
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
    out("R6b｜产品 DB_PATH 已钉到副本=%s 且 _CONN 置空" % cdb.DB_PATH)

    cols = [r[1] for r in dst.execute("PRAGMA table_info(messages)")]
    miss = [c for c in ["content", "meta_json", "created_at", "role"] if c not in cols]
    if miss:
        die(2, "messages 列名现读缺 %s（实得 %s）" % (miss, cols))
    recs = dst.execute("SELECT id, content, meta_json, created_at FROM messages "
                       "WHERE role='assistant' ORDER BY created_at").fetchall()

    per = {}
    bad_meta = 0
    target_created = {}
    resid_forms = {}
    n_target = 0
    for rid, content, meta, created in recs:
        try:
            m = json.loads(meta) if meta else {}
            k = m.get("kind")
        except Exception:
            bad_meta += 1
            k = None
        t = content or ""
        w_toks = WIDE.findall(t)
        after = strip(t, []) if w_toks else t
        resid = WIDE.findall(after)
        d = per.setdefault(k, dict(rows=0, narrow=0, wide=0, w_only=0, n_only=0, target=0, ntarget=0))
        d["rows"] += 1
        n_hit = bool(narrow.search(t))
        w_hit = bool(w_toks)
        s_gone = w_toks and (after != t)
        d["narrow"] += int(n_hit)
        d["wide"] += int(w_hit)
        if w_hit and not n_hit:
            d["w_only"] += 1
        if n_hit and not w_hit:
            d["n_only"] += 1
        if n_hit and not s_gone:
            d["ntarget"] += 1          # 产品口径靶族：窄尺认它是引用痕迹，现行清洗却摘不掉
        if w_hit and not s_gone:
            d["target"] += 1           # 仪器宽尺上界：含 `[系统]` 这类中文标签，只作上界不判对错
            n_target += 1
            day = str(created)[:10]
            target_created[day] = target_created.get(day, 0) + 1
            for x in resid:
                resid_forms[x] = resid_forms.get(x, 0) + 1
    out("R2｜kind 现读全集=%s（meta 解析失败=%d）" % (sorted(k for k in per), bad_meta))
    n_total = 0
    for k in sorted(per, key=lambda v: str(v)):
        d = per[k]
        rate = ("率=%.3f" % (d["ntarget"] / d["rows"])) if (d["rows"] >= 60 and d["ntarget"] >= 10) else "不写率（分母<60 或产品口径靶族<10）"
        n_total += d["ntarget"]
        out("R2｜kind=%-12s 行数=%d｜窄尺命中=%d｜宽尺命中=%d｜宽有窄无=%d｜窄有宽无=%d｜"
            "🔴产品口径靶族（窄尺认 ∧ 清洗摘不掉）=%d → %s｜宽尺上界=%d"
            % (k, d["rows"], d["narrow"], d["wide"], d["w_only"], d["n_only"], d["ntarget"], rate, d["target"]))
    out("R4｜靶族里清洗后残留的宽尺字面 top20（去重计次）=%s"
        % sorted(resid_forms.items(), key=lambda kv: (-kv[1], str(kv[0])))[:20])
    out("R5｜靶族行时间集中度：按日历日共 %d 天，最大单日=%s"
        % (len(target_created), sorted(target_created.items(), key=lambda kv: -kv[1])[:5]))
    total_rows = sum(d["rows"] for d in per.values())
    if total_rows < 30:
        RC = 3
        out("判读：全库 assistant 行=%d < 30 ⇒ 计数照打、**不充当读数** ⇒ R290_RC=3" % total_rows)
    elif n_total == 0:
        RC = 1
        out("判读：产品口径靶族（窄尺认 ∧ 清洗摘不掉）＝0 ⇒「未决 57 有真实分母」这句不成立（现行清洗覆盖得住）⇒ R290_RC=1")
    else:
        RC = 0
        out("判读：牙甲/牙乙都咬住 ∧ 逐行都判进档 ∧ **产品口径靶族=%d 行**（宽尺上界=%d 行，含 `[系统]` 这类中文标签，只作上界）"
            "⇒ 未决 57 拿到分母 ⇒ R290_RC=0" % (n_total, n_target))
    sha1_, mt1_ = stat_of(src)
    if (sha1_, mt1_) != (sha0, mt0):
        die(2, "原件被碰了：跑前 (%s,%d) 跑后 (%s,%d)" % (sha0, mt0, sha1_, mt1_))
    out("R6z｜原件跑后 sha=%s mtime_ns=%d 与跑前逐字相等 ⇒ 线上库未被碰" % (sha1_, mt1_))
    out("R290_RC=%d｜零产品代码、零模型调用（strip/violations 都是纯函数）" % RC)
    return RC


if __name__ == "__main__":
    sys.exit(main())
