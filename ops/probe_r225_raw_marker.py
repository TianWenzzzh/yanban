"""轮 225：拿**模型产出前的原始 markdown**给 S3b 装上分辨力（全程只读，0 次模型调用、0 次检索）。

为什么要这一趟：轮 224 的屏面读数「嵌套=0」在两种成因下同形——双号被渲染层剥掉 / 模型本来只写一个号。
产品把助手正文原样落在 `messages.content`（`dialogue_manager.recent_messages` 就是读它），
所以库里那份是**进前端之前**的原文，与屏面并排比才分得开这两种成因。

判据（跑前写死）：
  M1 定位：在最近的助手消息里找到与轮 224 屏面同一条正文（用一个屏上读到的稳定子串认，不猜 id）。
     找不到 ⇒ RC=2（对不上，不判产品）。
  M2 主判：那条原文里「行首列表标记后紧跟又一个标记」的行数（正则形状取自产品自己的 DUP_LIST_MARKER）。
     >0 且屏面（轮 224）嵌套=0 ⇒ 线上真产出了双号原文、渲染层并成了一个号 ⇒ **RC=0 闭合未决 22 后半**；
     =0 ⇒ **RC=3 未触发**（既不能读成"修好了"也不能读成"坏了"，独立退出码）。
  M3 顺带的种群读数：最近 N 条助手消息里有多少条含双号原文（只看，不参与判决）。

只读自证：SQL 只有 SELECT；不建表、不写库、不改容器（只在 /tmp 落一个探针文件 + 容器内 /tmp 副本）。
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

NEEDLE = "我建议你使用搜索引擎"          # 轮 224 屏面 innerText 里读到的原句（不是猜的）
OUTER_LIMIT = 60                          # 往回取多少条助手消息
OUT_DIR = Path("E:/AIC智能体迁移包/输出/_logs")

INNER = r'''
import json, re, sqlite3
from companion.conversation import dialogue_manager as dm
NEEDLE = "我建议你使用搜索引擎"
LIMIT = 60
DUP = re.compile(r"^([ \t]*(?:[-*+]|\d+[.)])[ \t]+)((?:\d+[.)]|[-*+·])[ \t]+)", re.M)
conn = dm._conn()
rows = conn.execute(
    "SELECT m.id, c.project_id, length(m.content) AS n, m.content "
    "FROM messages m JOIN conversations c ON c.id = m.conversation_id "
    "WHERE m.role = 'assistant' ORDER BY m.id DESC LIMIT ?", (LIMIT,)).fetchall()
out = []
for r in rows:
    body = r[3] or ""
    hits = DUP.findall(body)
    out.append({"id": r[0], "pid": r[1], "len": r[2], "dup": len(hits),
                "dup_head": [h[0] + h[1] for h in hits[:3]],
                "is_needle": NEEDLE in body})
print("PROBE_JSON=" + json.dumps({"total": len(out), "rows": out[:8],
      "pop_with_dup": sum(1 for o in out if o["dup"] > 0),
      "needle_rows": [o for o in out if o["is_needle"]][:3]}, ensure_ascii=True))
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
    inner = Path("E:/AIC智能体迁移包/输出/_scratch/r225_inner_raw_marker.py")
    inner.write_text(INNER, encoding="utf-8")
    sftp = c.open_sftp()
    sftp.put(str(inner), "/tmp/r225_inner.py")
    sftp.close()
    o, e = sh(f"docker cp /tmp/r225_inner.py {cname}:/tmp/r225_inner.py && "
              f"docker exec {cname} python /tmp/r225_inner.py; echo RC=$?")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "r225_raw_marker.log").write_text(o + ("\n[stderr]\n" + e if e.strip() else ""), encoding="utf-8")
    line = next((ln for ln in o.splitlines() if ln.startswith("PROBE_JSON=")), "")
    if not line:
        print("🔴 探针没出读数 ⇒ RC=2\n", o[-500:], e[-300:])
        return 2
    d = json.loads(line[len("PROBE_JSON="):])
    print(f"取到助手消息 {d['total']} 条（往回 {OUTER_LIMIT}）｜含双号原文的条数={d['pop_with_dup']}")
    for r in d["rows"]:
        print(f"  msg#{r['id']} pid={str(r['pid'])[:8]} 长度={r['len']} 双号行={r['dup']} "
              f"命中屏面原句={'是' if r['is_needle'] else '否'} 例={r['dup_head'][:2]}")
    tgt = d["needle_rows"]
    if not tgt:
        print(f"判读：M1 没在最近的助手消息里找到屏面那句（「{NEEDLE[:12]}…」）⇒ RC=2，不判产品")
        return 2
    t = tgt[0]
    print(f"M1 定位到同一条：msg#{t['id']} 长度={t['len']} 双号行={t['dup']}")
    if t["dup"] > 0:
        print("判读：M2 原文里确有「标记后紧跟标记」的行，而轮 224 屏面嵌套=0 ⇒ 渲染层把双号并成了一个号"
              " ⇒ RC=0（未决 22 后半闭合）")
        return 0
    print("判读：M2 那条原文没有双号行 ⇒ RC=3 未触发（不能读成修好了，也不能读成坏了）")
    return 3


if __name__ == "__main__":
    sys.exit(main())
