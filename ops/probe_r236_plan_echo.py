"""轮 236 §4.1：现网正文里「计划复读」的占比，与"学生这轮是否点了形状"交叉（只读、零模型调用）。

为什么要量这一条（代码读到的对冲，file:line）：
  · `mentor.build_prompt` 在 `companion/conversation/mentor.py:327` **无条件**贴上 `plan_block(plan)`，
    而 `plan_block`（:677）的第一行写着
    「【本轮已规划好的动作清单，正文必须逐条写全，不得增删、不得只挑一半】」；
  · 同一文件的 `violations()`（:1070）却因为 `shape = shape_requested(user_text)` 让
    `no_substance`/`no_quantity`/`plan_dropped` 三条「要更多东西」的闸门让位（轮 215 的决定），
    而 `over_shape`（:1041）在学生说「一句话／不要展开」时要求 ≤2 句且不得有清单。
  ⇒ 学生点名形状的那一轮，提示词在要求"逐条写全"，闸门在要求"只给一句"。轮 235 四个屏面红样本里
    三个（s3/s4/s7）正文正是这份计划的字段复读（做的是／用的是／量是／完成判据）。

判据（跑前写死）：
  E1 复读尺：四个计划字段（做 / 用 / 量 / 完成判据）在同一条正文里各记一次（别名都归到同一字段），
     **命中 ≥3 个字段**才算复读。界取 3 而不是 4：`plan_block` 只在字段非空时才输出那一行。
  E2 尺子自证四条（必须全过，否则分布作废）：
     (a) 正对照＝用产品自己的 `mentor.plan_block()` 现造一份三动作计划块 ⇒ 必须判"复读"
         （同时证明这把尺量的就是产品自己那串标签，不是我编的形状）；
     (b) 负对照＝一句正常导师回答 ⇒ 必须不判；
     (c) 边界＝只出现「完成判据：」一个字段 ⇒ 必须不判（这条挡"界写松了"）。
     (d) 形态对照＝把块里的标签改成线上真出现过的加粗残留「用**：」「量**：」⇒ 必须仍判复读。
         （第一版尺子就是缺这条：r235 样本3/4 屏上明摆着是计划复读，字面匹配却漏了。）
  E3 交叉：每条正文配"该会话最后一条学生消息"，用产品函数 `mentor.shape_requested()` 判这轮有没有点形状。
  E4 逐条打印 (mid, pid, created_at, 字段数, 是否形状轮, 开头 46 字) ⇒ 可与轮 235 的 pid 对表。
  E5 连库方式（轮 280 S1 加，未决 48）：内层必须**物理只读**三件齐——`?mode=ro` ＋ `PRAGMA query_only=ON`
     ＋当场 `CREATE TABLE` 必须被 SQLite 拒（打印 `RO_SELFTEST=OK`）。写居然成功 ⇒ 这台不是只读 ⇒ 内层 RC=2、
     不读任何结论。🔴 改前这里是产品 `dm._conn()`（每次连库还跑一遍建表脚本）＝在生产库上开写连接；
     库路径也从产品常量 `companion.db.DB_PATH` 现读，不写死。

退出码：
  RC=0 自证三条全过 且 取到 ≥20 行 ⇒ 这份占比充当读数
  RC=2 自证不过 或 够不着（取不到行/异常/只读护栏没成立）⇒ 分布作废，不读成"没有复读"
  RC=3 取到行数 <20 ⇒ 样本不足，这份分布不充当读数（既不读成"没问题"也不读成"有问题"）
用法：`PYTHONUTF8=1 /d/anaconda/python -u 输出/scripts/probe_r236_plan_echo.py [--tag r280] [--n 80]`
     🔴 `--tag` 同时换日志名与容器内/本机内层副本名（默认 `r236`＝复现轮 236 那一跑；
     复跑**不许**把上一轮的读数文件冲掉）。
"""
import json
import sys
from pathlib import Path

import paramiko

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_blind_eval import HOST, password

