"""轮 234 Step 1：把「屏面样本 5 那一轮 = pid=8c98ab5a」这条归因键复核成实测（零模型调用、只读）。

用法（位置参数，全 ASCII ⇒ 命令行安全）：
  python 输出/scripts/probe_r234_attrib_key.py [批次标记 r234|r233] [目标样本号] [期望 pid 或 -] [内容键前缀 或 -]
  默认 r234 5 8c98ab5a "| 公开数据集名称 |"；`-` 表示该键跳过（跳过时判据只剩窗口对齐 + gate_fires，
  判读行会照实写明少了哪把尺）。

轮 234 笔记第 2 节原来的键是三件一起推的（长度 239≈240 + 时间戳顺序 + 其余 7 行都 68—81 字）。
本探针换成两把会开火的硬尺：
  K1 内容键：库里的正文以 markdown 表格头「| 公开数据集名称 |」开头 ⇒ **恰好 1 行**（0 行或多行 = 键无效）
  K2 该行的 project_id == 笔记所写 8c98ab5a
  K3 该行 created_at 落在屏面样本 5 的窗口内（窗口由 `输出/_logs/r234_s*_live.log` 的 mtime 现场派生，
     上一条完成时刻 → 本条完成时刻，本地 +08 换 UTC）
  K4 该 project 的 intent.gate_fires：rounds == mentor.REPAIR_ROUNDS 且 by_rule.over_shape == rounds
     ⇒ 「开火到重采样上限仍不收敛」（未决 23 型），而不是轮 232 那种判据盲区
另发一条批级自检：8 个窗口里助手正文行的命中数必须各 ==1（不足则整批对齐不成立，按 K 失败处理）。

退出码（跑前写死）：
  RC=0  所有未跳过的键全成立 ⇒ 「实测归因」可以写
  RC=3  够得着库里但任一键不成立 ⇒ 措辞收到「高度可能」，不许写成实测
  RC=2  仪器够不着（没取到行 / 时间戳解析不了 / 窗口派生失败）⇒ 不判产品
"""
import datetime as dt
import glob
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

TAG = (sys.argv[1] if len(sys.argv) > 1 else "r234").strip()
TARGET = int(sys.argv[2] if len(sys.argv) > 2 else 5)
NOTE_PID = (sys.argv[3] if len(sys.argv) > 3 else "8c98ab5a").strip()
TABLE_HEAD = (sys.argv[4] if len(sys.argv) > 4 else "| 公开数据集名称 |").strip()
REPAIR_ROUNDS = 2                      # 现读 companion/conversation/mentor.py:990
GLOB = f"E:/AIC智能体迁移包/输出/_logs/{TAG}_s*_live.log"
OUT = Path(f"E:/AIC智能体迁移包/输出/_logs/{TAG}_attrib_key.log")

INNER = r'''
import json, sqlite3
from companion import db as _dbmod
# 轮 276 S2（未决 48）：连库方式换成物理只读，三件一起——mode=ro＋query_only＋当场验一次「写被拒」。
# 只读打不开就 RC=2，绝不「顺手」退回写连接；写居然成功 ⇒ 这台不是只读，读数作废。
conn = sqlite3.connect("file:" + str(_dbmod.DB_PATH).replace("\\", "/") + "?mode=ro", uri=True)
conn.execute("PRAGMA query_only=ON")
try:
    conn.execute("CREATE TABLE _r276_ro_guard(x)")
    print("RO_SELFTEST=FAIL（写居然成功了 ⇒ 这台不是只读，不读任何结论）")
    raise SystemExit(2)
except sqlite3.OperationalError:
    print("RO_SELFTEST=OK｜mode=ro＋query_only＋SQLite 当场拒写 ⇒ 物理只读｜DB=" + str(_dbmod.DB_PATH))
msg = conn.execute(
    "SELECT c.project_id, m.id, m.created_at, length(m.content), substr(m.content,1,40) "
    "FROM messages m JOIN conversations c ON c.id = m.conversation_id "
    "WHERE m.role='assistant' ORDER BY m.id DESC LIMIT 40").fetchall()
rows = conn.execute(
    "SELECT project_id, updated_at, intent_json FROM research_intents "
    "ORDER BY updated_at DESC LIMIT 20").fetchall()
intents = []
for pid, upd, raw in rows:
    try:
        d = json.loads(raw or "{}")
    except Exception:
        continue
    extra = d.get("extra") if isinstance(d.get("extra"), dict) else d
    intents.append({"pid": (pid or "")[:8], "upd": upd, "gf": extra.get("gate_fires")})
print("PROBE_JSON=" + json.dumps({
    "msgs": [[(p or "")[:8], i, c, n, t] for p, i, c, n, t in msg],
    "intents": intents}))
'''


def windows():
    """由逐样本日志 mtime 现场派生每个样本的窗口（UTC ISO），不抄任何文档里的数。"""
    pairs = []
    for p in sorted(glob.glob(GLOB), key=lambda x: int(re.search(r"_s(\d+)_", x).group(1))):
        i = int(re.search(r"_s(\d+)_", p).group(1))
        pairs.append((i, dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc)
                      .replace(tzinfo=None)))
    out = {}
    for k, (i, end) in enumerate(pairs):
        start = pairs[k - 1][1] if k else end - dt.timedelta(seconds=90)
        out[i] = (start.isoformat(timespec="seconds") + "+00:00",
                  end.isoformat(timespec="seconds") + "+00:00")
    return out


