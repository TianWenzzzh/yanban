"""轮 230 只读探针：线上那一轮形态回合，`gate_fires.by_rule` 里到底有没有 over_shape（0 次模型调用）。

为什么还要这一趟：轮 230 屏面读到正文只剩一句、且折叠条写着「上一版（按核对结果改写过）」——
但"改写过"只证明**发生过重写**，不证明是 over_shape 触发的（别的闸门同轮开火也会留这条）。
`mentor.note_gates` 把 rounds/by_rule 写进 `intent.extra`（mentor.py:458），
`dialogue_manager.save_intent` 又把整份 intent_json 落进 `research_intents` ⇒ 这是产品自己留下的读数通道。

判据（跑前写死）：
  G1 某行 extra.gate_fires.by_rule 含 over_shape ⇒ **RC=0**（线上真开火，归因到这条闸门）
  G2 有 gate_fires 且 rounds>0，但 by_rule 里没有 over_shape ⇒ **RC=3**（这一轮的重写是别的规则，
     未决 20 的"线上开火"那一格仍未证——不读成坏，也不读成好）
  G3 一条 gate_fires 都取不到 ⇒ **RC=2**（够不着/没落库，不判产品）
只读自证：SQL 只有 SELECT；不建表、不写库、不改容器（只在 /tmp 落探针文件）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

NEEDLE = "KDD Cup 99"          # 轮 230 屏面正文里逐字读到的数据集名（不是猜的）
OUT = Path("E:/AIC智能体迁移包/输出/_logs/r230_gate_fires.log")

INNER = r'''
import json
from companion.conversation import dialogue_manager as dm
NEEDLE = "KDD Cup 99"
conn = dm._conn()
rows = conn.execute(
    "SELECT project_id, updated_at, intent_json FROM research_intents "
    "ORDER BY updated_at DESC LIMIT 12").fetchall()
intents = []
for pid, upd, raw in rows:
    try:
        d = json.loads(raw or "{}")
    except Exception as e:                      # 认不出的行照实记下，不猜
        intents.append({"pid": (pid or "")[:8], "upd": upd, "err": str(e)[:60]})
        continue
    extra = d.get("extra") if isinstance(d.get("extra"), dict) else d
    intents.append({"pid": (pid or "")[:8], "upd": upd,
                    "gf": extra.get("gate_fires"),
                    "has_shape": "over_shape" in str(extra.get("gate_fires") or "")})
msg = conn.execute(
    "SELECT c.project_id, m.id, length(m.content), substr(m.content,1,60) "
    "FROM messages m JOIN conversations c ON c.id = m.conversation_id "
    "WHERE m.role='assistant' AND m.content LIKE ? ORDER BY m.id DESC LIMIT 3",
    ("%" + NEEDLE + "%",)).fetchall()
print("PROBE_JSON=" + json.dumps({
    "intents": intents,
    "needle_rows": [[(p or "")[:8], i, n, t] for p, i, n, t in msg],
}, ensure_ascii=True))
'''


def main() -> int:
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
    inner = Path("E:/AIC智能体迁移包/输出/_scratch/r230_inner_gate_fires.py")
    inner.write_text(INNER, encoding="utf-8")
    sftp = c.open_sftp()
    sftp.put(str(inner), "/tmp/r230_inner.py")
    sftp.close()
    o, e = sh(f"docker cp /tmp/r230_inner.py {cname}:/tmp/r230_inner.py && "
              f"docker exec {cname} python /tmp/r230_inner.py; echo RC=$?")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(o + ("\n[stderr]\n" + e if e.strip() else ""), encoding="utf-8")
    line = next((ln for ln in o.splitlines() if ln.startswith("PROBE_JSON=")), "")
    if not line:
        print("🔴 探针没出读数 ⇒ RC=2\n", o[-400:], e[-300:])
        return 2
    d = json.loads(line[len("PROBE_JSON="):])
    print(f"屏面那条正文（含「{NEEDLE}」）在库里的行：{d['needle_rows']}")
    hits = [i for i in d["intents"] if i.get("gf")]
    print(f"往回 12 行 research_intents 里带 gate_fires 的：{len(hits)} 行")
    for i in hits[:6]:
        print(f"  pid={i['pid']} upd={i['upd']} gate_fires={json.dumps(i['gf'], ensure_ascii=False)[:220]}")
    if any(i.get("has_shape") for i in hits):
        print("判读：G1 by_rule 里出现 over_shape ⇒ 线上真开火且归因到这条闸门 ⇒ RC=0")
        return 0
    if hits:
        print("判读：G2 有 gate_fires 但没有 over_shape ⇒ 这一轮的重写由别的规则触发，"
              "未决 20 的线上开火那一格仍未证 ⇒ RC=3（不读成坏，也不读成好）")
        return 3
    print("判读：G3 一条 gate_fires 都没取到 ⇒ RC=2（读数通道没落库/够不着，不判产品）")
    return 2


if __name__ == "__main__":
    sys.exit(main())