_A = sys.argv[1:]
_BAD = [x for i, x in enumerate(_A)
        if x not in ("--tag", "--n") and (i == 0 or _A[i - 1] not in ("--tag", "--n"))]
if _BAD:
    print("🔴 未知参数 %s（只认 --tag/--n）⇒ 不猜，RC=2" % _BAD)
    sys.exit(2)
TAG = _A[_A.index("--tag") + 1] if "--tag" in _A else "r236"
N = int(_A[_A.index("--n") + 1]) if "--n" in _A else 80
OUT = Path("E:/AIC智能体迁移包/输出/_logs/%s_plan_echo.log" % TAG)

INNER = r'''
import json, sqlite3
from companion import db as _dbmod
from companion.conversation import mentor

FIELDS = {"做": ("做的是：", "做："), "用": ("用的是：", "用："),
          "量": ("量是：", "量："), "判": ("完成判据：",)}


def fields_hit(text):
    # 🔴 必须先剥掉 markdown 加粗星号再匹配：线上实测到模型把标签写成「用**：」「量**：」
    #    （r235 样本3/4 屏上明摆着是计划复读，字面匹配却漏了 ⇒ 尺子比呈现面窄，同族坑）
    t = (text or "").replace("*", "")
    return [k for k, aliases in FIELDS.items() if any(a in t for a in aliases)]


def echo(text):
    return len(fields_hit(text)) >= 3


plan = {"actions": [{"do": "跑一遍基线", "with": "12k 条 URL", "dose": "1 次", "check": "AUC≥0.9"},
                    {"do": "对照公开数据集", "with": "3 张数据集", "dose": "2 周", "check": "同一口径对比表"},
                    {"do": "写实验记录", "with": "模板", "dose": "1 天", "check": "可复现"}]}
block = mentor.plan_block(plan)
bold = block.replace("｜用：", "｜用**：").replace("｜量：", "｜量**：")   # r235 样本3 的真实形态
good = "图神经网络在异常检测里最常用的公开数据集是 KDD Cup 99。"
one = "这一步的完成判据：你能独立复述一遍。"
selfcheck = {"plan_block 判复读": echo(block), "正常回答不判": (not echo(good)),
             "单字段不判": (not echo(one)), "加粗残留形态仍判复读": echo(bold)}

# 🔴 轮 280 S1（未决 48）：这里原来用的是产品那个「会开写连接、每次连库还跑一遍建表脚本」的取数函数，
#    而这段 SQL 只有 SELECT ⇒ 等于在生产库上开写连接。三件一起改物理只读，形状逐字派生自
#    现役模板 probe_r234_table_share.py:26-39；只读连不上就退出，绝不「顺手」退回写连接。
#    🔴 这段注释里**不许出现那个函数的名字**：内层程序整体是一枚字符串常量，分档尺（probe_r274 的
#       code_haystack）把非 docstring 字符串常量一律当代码 ⇒ 注释里的函数名会被算成写连接信号（轮 280 实测）。
conn = sqlite3.connect("file:" + str(_dbmod.DB_PATH).replace("\\", "/") + "?mode=ro", uri=True)
conn.execute("PRAGMA query_only=ON")
try:
    conn.execute("CREATE TABLE _r280_ro_guard(x)")
    print("RO_SELFTEST=FAIL（写居然成功了 ⇒ 这台不是只读，不读任何结论）")
    raise SystemExit(2)
except sqlite3.OperationalError:
    print("RO_SELFTEST=OK｜mode=ro＋query_only＋SQLite 当场拒写 ⇒ 物理只读｜DB=" + str(_dbmod.DB_PATH))
rows = conn.execute(
    "SELECT m.id, c.project_id, m.created_at, m.content, "
    "(SELECT m2.content FROM messages m2 WHERE m2.conversation_id=c.id AND m2.role='user' "
    " ORDER BY m2.id DESC LIMIT 1) "
    "FROM messages m JOIN conversations c ON c.id=m.conversation_id "
    "WHERE m.role='assistant' ORDER BY m.id DESC LIMIT 80", ()).fetchall()
out = []
for mid, pid, created, body, ut in rows:
    ut = ut or ""
    out.append({"mid": mid, "pid": (pid or "")[:8], "at": created,
                "n": len(fields_hit(body)), "echo": bool(echo(body)),
                "shape": bool(mentor.shape_requested(ut)), "head": (body or "")[:46]})
print("PROBE_JSON=" + json.dumps({"selfcheck": selfcheck, "rows": out}))
'''


