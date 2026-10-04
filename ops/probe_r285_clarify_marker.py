r"""轮 285 S1：把「clarify（反问）轮却挂了角标」这一族从 轮 243 的一句附注升成**常驻可复跑读数**。

零模型调用、物理只读、只在容器里跑：
  `MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/run_cloud_probe.py <本文件绝对路径>`
本机干跑（同一份文件，库换成仓内被跟踪那份的**副本**）：
  `cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe -u ../../输出/scripts/probe_r285_clarify_marker.py`

为什么这一族值得单独立尺（全部现读代码，file:line 落笔前逐条重查）：
  1. 屏面上 `[n]` 会被 `webui/src/pages/Companion.tsx:81` 的 `linkifyCitations` 变成可点链接 `#paper-n`，
     点击走 `/cite/context`（`companion/api/router.py:362`）；编号是对**项目级**列表取的
     （`paper_memory.list_papers`，`companion/memory/paper_memory.py:60-71`，`ORDER BY created_at DESC`），
     越界 ⇒ `HTTPException(404)`（`router.py:384-385`）⇒ 前端 `.catch` 落 `true_gap`「依据查询失败」
     （`Companion.tsx:679-681`）。⇒ 「点了有没有东西」是可机械分档的。
  2. 闸门这一侧：`mentor.thin_citation`（`companion/conversation/mentor.py:996-1003`）第一条件是 `bool(papers)`，
     而反问轮在 `companion/conversation/dialogue_manager.py:258-262` 直接 return、根本不检索 ⇒ `papers=[]`
     ⇒ `no_citation` 永不成立；`mentor.violations`（`mentor.py:1063-1101`）的 12 条键里没有任何一条看
     「这一轮零依据却挂了角标」。🔴 但**闸门确实跑了**（`dialogue_manager.py:526` 对 clarify 轮同样调 `repair`）
     ⇒ 所以这一格是「跑了却看不见」＝§4.2 说的仪器看得见而闸门看不见，不是「没接线」。
  3. 轮 243 只留了一句「clarify 侧 5/127 行带角标（只报数不判对错）」，没有常驻尺子；库里那份数也已经过期
     （库在长）。⇒ 本仪器出的是**现在**的分母、编号落地分档、以及闸门对真文本的开火面。

跑前写死的判据（跑完不许改口径）：
  Q0 物理只读三件齐：`?mode=ro` ＋ `PRAGMA query_only=ON` ＋ 当场 `CREATE TABLE` 必须被拒 ⇒ `RO_SELFTEST=OK`；
     任一不过 ⇒ **RC=2，一条数都不出**。
  Q1 原件未被碰：所有查询打在 `sqlite3.Connection.backup` 出来的 `/tmp/r285_copy.db` 上；跑前跑后各对原件算一次
     sha256 与 `st_mtime_ns` 并断言逐字相等。不等 ⇒ RC=2。
     🔴 要调产品自己的读函数（`list_papers` 走 `db.get_conn()`，那会开写连接并 `executescript(SCHEMA)`）
     之前，先把 `companion.db.DB_PATH` 钉到副本、并把 `_CONN` 置空；钉完打印一次证明。
  Q2 kind 全集与产品窄尺都从**部署的那份源码**现读：kind 按全部 `"kind":` 写入点扫（轮 284 咬过「只取一条」）；
     窄尺取 `mentor._CITE_TRACE`（不抄正则、不写死 pattern）。任一取不到 ⇒ RC=2。
  Q3 分母＝全库 `role='assistant'` ∧ `kind=='clarify'` 的行；分子按**两把尺各出一份**：
     宽尺（仪器独立尺，含合并形态 `[1, 2, 3]` 与 `#paper-N`，编号逐个拆出来）；
     窄尺（产品 `_CITE_TRACE.search`）。并打「宽尺见到而窄尺见不到」与反方向的行数＝§0.10 的差集尺。
     **分母 < 30 ⇒ RC=3**（计数照打、率不写）。分子 < 10 ⇒ Q4/Q5/Q6 的子格只报计数，显式写「这份分布不充当率」，
     但 Q3 那条主率（分子 ÷ clarify 行）照写——它的分母够。
  Q4 编号落地分档（逐个分子行）：`max(编号)` vs 现读该项目 `papers` 表条数 ⇒ a) 编号 > 条数＝现在点了也 404（死角标）；
     b) 编号 ≤ 条数＝会落到一张卡，但那张卡**不是这一轮给的**（这一轮 `paper_count` 见 Q8）。
     🔴 「现读条数」是**现在**的数，历史值库里没有字节 ⇒ 这一档只报「现读可落/不可落」，当时如何＝未测。
     并抽最多 5 个项目把「我自己复刻的 COUNT」与「产品 `list_papers` 的长度」对账，不等 ⇒ RC=2 且不往下算。
  Q5 闸门开火面（真文本、产品函数）：对每个分子行调 `mentor.violations(text, papers=[], user_text="")`，
     数「任何一条键为 True」的行数并打印开火的键名。
     两颗牙（同一份函数、合成文本）：正对照＝有实质内容且**零角标**的句子 × `papers=[3 篇占位]` ⇒ `no_citation` 必须 True；
     反对照＝同一句 × `papers=[]` ⇒ 必须 False（这一支证明「看不见」是 `bool(papers)` 那道门，不是我调错了函数）。
     任一不符 ⇒ RC=2（尺子没牙，Q5 作废）。
  Q5b 循环体自证：两行**合成**的 clarify 形状文本也走 Q4/Q5 同一支函数（只申报「合成、不是产品读数」），
     目的是本机干跑时分子为 0 也能把循环体跑一遍——否则上线首跑的错就不在分布而在代码。
  Q5c 差分牙（这一格才是机制证明，不靠猜键名）：对每个分子行比较
     `violations(原文, papers=[])` 与 `violations(角标降级成裸数字后的同一句, papers=[])` 的**整本字典**。
     🔴 降级不是删除：`[1]`→`1`（数字留着、只去掉方括号形态），并逐行断言「数字多重集不变」——
        删除式会把数字一起带走，`no_quantity`/`no_substance` 就因「数量 token 少一个」而翻，
        那是内容差不是形态差（第一版线上跑就因此把 8/36 行误读成「闸门看得见角标」，已复跑纠正）。
     ⇒ 「逐键相同的行数」＝角标**形态**在场与否对闸门输出毫无影响的直接凭据（§0.9：从被测那一侧读得到）。
     反向牙（同一把差分尺必须会开火）：交付形状那句（有实质内容、有数量）`[1]` 与降级成 `1`，
     在 `papers` 非空时输出必须**不同**（`no_citation` 翻转）；数字被改动、降级不成预期串、或交付形状也不翻转 ⇒ RC=2。
     真分子行「全相同」而反向牙「翻转」＝一缺一有，这才叫盲区；两侧同形（都相同或都不同）＝尺子没分辨力。
  Q6 时间集中度（§0.13）：分子行按 `created_at` 的日历日分布，与 clarify 总日历日数一起报，不合成一句率。
  Q7 分辨力牙（六句 fixture，跑前定死期望，且**两个方向都要有差集**）：
     `[3]` 与 `【12】` 两把尺都命中；`[1, 2]`（合并形态）与 `#paper-7` 只有宽尺命中；
     `《标题》` 只有窄尺命中（产品的尺认书名号、我这把编号尺不认）；纯文字两句都不命中。
     期望不符、或差集只剩一个方向 ⇒ RC=2（两把尺读成同一个数＝没有差集，Q3 的差集那格作废）。
  Q8 前提自证：clarify 行的 `paper_count` 取值分布打出来；非 0 的行数 > 0 ⇒ 在判读行显式写「这一轮零依据」的前提破了。

🔴 本机干跑咬到的三处仪器盲区（都在上线前改掉，改的是仪器不是判据口径）：
   ① 按绝对路径起脚本时 sys.path 里是**脚本所在目录**而不是 cwd，只插 `/app` ⇒ 容器里能 import、本机干跑必
      `ModuleNotFoundError`（被认路哨兵正确拦下、一条数都没出）。现在 `/app` 与 cwd 两处都插：容器里 cwd 本来就是
      /app（`run_cloud_probe.py` 会 `cd /app`），加 cwd 是空操作。
   ② 我第一版把「`[1, 2]` 合并形态产品的窄尺也认」写进了牙的期望，实测**错**：现读 pattern 是
      `\[\d{1,2}\]|【\d{1,2}】|《` ⇒ `[1, 2]` 里有逗号，`\d{1,2}` 后必须紧跟 `]`，所以合并形态窄尺看不见。
      这不是放宽判据，是我对**被测那一侧的尺**记错了形状 ⇒ 期望照 pattern 改回事实，并把差集做成两个方向各有样本
      （宽有窄无＝合并形态＋`#paper-N`；窄有宽无＝书名号），否则 Q3 那两格差集会退化成一句猜。
   ③ `messages` 表**没有** `project_id` 列（现读列名＝id/conversation_id/role/content/meta_json/created_at），
      项目键在 `conversations`（`companion/db.py:34-46`）⇒ 那条「列名现读、缺就 RC=2」的守卫替我拦下了按记忆猜列名。
      现在取数走 `LEFT JOIN conversations`，并把挂不上项目的行**单列成档**（Q3 报 orphan 数、Q4 记「够不着」不判），
      不把孤儿行混进落地分档的分母。

RC 语义：0＝Q0–Q2/Q4/Q5/Q7 全过且 clarify 分母 ≥30，有可出示读数／2＝尺子或通道坏了（读数作废）
        ／3＝分母不足（计数留档、不写率）。本仪器**不产出 RC=1**：它量分档与闸门可见面，不判产品对错
        ——要不要把这一族升成硬闸门是拍板项（登记未决 56）。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import sys
import tempfile
from collections import Counter
from pathlib import Path

DENOM_FLOOR = 30          # 跑前定死：clarify 行 < 30 ⇒ RC=3
NUM_FLOOR = 10            # 跑前定死：分子 < 10 ⇒ 子格只报计数
COPY = os.path.join(tempfile.gettempdir(), "r285_copy.db")
SEQ = r"\d{1,2}(?:\s*[,，、]\s*\d{1,2})*"
WIDE = re.compile(r"\[(" + SEQ + r")\]|【(" + SEQ + r")】|#paper-(\d{1,3})")
SEP = re.compile(r"[,，、]")
_CITE = None              # Q2c：产品窄尺，从部署模块现读


def die(rc, msg):
    print("🔴 " + msg + " ⇒ R285_RC=%d" % rc)
    sys.exit(rc)


def sha_of(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def wide_nums(text):
    out = []
    for tup in WIDE.findall(text or ""):
        for part in [x for x in tup if x]:
            for tok in SEP.split(part):
                tok = tok.strip()
                if tok.isdigit():
                    out.append(int(tok))
    return out


def narrow_hit(text):
    return bool(_CITE.search(text or ""))


def demote_marks(text):
    """把角标**降级**成同样的裸数字（`[1, 2]`→`1, 2`、`#paper-7`→`7`），不删数字。

    🔴 第一版这里是 `sub("")` 删除式，线上首跑因此把 8/36 行报成「闸门对角标有反应」——
       实际是 `[1]` 里那个数字被一起删了，`no_quantity`/`no_substance` 因「数量 token 少了一个」而翻，
       与角标形态无关。差分尺必须只动**形态**、不动**内容**。
       第二版另写了一把不带捕获组的 `STRIP`，于是 `m.groups()` 对 `[1]` 是 `(None,)`、替换成空串，
       数字照样丢——是下面那条「数字多重集不变」的断言把它拦住的（本机复跑 RC=2）。现在复用 WIDE 本身。
    """

    def _sub(m):
        return "".join(g for g in m.groups() if g)

    return WIDE.sub(_sub, text or "")


# ---- Q2 kind 全集与窄尺从部署源码现读 -----------------------------------------------------
try:
    # 🔴 本机干跑咬出来的：按绝对路径起脚本时，Python 把**脚本所在目录**（这里是 输出/scripts）放进 sys.path，
    #    cwd 不进 ⇒ 只插 /app 的话，容器里能跑而本机干跑必然 ModuleNotFoundError。两处都插：容器里 cwd 本来就是
    #    /app（run_cloud_probe 会 `cd /app`），加 cwd 是空操作；本机才按仓根找到 companion。
    sys.path[:0] = ["/app", os.getcwd()]
    import companion.db as _dbmod                          # noqa: E402
    import companion.conversation.dialogue_manager as _dm  # noqa: E402
    import companion.conversation.mentor as _mentor        # noqa: E402
except Exception as e:                                      # noqa: BLE001
    die(2, "认路哨兵：import 失败 %r ⇒ 测不了不是线上坏，不读任何结论" % (e,))
DM_SRC = _dm.__file__
ME_SRC = _mentor.__file__
_pts = [(i + 1, ln.strip()) for i, ln in enumerate(open(DM_SRC, encoding="utf-8").read().splitlines())
        if '"kind":' in ln]
PRODUCT_KINDS = set()
for _ln in [x[1] for x in _pts]:
    PRODUCT_KINDS.update(re.findall(r'"kind":\s*"([a-z_]+)"', _ln))
    for a, b in re.findall(r'"kind":\s*"([a-z_]+)"\s*if[^}]*?else\s*"([a-z_]+)"', _ln):
        PRODUCT_KINDS.update((a, b))
if "clarify" not in PRODUCT_KINDS or not _pts:
    die(2, "Q2：产品 kind 现读失败（出处 %d 处、集合 %s）⇒ 分母取不出来" % (len(_pts), sorted(PRODUCT_KINDS)))
_CITE = getattr(_mentor, "_CITE_TRACE", None)
if _CITE is None or not hasattr(_CITE, "search"):
    die(2, "Q2c：在 %s 里拿不到 `mentor._CITE_TRACE`（拿到 %r）⇒ 不自己造一把窄尺冒充产品的" % (ME_SRC, _CITE))
print("Q2｜kind 全集=%s（出处 %s）｜窄尺 %s.pattern=%s（出处 %s）"
      % (sorted(PRODUCT_KINDS), [f for f, _ in _pts], "_CITE_TRACE", _CITE.pattern, ME_SRC), flush=True)
DB = str(_dbmod.DB_PATH)
if not os.path.exists(DB):
    die(2, "Q2：库路径 %s 不在场 ⇒ 够不着，不是线上没有数据" % DB)

# ---- Q0 物理只读三件齐 -------------------------------------------------------------------
try:
    src_conn = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
except sqlite3.Error as e:
    die(2, "Q0：只读连接连不上 %r ⇒ 不退回写连接" % (e,))
src_conn.execute("PRAGMA query_only=ON")
try:
    src_conn.execute("CREATE TABLE _r285_ro_guard(x)")
    src_conn.rollback()
    die(2, "Q0：写居然成功了 ⇒ 这台不是只读，不读任何结论")
except sqlite3.OperationalError:
    print("Q0｜RO_SELFTEST=OK｜mode=ro＋query_only＋SQLite 当场拒写 ⇒ 物理只读｜DB=" + DB, flush=True)

# ---- Q1 副本 + 原件跑前指纹；然后把产品读函数钉到副本 --------------------------------------
h0, t0 = sha_of(DB), os.stat(DB).st_mtime_ns
if os.path.exists(COPY):
    os.remove(COPY)
dst = sqlite3.connect(COPY)
src_conn.backup(dst)
dst.close()
src_conn.close()
_dbmod.DB_PATH = Path(COPY)
_dbmod._CONN = None
print("Q1｜副本已建 %s（%d 字节）｜原件跑前 sha=%s mtime_ns=%d｜Q1b｜产品 DB_PATH 已钉到副本=%s 且 _CONN=None"
      % (COPY, os.path.getsize(COPY), h0[:12], t0, _dbmod.DB_PATH), flush=True)

# ---- Q7 分辨力牙（两把尺必须能读出差集） ---------------------------------------------------
FX = [("fx_单角标", "先看第一步[3]。", {3}, True),
      ("fx_方括号合并", "先看第一步[1, 2]。", {1, 2}, False),
      ("fx_全角", "结论见【12】。", {12}, True),
      ("fx_锚点式", "跳转 #paper-7 那一条。", {7}, False),
      ("fx_书名号", "《占位论文标题一则》里说过。", set(), True),
      ("fx_纯文字", "先把题目收敛成一句话。", set(), False)]
bad = []
for nm, t, exp_w, exp_n in FX:
    if set(wide_nums(t)) != exp_w or narrow_hit(t) != exp_n:
        bad.append((nm, wide_nums(t), narrow_hit(t), exp_w, exp_n))
if bad:
    die(2, "Q7：角标尺的牙没咬到预登记形状 %s ⇒ 两把尺读成同一个数，差集那格作废" % bad)
DIF_A = [(nm, wide_nums(t)) for nm, t, _, _ in FX if set(wide_nums(t)) and not narrow_hit(t)]
DIF_B = [nm for nm, t, _, _ in FX if not set(wide_nums(t)) and narrow_hit(t)]
if not DIF_A or not DIF_B:
    die(2, "Q7：差集只测出一个方向（宽有窄无=%s 窄有宽无=%s）⇒ 没证明两把尺各自瞎在哪一侧" % (DIF_A, DIF_B))
print("Q7｜TEETH=OK｜六句 fixture 形状全对｜宽有窄无=%s｜窄有宽无=%s（两向都有 ⇒ 差集尺有分辨力）"
      % (DIF_A, DIF_B), flush=True)

# ---- 取数（全打在副本上） ------------------------------------------------------------------
db = sqlite3.connect(COPY)
mcols = [r[1] for r in db.execute("PRAGMA table_info(messages)")]
need = {"id", "conversation_id", "role", "content", "meta_json", "created_at"}
if not need.issubset(mcols):
    die(2, "Q1：messages 列名现读缺 %s（实得 %s）⇒ 别按记忆猜列名" % (sorted(need - set(mcols)), mcols))
ccols = [r[1] for r in db.execute("PRAGMA table_info(conversations)")]
if not {"id", "project_id"}.issubset(ccols):
    die(2, "Q1：conversations 列名现读=%s 没有 id/project_id ⇒ 行到项目的键不成立" % ccols)
pcols = [r[1] for r in db.execute("PRAGMA table_info(papers)")]
if "project_id" not in pcols:
    die(2, "Q4：papers 列名现读=%s 没有 project_id ⇒ 编号落地分档够不着" % pcols)
rows = db.execute("SELECT m.id, c.project_id, m.content, m.meta_json, m.created_at FROM messages m "
                  "LEFT JOIN conversations c ON c.id=m.conversation_id WHERE m.role='assistant'").fetchall()
pc_cache = {}


def proj_count(pid):
    if pid not in pc_cache:
        pc_cache[pid] = db.execute("SELECT COUNT(*) FROM papers WHERE project_id=?", (pid,)).fetchone()[0]
    return pc_cache[pid]


kinds = Counter()
clarify = []            # (id, pid, text, created, paper_count)
paper_count_absent = 0
orphan = 0
for mid, pid, text, meta, created in rows:
    try:
        d = json.loads(meta or "{}")
    except Exception:                                    # noqa: BLE001
        continue
    if not isinstance(d, dict):
        continue
    k = d.get("kind")
    kinds[str(k)] += 1
    if pid is None:
        orphan += 1
    if k == "clarify":
        clarify.append((mid, pid, text or "", created, d.get("paper_count")))
        if "paper_count" not in d:
            paper_count_absent += 1
DEN = len(clarify)
NUM_W = [c for c in clarify if wide_nums(c[2])]
NUM_N = [c for c in clarify if narrow_hit(c[2])]
ids_w, ids_n = {c[0] for c in NUM_W}, {c[0] for c in NUM_N}
print("Q3｜assistant 行 kind 分布=%s｜分母 kind=clarify 行=%d（缺席 paper_count 的 clarify 行=%d｜挂不上项目的行=%d，"
      "这些行 Q4 只能记「够不着」不判）｜meta 解析失败=%d" % (dict(kinds), DEN, paper_count_absent, orphan, len(rows) - sum(kinds.values())), flush=True)
print("Q3b｜分子：宽尺=%d（率 %s）｜窄尺=%d（率 %s）｜宽尺见到而窄尺见不到=%d｜窄尺见到而宽尺见不到=%d"
      % (len(NUM_W), ("%.3f" % (len(NUM_W) / DEN)) if DEN else "分母为 0",
         len(NUM_N), ("%.3f" % (len(NUM_N) / DEN)) if DEN else "分母为 0",
         len(ids_w - ids_n), len(ids_n - ids_w)), flush=True)
PC_DIST = Counter(str(c[4]) for c in clarify)
PC_NONZERO = sum(1 for c in clarify if isinstance(c[4], int) and c[4] != 0)
print("Q8｜clarify 行 paper_count 取值分布=%s｜非 0 的行=%d（>0 ⇒ 判读行要写「这一轮零依据」的前提破了）"
      % (dict(PC_DIST), PC_NONZERO), flush=True)

# ---- Q4 编号落地分档（含与产品 list_papers 的对账） ----------------------------------------
dead, resolvable, unreachable = [], [], []
for mid, pid, text, created, pc in NUM_W:
    n = max(wide_nums(text))
    if pid is None:
        unreachable.append((mid, n, pc))
        continue
    (dead if n > proj_count(pid) else resolvable).append((mid, pid, n, proj_count(pid), pc))
samp = sorted({c[1] for c in resolvable + dead})[:: max(1, len({c[1] for c in resolvable + dead}) // 5)][:5]
from companion.memory import paper_memory as _pm        # noqa: E402
for pid in samp:
    n_sql = proj_count(pid)
    n_mem = len(_pm.list_papers(pid))
    if n_sql != n_mem:
        die(2, "Q4 对账：只读复刻 COUNT 与产品 list_papers 数量不符（%d vs %d，pid=%s）⇒ 复刻的不是产品那条" % (n_sql, n_mem, pid[:8]))
print("Q4｜分子行编号落地：现读不可落（点了 404）=%d｜可落到某张卡（但那不是本轮给的）=%d｜挂不上项目＝够不着不判=%d｜"
      "对账抽样=%d 个项目逐值相等" % (len(dead), len(resolvable), len(unreachable), len(samp)), flush=True)
if NUM_W:
    print("Q4b｜例（前 5 行 id/pid前8/最大编号/现读篇数/本轮 paper_count）：%s"
          % [(str(i), str(p)[:8], n, c, pc) for i, p, n, c, pc in resolvable[:5] + dead[:5]], flush=True)

# ---- Q5 闸门对真文本的开火面 + 两颗牙 ------------------------------------------------------
FILL = [{"title": "占位标题甲", "year": 2020, "doi": "10.0/placeholder-a"},
        {"title": "占位标题乙", "year": 2021, "doi": "10.0/placeholder-b"},
        {"title": "占位标题丙", "year": 2022, "doi": "10.0/placeholder-c"}]
CTRL = "建议你先跑 3 组基线，每组 20 条样本，两周内出第一版结果。"
if _mentor.thin_citation(CTRL, FILL) is not True:
    die(2, "Q5 正对照：零角标句子配 3 篇论文，`thin_citation` 却不当缺引用 ⇒ 我调的不是那条函数")
if _mentor.thin_citation(CTRL, []) is not False:
    die(2, "Q5 反对照：papers 空时 `thin_citation` 竟然为真 ⇒ 「反问轮看不见」这条机制解释不成立，Q5 作废")
fired, keys_seen = 0, Counter()
for mid, pid, text, created, pc in NUM_W:
    v = _mentor.violations(text, papers=[], user_text="")
    on = [k for k, x in v.items() if x]
    if on:
        fired += 1
        keys_seen.update(on)
print("Q5｜分子行里闸门开过火的行数=%d/%d｜开过的键=%s（正/反对照两颗牙都咬住 ⇒ `no_citation` 那条在 papers 空时永不成立）"
      % (fired, len(NUM_W), dict(keys_seen)), flush=True)
_syn = [(1, "s-合成", "你说的方向我还没吃准，能补一句目标期刊吗[1]。", "2026-01-01T00:00:00", 0),
        (2, "s-合成", "先只看两点[1, 2]：样本量和基线。", "2026-01-01T00:00:00", 0)]
_syn_fire = sum(1 for i, p, t, c, pc in _syn if any(_mentor.violations(t, papers=[], user_text="").values()))
print("Q5b｜循环体自证（合成 2 行，不是产品读数）：宽尺编号=%s｜闸门开火行=%d/%d"
      % ([wide_nums(t) for _, _, t, _, _ in _syn], _syn_fire, len(_syn)), flush=True)

# ---- Q5c 差分牙：同一行「角标形态 vs 降级成裸数字」闸门输出是否逐键相同 ----------------------
# 这一格才是不靠猜的机制证明：不判键名像不像「引用类」，直接问产品函数**只换形态、不换内容**会不会变。
# 🔴 降级（demote）而不是删除：删除会把 `[1]` 里那个数字一起带走，`no_quantity` 因「数量 token 少一个」而翻，
#    第一版就因此把 8/36 误读成「闸门看得见角标」。这里逐行断言**数字多重集不变**。
DIGITS = re.compile(r"\d")
same, differ, digit_break = 0, [], []
for mid, pid, text, created, pc in NUM_W:
    dem = demote_marks(text)
    if sorted(DIGITS.findall(dem)) != sorted(DIGITS.findall(text)):
        digit_break.append(mid)
    v1 = _mentor.violations(text, papers=[], user_text="")
    v2 = _mentor.violations(dem, papers=[], user_text="")
    if v1 == v2:
        same += 1
    else:
        differ.append((mid, sorted(k for k in v1 if v1[k] != v2[k])))
if digit_break:
    die(2, "Q5c：降级把数字也动了（%s 行）⇒ 差分尺混进了内容差，这一格作废不读" % digit_break[:6])
CTRL2 = "建议你先跑 3 组基线，每组 20 条样本，两周内出第一版结果[1]。"
if demote_marks(CTRL2) != "建议你先跑 3 组基线，每组 20 条样本，两周内出第一版结果1。":
    die(2, "Q5c：`demote_marks` 没把对照句降级成裸数字（得 %r）⇒ 差分尺自身不可信" % demote_marks(CTRL2))
_ctrl_flip = (_mentor.violations(CTRL2, papers=FILL, user_text="")
              != _mentor.violations(demote_marks(CTRL2), papers=FILL, user_text=""))
if not _ctrl_flip:
    die(2, "Q5c：交付形状那侧「角标 vs 裸数字」闸门输出竟相同 ⇒ 差分尺没牙，Q5c 作废（不能读成盲区）")
print("Q5c｜差分实测（papers=[] 同产品反问轮、数字多重集逐行不变）：角标形态**逐键不影响**闸门输出的行=%d/%d｜"
      "会变的行=%s" % (same, len(NUM_W), differ), flush=True)
print("Q5c｜反向牙（同一把差分尺、papers 非空的交付形状）：把 `[1]` 降级成 `1` 会让闸门输出改变 ⇒ %s" % _ctrl_flip, flush=True)

# ---- Q6 时间集中度 -------------------------------------------------------------------------
day_n = Counter(str(c[3])[:10] for c in NUM_W)
day_d = Counter(str(c[3])[:10] for c in clarify)
top = day_n.most_common(1)
print("Q6｜分子行落在 %d 个日历日（clarify 总 %d 日）%s｜最大单日 %s"
      % (len(day_n), len(day_d), dict(day_n),
         ("%s 占 %d/%d" % (top[0][0], top[0][1], len(NUM_W))) if top else "无分子行"), flush=True)

# ---- Q9 原件未被碰（收尾再算一次） ----------------------------------------------------------
h1, t1 = sha_of(DB), os.stat(DB).st_mtime_ns
if (h1, t1) != (h0, t0):
    die(2, "Q9：原件 sha/mtime 变了（%s→%s）⇒ 名义只读名不副实，本轮所有读数作废" % (h0[:12], h1[:12]))
print("Q9｜原件跑后 sha=%s mtime_ns=%d 与跑前逐字相等 ⇒ 线上库未被碰" % (h1[:12], t1), flush=True)

RC = 0
if DEN < DENOM_FLOOR:
    RC = 3
print("判读：分母 clarify=%d｜宽尺分子=%d（率 %s）｜窄尺分子=%d｜差集（宽有窄无）=%d｜"
      "现读不可落=%d 可落但非本轮=%d 够不着=%d｜闸门开火行=%d/%d｜角标降级成裸数字后**逐键不变**的行=%d/%d（反向牙：交付形状会变=%s）｜"
      "前提（clarify 非零 paper_count）=%d"
      % (DEN, len(NUM_W), ("%.3f" % (len(NUM_W) / DEN)) if DEN else "未测（分母不足）",
         len(NUM_N), len(ids_w - ids_n), len(dead), len(resolvable), len(unreachable),
         fired, len(NUM_W), same, len(NUM_W), _ctrl_flip, PC_NONZERO), flush=True)
if len(NUM_W) < NUM_FLOOR:
    print("  注：分子 %d < %d ⇒ Q4/Q5/Q6 的子格只报计数，「这份分布不充当率」。" % (len(NUM_W), NUM_FLOOR), flush=True)
print("R285_RC=%d｜零产品代码、零模型调用（violations/thin_citation/list_papers 都是纯读或纯函数，一次外呼都没发）"
      % RC, flush=True)
sys.exit(RC)
