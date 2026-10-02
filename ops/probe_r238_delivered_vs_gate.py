"""轮 238：把轮 235 那把「交付版 vs 闸门尺」的机制实测按本批复放（只读、零模型调用）。

为什么这一轮要跑它：`run_r238_batch.py` 的 A2 写死了「第 3 型候选出现时，再排掉『就算量了也判不出』」。
本批分型读数（`输出/_logs/r238_attrib_stdout_s{1,2,7}.log`，实测归因 RC=0/0/3）：
  样本1 pid=30da1d14 rounds=2 over_shape=2 ⇒ 第 2 型（开火不收敛）
  样本2 pid=fbd8c298 rounds=2 over_shape=2 ⇒ 第 2 型
  样本7 pid=a4b4be96 rounds=2 over_shape=1 ⇒ 第 3 型候选（交付版没过量尺）
其余 5 个样本屏面为绿，充当正向对照。

判据与轮 235 逐字同形（只是换了 pid 集与输出路径，不改尺子）：
  D1 三个红样本的库里正文 ⇒ `mentor.over_shape` 全 True
  D2 五个绿样本的库里正文 ⇒ `mentor.over_shape` 全 False（证明这把尺有分辨力）
  D3 每一行的 `mentor.shape_requested(学生原话)` 为 True，否则该行不成立也不判
退出码：RC=0 D1+D2+D3 成立 ⇒ 「补一次量尺就会判红」是实测，成因是漏量；
  RC=3 D1 出现 False ⇒ 闸门形态尺对交付版仍瞎（盲区，不能只补量尺）；
  RC=2 够不着 / 8 行没取齐 / D2 或 D3 不成立 ⇒ 仪器问题，不读成产品结论。
"""
import json
import sys
from pathlib import Path

import paramiko

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_blind_eval import HOST, password

RED = {"1": "30da1d14", "2": "fbd8c298", "7": "a4b4be96"}
GREEN = {"3": "909a5704", "4": "f7cba6e7", "5": "8c430051",
         "6": "2fd03453", "8": "b82e4a41"}
OUT = Path("E:/AIC智能体迁移包/输出/_logs/r238_delivered_vs_gate.log")

INNER = r'''
import json
from companion.conversation import dialogue_manager as dm
from companion.conversation import mentor

PIDS = %PIDS%
conn = dm._conn()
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
    local = Path("E:/AIC智能体迁移包/输出/_scratch/r238_inner_delivered_vs_gate.py")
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
    sftp.put(str(local), "/tmp/r238_inner_dvg.py")
    sftp.close()
    o, e = sh(f"docker cp /tmp/r238_inner_dvg.py {cname}:/tmp/r238_inner_dvg.py && "
              f"docker exec {cname} python /tmp/r238_inner_dvg.py; echo RC=$?")
    OUT.parent.mkdir(parents=True, exist_ok=True)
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
        print("判读：D1+D2+D3 成立 ⇒ 三个红样本的交付版若补一次量尺都会判红 ⇒ 成因是「漏量」"
              "而不是「闸门形态尺对交付版仍瞎」 ⇒ RC=0")
        return 0
    bad = [f"s{k}" for k in RED if not by[f"s{k}"]["over"]]
    print(f"判读：D1 不成立（{bad} 的交付版闸门尺判不红）⇒ 判据盲区仍在，"
          "不能只补量尺 ⇒ RC=3")
    return 3


if __name__ == "__main__":
    sys.exit(main())