def main() -> int:
    local = Path("E:/AIC智能体迁移包/输出/_scratch/%s_inner_plan_echo.py" % TAG)
    local.write_text(INNER.replace("LIMIT 80", f"LIMIT {N}"), encoding="utf-8")
    try:
        compile(INNER.replace("LIMIT 80", f"LIMIT {N}"), "<inner %s>" % TAG, "exec")
    except SyntaxError as ex:
        # 🔴 内层是字符串，外层 py_compile 看不见它的语法错——不先本地 compile，语法错要到容器里才炸且零读数
        print("🔴 内层脚本语法不过 ⇒ RC=2（没送上线）：%s" % ex)
        return 2
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=30)

    def sh(cmd, timeout=300):
        _i, o, e = c.exec_command(cmd, timeout=timeout)
        return o.read().decode("utf-8", "replace"), e.read().decode("utf-8", "replace")

    ps, _ = sh("docker ps --format '{{.Names}}|{{.Ports}}'")
    cname = next((ln.split("|")[0] for ln in ps.splitlines() if "8041" in ln), "")
    if not cname:
        print("🔴 没找到监听 8041 的容器 ⇒ RC=2（够不着，不判产品）")
        return 2
    print(f"容器（按端口 8041 现认，不猜名字）：{cname}")
    sftp = c.open_sftp()
    sftp.put(str(local), "/tmp/%s_inner_plan_echo.py" % TAG)
    sftp.close()
    o, e = sh(f"docker cp /tmp/{TAG}_inner_plan_echo.py {cname}:/tmp/{TAG}_inner_plan_echo.py && "
              f"docker exec {cname} python /tmp/{TAG}_inner_plan_echo.py; echo RC=$?")
    OUT.write_text(o + ("\n[stderr]\n" + e if e.strip() else ""), encoding="utf-8")
    line = next((ln for ln in o.splitlines() if ln.startswith("PROBE_JSON=")), "")
    if not line:
        print(f"🔴 探针没出读数 ⇒ RC=2\n{o[-400:]}\n{e[-300:]}")
        return 2
    d = json.loads(line[len("PROBE_JSON="):])
    sc, rows = d["selfcheck"], d["rows"]
    print(f"E2 尺子自证：{sc}")
    if not all(sc.values()):
        print("判读：自证不过 ⇒ 分布作废 ⇒ RC=2")
        return 2
    if len(rows) < 20:
        print(f"判读：只取到 {len(rows)} 行（<20）⇒ 这份分布不充当读数 ⇒ RC=3")
        return 3

    n_echo = sum(1 for r in rows if r["echo"])
    shape_rows = [r for r in rows if r["shape"]]
    n_shape_echo = sum(1 for r in shape_rows if r["echo"])
    print(f"取回 {len(rows)} 行助手正文｜复读（≥3 字段）{n_echo} 行＝{n_echo / len(rows):.2f}")
    print(f"其中学生点了形状的那批：{len(shape_rows)} 行，复读 {n_shape_echo} 行"
          f"＝{(n_shape_echo / len(shape_rows)):.2f}" if shape_rows else "形状轮 0 行")
    print("逐条（只列复读的，含 mid/pid/字段数/是否形状轮）：")
    for r in [x for x in rows if x["echo"]][:20]:
        print(f"  mid={r['mid']} pid={r['pid']} at={r['at']} 字段={r['n']} 形状轮={r['shape']} 开头={r['head']!r}")
    print(f"判读：自证过、样本 {len(rows)} 行 ⇒ 这份占比充当读数 ⇒ RC=0")
    return 0


sys.exit(main())
