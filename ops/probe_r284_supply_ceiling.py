r"""轮 284 S1：线上「检索上限夹住命中分布」到底夹掉多少——供给侧字节体检＋轮级饱和率。

零模型调用、物理只读、只在容器里跑：`MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko
python 输出/scripts/run_cloud_probe.py <本文件绝对路径>`

跑前写死的判据（跑完不许改口径）：
  Q0 连库三件齐：`?mode=ro` ＋ `PRAGMA query_only=ON` ＋ 当场 `CREATE TABLE` 必须被拒 ⇒ 打印 `RO_SELFTEST=OK`。
     不过 ⇒ **RC=2，一条数都不出**（"名义只读"要能被出示，不是嘴上说）。
  Q1 线上库未被碰：取数**前**与**后**各对原件算一次 sha256 与 `st_mtime_ns` 并断言逐字相等；
     所有查询打在 `sqlite3.Connection.backup` 出来的 `/tmp/r284_copy.db` 上（`get_conn` 会开写连接并 executescript，
     所以绝不为了省事去调产品的读函数）。不等 ⇒ RC=2。
  Q2 上限**现读线上部署的那份源码**：在 `companion.conversation.dialogue_manager.__file__` 里用
     正则 `search_for_intent\(intent,\s*limit=(\d+)\)` 取 LIMIT，命中必须恰好 1 次；取不到或多处 ⇒ RC=2。
     🔴 不在本文件里抄一份常量（抄了就不会随产品变红）。
  Q3 主读数（轮级）：`role='assistant'` ∧ meta 里 `kind=='deliver'` ∧ `paper_count` 在场的行分四桶——
     `0` / `1..LIMIT-1` / `==LIMIT`（饱和＝被上限夹住）/ `>LIMIT`（异常，只申报不判）。
     饱和率 = ==LIMIT 桶 ÷ 分母（deliver 行数）。**分母 < 30 ⇒ RC=3**：计数照打，率不写、不充当读数。
     `kind=='clarify'` 与 kind 缺失/其它值 **各自独立成档**（反问轮本就不该带依据，混进分母会把正常行为算成缺口）。
  Q4 时间集中度（§0.13）：==LIMIT 那批按 `created_at` 落到最近几个 24h 窗口，与总窗口数一起报，不合成一句率。
  Q5 分辨力牙（同一份行集、同一把尺跑三次）：LIMIT:=0 ⇒ 必须"零个落 1..LIMIT-1 桶"且饱和桶=全部有依据行；
     LIMIT:=999 ⇒ 必须 `==LIMIT` 桶 = 0。两次读数与真值读成同一个数 ⇒ **RC=2，尺子没牙，分布作废**。
  Q6 供给侧字节体检（未决 54 的关键格）：
     ①现读并打印 `finalize_turn` 里给 `paper_count` 赋值那一行的 file:line 与原文；
     ②现读全库 assistant 行 `meta_json` 的**键并集**，按族判（`hit`/`total`/`found`/`matched`/`count`/`num`/`n_`，
       排除 `paper_count` 本身） ⇒ 打印「上限之外的命中数在库里没有字节」=〔实测〕；
       有 ⇒ 打印该键按 kind 分组的取值（Q6b，那才是 ②「改到库副本上只读量」的凭据）。
     🔴 **这一族必须按「产品会不会写这个 kind」分两桶**：本机干跑量到 `kind=search_done` 的行带着 `count`，
     而 `search_done` 在产品源码里根本不存在（现读：`grep -rn search_done companion`＝0 命中）⇒ 那是自造/陈旧流量。
     不分两桶就会把"我自己写进去的字节"读成"产品留了凭据"，替 ② 起一个不成立的底（轮 243「探针流量进自己分母」
     的同族，这次咬在**键**上而不是行上）。kind 取值集合也从同一份源码现读，不在仪器里抄。
  Q7 项目级对照（不与 Q3 合并）：`papers` 表按 `project_id` 计篇数，报「项目级累计篇数 > LIMIT」的行数——
     这一格证明上限只夹**单轮**，不夹项目累计 ⇒ Q6 的措辞要跟着收窄（读得到项目累计，读不到单轮上限外的命中数）。

   🔴 这一族的宽窄是**本机干跑咬出来的**：干读时 `kind=search_done`／`search_error` 的行带着 `count` 键，
     第一版族里没有 `count` ⇒ 差点把「有别的字节」写成「库里没有字节」（Q3b 也是干跑咬的：`kind=deliver` 6 行而带
     `paper_count` 的只有 5 行——两格必须分开打，否则"少一行"会被静默吞进分母）。

RC 语义：0＝Q3 分母够且 Q5 牙过、有可出示读数／2＝尺子或通道坏了（Q0/Q1/Q2/Q5 任一不过，读数作废）
        ／3＝分母不足（计数留档、不写率）。本仪器**不产出 RC=1**：它只量分布，不判产品对不对。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import os
import sqlite3
import sys
import tempfile
from collections import Counter, defaultdict
from datetime import datetime

DENOM_FLOOR = 30          # 跑前定死：deliver 行 < 30 ⇒ RC=3
COPY = os.path.join(tempfile.gettempdir(), "r284_copy.db")   # 容器里＝/tmp，本机＝系统临时目录（不写进任何仓）
SUPPLY_KEY_RE = re.compile(r"(hit|total|found|matched|count|num|n_)", re.I)  # 供给侧「命中数」可能的字节族


def die(rc, msg):
    print("🔴 " + msg + " ⇒ R284_RC=%d" % rc)
    sys.exit(rc)


def sha_of(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ---- Q2 上限从线上源码现读（先于任何取数，取不到就不出门） -------------------------------
try:
    sys.path.insert(0, "/app")
    import companion.db as _dbmod                      # noqa: E402
    import companion.conversation.dialogue_manager as _dm  # noqa: E402
except Exception as e:                                  # noqa: BLE001
    die(2, "认路哨兵：import 失败 %r ⇒ 测不了不是线上坏，不读任何结论" % (e,))
SRC = _dm.__file__
m = re.findall(r"search_for_intent\(intent,\s*limit=(\d+)\)", open(SRC, encoding="utf-8").read())
if len(m) != 1:
    die(2, "Q2：在 %s 里找 `search_for_intent(intent, limit=N)` 期望 1 处实得 %d 处 ⇒ 不猜上限" % (SRC, len(m)))
LIMIT = int(m[0])
src_text = open(SRC, encoding="utf-8").read()
# 🔴 kind 的写入点**不止一处**（:284 的 search_error 与 :422 的三元式）⇒ 只取一条赋值行就会把产品自己写的
#    kind 误分成"非产品"。这里按**全部命中**取，并把每个出处的行号打出来供核对。
pts = [(i + 1, ln.strip()) for i, ln in enumerate(src_text.splitlines()) if '"kind":' in ln]
PRODUCT_KINDS = set()
for _ln in [x[1] for x in pts]:
    PRODUCT_KINDS.update(re.findall(r'"kind":\s*"([a-z_]+)"', _ln))
    for a, b in re.findall(r'"kind":\s*"([a-z_]+)"\s*if[^}]*?else\s*"([a-z_]+)"', _ln):
        PRODUCT_KINDS.update((a, b))
if "deliver" not in PRODUCT_KINDS or not pts:
    die(2, "Q2b：产品 kind 现读失败（出处 %d 处、集合 %s）⇒ 两桶分不开，供给侧体检不作数" % (len(pts), sorted(PRODUCT_KINDS)))
print("Q2b｜产品写 kind 的出处=%s｜于是 kind 全集=%s" % ([(f, s[:56]) for f, s in pts], sorted(PRODUCT_KINDS)), flush=True)
DB = str(_dbmod.DB_PATH)
if not os.path.exists(DB):
    die(2, "Q2：库路径 %s 不在场 ⇒ 够不着，不是线上没有数据" % DB)
print("Q2｜上限现读＝%d（出处 %s，正则命中恰好 1 次）" % (LIMIT, SRC), flush=True)

# ---- Q0 物理只读三件齐 -------------------------------------------------------------------
try:
    src_conn = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
except sqlite3.Error as e:
    die(2, "Q0：只读连接连不上 %r ⇒ 不退回写连接" % (e,))
src_conn.execute("PRAGMA query_only=ON")
try:
    src_conn.execute("CREATE TABLE _r284_ro_guard(x)")
    src_conn.rollback()
    die(2, "Q0：写居然成功了 ⇒ 这台不是只读，不读任何结论")
except sqlite3.OperationalError:
    print("Q0｜RO_SELFTEST=OK｜mode=ro＋query_only＋SQLite 当场拒写 ⇒ 物理只读｜DB=" + DB, flush=True)

# ---- Q1 backup 到副本，跑前后各对原件算一次指纹 -------------------------------------------
h0, t0 = sha_of(DB), os.stat(DB).st_mtime_ns
dst = sqlite3.connect(COPY)
src_conn.backup(dst)
dst.close()
src_conn.close()
print("Q1｜副本已建 %s（%d 字节）｜原件跑前 sha=%s mtime_ns=%d"
      % (COPY, os.path.getsize(COPY), h0[:12], t0), flush=True)

# ---- 取数（全打在副本上） ----------------------------------------------------------------
db = sqlite3.connect(COPY)
cols = [r[1] for r in db.execute("PRAGMA table_info(messages)")]
need = {"id", "role", "meta_json", "created_at"}
if not need.issubset(cols):
    die(2, "Q1：messages 列名现读缺 %s（实得 %s）⇒ 别按记忆猜列名" % (sorted(need - set(cols)), cols))
rows = db.execute("SELECT id, role, meta_json, created_at FROM messages").fetchall()
delivered = []      # (paper_count, created_at)
kinds = Counter()
keys = set()
bad_meta = 0
supply_seen = {}
deliver_no_pc = []
deliver_total = 0
for mid, role, meta, created in rows:
    if role != "assistant":
        continue
    try:
        d = json.loads(meta or "{}")
    except Exception:                                  # noqa: BLE001
        bad_meta += 1
        continue
    if not isinstance(d, dict):
        bad_meta += 1
        continue
    keys.update(d.keys())
    k = d.get("kind")
    kinds[str(k)] += 1
    if k == "deliver":
        deliver_total += 1
        if "paper_count" not in d:
            deliver_no_pc.append((mid, sorted(d.keys())))
    for key in sorted(d):
        if key != "paper_count" and SUPPLY_KEY_RE.search(key):
            bucket2 = ("产品" if str(k) in PRODUCT_KINDS else "非产品") + "/" + str(k) + "/" + key
            supply_seen.setdefault(bucket2, []).append(d[key])
    if k == "deliver" and "paper_count" in d:
        pc = d["paper_count"]
        if isinstance(pc, bool) or not isinstance(pc, int):
            die(2, "Q3：paper_count 不是整数（%r）⇒ 桶边沿没法派生，不猜" % (pc,))
        delivered.append((pc, created))
print("Q3｜assistant 行 kind 分布=%s｜meta 解析失败=%d（只申报不判）" % (dict(kinds), bad_meta), flush=True)
print("Q3b｜kind=deliver 的行=%d，其中带 paper_count 的=%d，缺这个键的=%d（样例 %s）"
      % (deliver_total, len(delivered), len(deliver_no_pc), deliver_no_pc[:3]), flush=True)
unknown = sorted({k for k in kinds if k not in PRODUCT_KINDS and k != "None"})
print("Q3c｜库里出现但**产品源码不写**的 kind=%s（各自行数 %s）⇒ 这一桶申报为自造/陈旧流量，不参与任何判定"
      % (unknown, {u: kinds[u] for u in unknown}), flush=True)
print("Q6b｜供给侧候选键（族含 count/num/hit/total/found/matched，已排除 paper_count）按 kind/键 分组（条数, 取值样本）：%s"
      % {kk: (len(vv), sorted({str(x) for x in vv})[:6]) for kk, vv in sorted(supply_seen.items())},
      flush=True)

# ---- Q5 分辨力牙：桶函数必须随上限移动 ----------------------------------------------------
def bucket(pc, cap):
    if pc == 0:
        return "zero"
    if pc < cap:
        return "under"
    if pc == cap:
        return "sat"
    return "over"


def tally(cap):
    c = Counter(bucket(pc, cap) for pc, _ in delivered)
    return c


N = len(delivered)
if N != deliver_total - len(deliver_no_pc):
    die(2, "交叉断言：带 paper_count 的 deliver 行 %d != deliver 总行 %d 减缺键 %d ⇒ 取数与分桶不是同一行集"
            % (N, deliver_total, len(deliver_no_pc)))
REAL = tally(LIMIT)
A0 = tally(0)
A9 = tally(10 ** 9)
if N == 0:
    die(2, "Q5：deliver 行为 0 ⇒ 牙无从可咬，"
            "这条路线当场判够不着（不是「产品没有饱和」）")
if A0["under"] != 0 or A0["sat"] + A0["over"] != sum(1 for pc, _ in delivered if pc > 0):
    die(2, "Q5：LIMIT=0 那枚牙没过（%s）⇒ 尺子形状不对" % dict(A0))
if A9["sat"] != 0 or A9["over"] != 0 or A9["under"] + A9["zero"] != N:
    die(2, "Q5：LIMIT=1e9 那枚牙没过（%s）⇒ 尺子没牙，分布作废" % dict(A9))
print("Q5｜牙过：LIMIT=0 ⇒ %s／LIMIT=1e9 ⇒ %s（同一行集 N=%d）" % (dict(A0), dict(A9), N), flush=True)

# ---- Q3 主读数 ----------------------------------------------------------------------------
SAT, OVER = REAL["sat"], REAL["over"]
print("Q3｜轮级四桶（deliver，N=%d）：zero=%d under=%d sat(==%d)=%d over=%d"
      % (N, REAL["zero"], REAL["under"], LIMIT, SAT, OVER), flush=True)

# ---- Q4 时间集中度 -----------------------------------------------------------------------
def parse(ts):
    try:
        return datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    except Exception:                                  # noqa: BLE001
        return None


byday = defaultdict(lambda: [0, 0])
unparsed = 0
for pc, created in delivered:
    t = parse(created)
    if t is None:
        unparsed += 1
        continue
    d = t.date().isoformat()
    byday[d][1] += 1
    if bucket(pc, LIMIT) == "sat":
        byday[d][0] += 1
days = sorted(byday)
sat_days = [d for d in days if byday[d][0] > 0]
last3 = days[-3:]
sat_last3 = sum(byday[d][0] for d in last3)
print("Q4｜饱和行分布：%d 个日历日里有饱和（总 %d 日），最近 3 日占 %d/%d 颗饱和；时间戳解析不了=%d"
      % (len(sat_days), len(days), sat_last3, SAT, unparsed), flush=True)
print("Q4｜逐日（近 8 日）：%s" % {d: tuple(byday[d]) for d in days[-8:]}, flush=True)

# ---- Q6 供给侧字节体检 -------------------------------------------------------------------
dmt = open(SRC, encoding="utf-8").read().splitlines()
lines = [(i + 1, ln.strip()) for i, ln in enumerate(dmt) if "paper_count" in ln]
other_all = sorted(k for k in keys if k != "paper_count" and SUPPLY_KEY_RE.search(k))
other = sorted({b.split("/")[-1] for b in supply_seen if b.startswith("产品/")})
nonprod = sorted({b.split("/")[-1] for b in supply_seen if b.startswith("非产品/")})
print("Q6｜paper_count 的出厂处（现读 %s）：%s" % (SRC, lines[:3]), flush=True)
print("Q6｜全库 assistant meta 键并集=%s" % sorted(keys), flush=True)
note = "" if not nonprod else "（非产品 kind 那桶出现过 %s＝自造/陈旧流量，不作数）" % nonprod
verdict = "有字节，②「只读量命中分布」在库里可行" if other else "产品写的字节里没有「上限之外的命中数」〔实测〕" + note
print("Q6｜族词键三列：全库并集=%s｜产品 kind 行=%s｜非产品 kind 行=%s ⇒ %s"
      % (other_all, other, nonprod, verdict), flush=True)

# ---- Q7 项目级对照 -----------------------------------------------------------------------
pcols = [r[1] for r in db.execute("PRAGMA table_info(papers)")]
if not {"project_id"}.issubset(pcols):
    print("Q7｜papers 列名现读=%s 没有 project_id ⇒ 这一格申报「够不着」，不判" % pcols, flush=True)
    proj_over = None
else:
    counts = [c for (c,) in db.execute(
        "SELECT COUNT(*) FROM papers GROUP BY project_id")]
    proj_over = sum(1 for c in counts if c > LIMIT)
    print("Q7｜项目级累计篇数：%d 个项目｜>上限(%d) 的=%d｜最大=%s"
          % (len(counts), LIMIT, proj_over, max(counts) if counts else "无"), flush=True)

h1, t1 = sha_of(DB), os.stat(DB).st_mtime_ns
if (h1, t1) != (h0, t0):
    die(2, "Q1：原件指纹前后不等（%s→%s）⇒ 「只读」名不副实，本轮所有读数作废" % (h0[:12], h1[:12]))
print("Q1｜原件跑后 sha=%s mtime_ns=%d 与跑前逐字相等 ⇒ 线上库未被改动" % (h1[:12], t1), flush=True)
db.close()
try:
    os.unlink(COPY)
except OSError:
    print("申报：副本 %s 没删掉（容器 /tmp 里的临时件，不影响读数）" % COPY, flush=True)

if N < DENOM_FLOOR:
    print("判读：deliver 行 N=%d < 地板 %d ⇒ 分母不足，上面这些计数**不充当率**（未测）" % (N, DENOM_FLOOR),
          flush=True)
    print("R284_RC=3")
    sys.exit(3)
print("判读：饱和率=%d/%d=%.3f｜upper 桶=%d｜异常桶=%d（只申报）｜Q6 别的命中键=%s"
      % (SAT, N, SAT / N, REAL["under"], OVER, other), flush=True)
print("R284_RC=0")
sys.exit(0)