def main() -> int:
    wins = windows()
    if len(wins) < 8:
        print(f"🔴 逐样本日志只找到 {len(wins)} 份，窗口派生不完整 ⇒ RC=2（仪器前提不足）")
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
    print(f"容器（按端口 8041 现认）：{cname}")
    inner = Path(f"E:/AIC智能体迁移包/输出/_scratch/{TAG}_inner_attrib_key.py")
    inner.write_text(INNER, encoding="utf-8")
    sftp = c.open_sftp()
    sftp.put(str(inner), f"/tmp/{TAG}_inner_attrib.py")
    sftp.close()
    o, e = sh(f"docker cp /tmp/{TAG}_inner_attrib.py {cname}:/tmp/{TAG}_inner_attrib.py && "
              f"docker exec {cname} python /tmp/{TAG}_inner_attrib.py; echo RC=$?")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("windows=" + json.dumps(wins, ensure_ascii=True) + "\n"
                   + o + ("\n[stderr]\n" + e if e.strip() else ""), encoding="utf-8")
    line = next((ln for ln in o.splitlines() if ln.startswith("PROBE_JSON=")), "")
    if not line:
        print(f"🔴 探针没出读数 ⇒ RC=2\n{o[-400:]}\n{e[-300:]}")
        return 2
    d = json.loads(line[len("PROBE_JSON="):])
    msgs, intents = d["msgs"], {i["pid"]: i for i in d["intents"]}
    print(f"库里助手正文取回 {len(msgs)} 行，intent 台账取回 {len(intents)} 行")

    def parse(ts):
        """归一到 naive UTC：库里带 +00:00 就剥掉，裸时间按 UTC 读（intents.updated_at 实测就是 +00:00）。"""
        try:
            t = dt.datetime.fromisoformat((ts or "").replace("Z", "+00:00"))
        except Exception:
            return None
        return (t.astimezone(dt.timezone.utc).replace(tzinfo=None)
                if t.tzinfo else t)

    # 批级自检：每个窗口恰好命中 1 行助手正文
    bad, hits_by_i = [], {}
    for i in sorted(wins):
        lo, hi = parse(wins[i][0]), parse(wins[i][1])
        if not lo or not hi:
            print("🔴 时间戳解析失败 ⇒ RC=2")
            return 2
        hit = [m for m in msgs if lo < parse(m[2] or "") <= hi]
        hits_by_i[i] = hit
        for m in hit:
            print(f"  样本{i} 窗口 {wins[i][0][11:]}–{wins[i][1][11:]} ⇒ pid={m[0]} mid={m[1]} "
                  f"字数={m[3]} 开头={m[4]!r}")
        if len(hit) != 1:
            bad.append(f"样本{i} 命中 {len(hit)} 行")
    if bad:
        print("🔴 批级对齐自检不过（窗口≠1 行）：" + "；".join(bad) + " ⇒ RC=3（对齐不成立）")
        return 3
    if len(hits_by_i[TARGET]) != 1:
        print(f"判读：目标样本{TARGET} 没有唯一行 ⇒ RC=3")
        return 3
    row = hits_by_i[TARGET][0]
    keys = ["K3 窗口对齐"]
    k3 = True
    if TABLE_HEAD != "-":
        k1 = [m for m in msgs if (m[4] or "").startswith(TABLE_HEAD)]
        print(f"K1 内容键「{TABLE_HEAD}」开头：{len(k1)} 行 " +
              ("⇒ 键无效（须恰好 1 行）" if len(k1) != 1 else "⇒ 唯一"))
        if len(k1) != 1:
            print("判读：RC=3 内容键不唯一/取不到 ⇒ 归因措辞收到「高度可能」")
            return 3
        if k1[0][1] != row[1]:
            print("判读：K1 命中的行与目标窗口的行不是同一行 ⇒ RC=3")
            return 3
        keys.append("K1 内容键")
    k2 = True
    if NOTE_PID != "-":
        k2 = row[0] == NOTE_PID
        print(f"K2 pid=={NOTE_PID} ：{k2}（实读 {row[0]}）")
        keys.append("K2 pid")
    lo, hi = parse(wins[TARGET][0]), parse(wins[TARGET][1])
    k3 = bool(lo and hi and lo < parse(row[2]) <= hi)
    gf = (intents.get(row[0]) or {}).get("gf") or {}
    byr = gf.get("by_rule") or {}
    k4 = gf.get("rounds") == REPAIR_ROUNDS and byr.get("over_shape") == REPAIR_ROUNDS
    print(f"K3 created_at={row[2]} 落在样本{TARGET} 窗口 {wins[TARGET][0]}–{wins[TARGET][1]} ：{k3}")
    print(f"K4 gate_fires={json.dumps(gf, ensure_ascii=False)[:160]} rounds=={REPAIR_ROUNDS}"
          f" 且 over_shape==rounds ：{k4}")
    print(f"本批用到的键：{'+'.join(keys)}+K4（跳过的键已在上面注明）")
    if k2 and k3 and k4:
        print(f"判读：{'/'.join(keys)}/K4 全成立 ⇒ 样本{TARGET} 那一轮 = pid={row[0]}，"
              "且 over_shape 开火顶到重采样上限仍未收敛（未决 23 型）⇒ 实测归因可以写 ⇒ RC=0")
        return 0
    print("判读：至少一键不成立 ⇒ RC=3，落档措辞收到「高度可能」，不写成实测归因")
    return 3


if __name__ == "__main__":
    sys.exit(main())
