"""轮 235：库里那一版交付正文，用产品自己的闸门尺去量会不会判红（只读、零模型调用）。

为什么要这一条：r235 四个屏面红样本分两型（`probe_r234_attrib_key.py` 的 K4 实测）——
样本7/8 是 `over_shape == rounds == 2`（顶到重采样上限仍不收敛，未决 23 型），
样本3/4 是 `rounds == 2 但 over_shape 只 1 次`。后者已由本地实测证明
「预算耗尽时交付的那一版从没被 `repair` 量过」（`probe_r235_final_check_gap.py` GAP_RC=0），
但还剩一个必须分清的可能：**就算补上这一次量尺，闸门自己的形态尺也判不红**（那就是判据盲区，
不是漏量）。这两种成因的修法不同，所以必须分开量。

做法：容器里 SELECT 本轮 8 个样本各自的助手正文（pid 由窗口对齐实测得到，见
`输出/_logs/r235_s*_attrib_key.log`），现场调用产品函数 `mentor.over_shape(库里正文, 同一会话的学生原话)`，
红样本与绿样本一起取（绿样本充当正向对照，证明这把尺不是一律判红）。

判据（跑前写死）：
  D1 四个红样本（s3/s4/s7/s8）的库里正文 ⇒ `over_shape` 必须全 True。
  D2 四个绿样本（s1/s2/s5/s6）的库里正文 ⇒ `over_shape` 必须全 False（对照有分辨力）。
  D3 每条都要求 `shape_requested(学生原话)` 为 True ⇒ 学生这轮确实点了形状，否则该行不成立也不判。
退出码：
  RC=0  D1+D2 同时成立 ⇒ 「交付版补一次量尺就会判红」是实测；成因是漏量，不是尺子瞎。
  RC=3  D1 里出现 False ⇒ 闸门尺对交付版仍判不出 ⇒ 盲区仍在，修法要同时动判据（不能只补量尺）。
  RC=2  够不着（任一行取不到 / 异常 / D2 或 D3 不成立）⇒ 仪器问题，不读成产品结论。
"""
import json
import sys
from pathlib import Path

import paramiko

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_blind_eval import HOST, password

RED = {"3": "3ea1a60d", "4": "36cbc1d6", "7": "2b745010", "8": "58d3236d"}
GREEN = {"1": "a7fc876f", "2": "b7be16ed", "5": "8958c03a", "6": "30fcc699"}
OUT = Path("E:/AIC智能体迁移包/输出/_logs/r235_delivered_vs_gate.log")

INNER = r'''
import json, sqlite3
from companion import db as _dbmod
from companion.conversation import mentor

PIDS = %PIDS%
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
rows = []
for label, pref in PIDS:
    r = conn.execute(
        "SELECT c.project_id, m.id, length(m.content), substr(m.content,1,60), "
        "(SELECT m2.content FROM messages m2 WHERE m2.conversation_id=c.id AND m2.role='user' "
        " ORDER BY m2.id DESC LIMIT 1) "
        "FROM messages m JOIN conversations c ON c.id=m.conversation_id "
        "WHERE c.project_id LIKE ? AND m.role='assistant' ORDER BY m.id DESC LIMIT 1",
        (pref + "%",)).fetchone()
    if not r:
        rows.append({"label": label, "pid": pref, "missing": True})
        continue
    pid, mid, n, head, ut = r
    ut = ut or ""
    full = conn.execute("SELECT content FROM messages WHERE id=?", (mid,)).fetchone()[0]
    rows.append({"label": label, "pid": (pid or "")[:8], "mid": mid, "n": n,
                 "head": head, "user_len": len(ut),
                 "req": bool(mentor.shape_requested(ut)),
                 "over": bool(mentor.over_shape(full, ut)),
                 "sent": mentor.sentence_count(full),
                 "items": len(mentor._LIST_ITEM.findall(full or ""))})
print("PROBE_JSON=" + json.dumps(rows))
'''


def main() -> int:
    pairs = [(f"s{k}", v) for k, v in sorted(RED.items())] + \
            [(f"s{k}", v) for k, v in sorted(GREEN.items())]
    inner = INNER.replace("%PIDS%", json.dumps(pairs, ensure_ascii=False))
    local = Path("E:/AIC智能体迁移包/输出/_scratch/r235_inner_delivered_vs_gate.py")
    local.write_text(inner, encoding="utf-8")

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
    sftp.put(str(local), "/tmp/r235_inner_dvg.py")
    sftp.close()
    o, e = sh(f"docker cp /tmp/r235_inner_dvg.py {cname}:/tmp/r235_inner_dvg.py && "
              f"docker exec {cname} python /tmp/r235_inner_dvg.py; echo RC=$?")
    OUT.write_text(o + ("\n[stderr]\n" + e if e.strip() else ""), encoding="utf-8")
    line = next((ln for ln in o.splitlines() if ln.startswith("PROBE_JSON=")), "")
    if not line:
        print(f"🔴 探针没出读数 ⇒ RC=2\n{o[-400:]}\n{e[-300:]}")
        return 2
    rows = json.loads(line[len("PROBE_JSON="):])
    by = {r["label"]: r for r in rows}
    if any(r.get("missing") for r in rows) or len(rows) != 8:
        print(f"🔴 8 行没取齐（取到 {len(rows)} 行，缺位 "
              f"{[r.get('label') for r in rows if r.get('missing')]}）⇒ RC=2（够不着）")
        return 2

    for lab in sorted(by, key=lambda x: int(x[1:])):
        r = by[lab]
        tag = "红" if lab in [f"s{k}" for k in RED] else "绿"
        print(f"  {lab}({tag}) pid={r['pid']} mid={r['mid']} 库内字数={r['n']} 句数={r['sent']} "
              f"编号/列表行={r['items']} 学生原话长度={r['user_len']} "
              f"shape_requested={r['req']} over_shape(库里正文)={r['over']} 开头={r['head']!r}")

    if not all(by[f"s{k}"]["req"] for k in list(RED) + list(GREEN)):
        print("判读：有行的学生原话不被认成点了形状（D3 不成立）⇒ 该行不成立也不判 ⇒ RC=2")
        return 2
    d2 = all(not by[f"s{k}"]["over"] for k in GREEN)
    if not d2:
        print("判读：绿样本的库里正文被判成超形状（D2 红）⇒ 尺子没分辨力，本轮结论作废 ⇒ RC=2")
        return 2
    d1 = all(by[f"s{k}"]["over"] for k in RED)
    if d1:
        print("判读：D1+D2+D3 成立 ⇒ 四个红样本的交付版若补一次量尺都会判红 ⇒ 成因是「漏量」"
              "而不是「闸门形态尺对交付版仍瞎」 ⇒ RC=0")
        return 0
    bad = [f"s{k}" for k in RED if not by[f"s{k}"]["over"]]
    print(f"判读：D1 不成立（{bad} 的交付版闸门尺判不红）⇒ 判据盲区仍在，"
          "不能只补量尺 ⇒ RC=3")
    return 3


sys.exit(main())
