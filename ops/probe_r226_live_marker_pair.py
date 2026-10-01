"""轮 226：拿**线上真实产出的双号原文**给渲染层做一次改前/改后成对读数（0 次模型调用）。

轮 225 的只读取数（`输出/_logs/r225_raw_marker.log`）给出两件事：
  · 轮 224 屏面那一条（msg#2571）原文里双号行=0 ⇒ 那轮的 S3b 绿确实没有分辨力（未触发，RC=3）；
  · 最近 60 条助手消息里有 6 条原文含双号（如 msg#2567：`1. 1. `、`2. 2. `）⇒ 这个形状线上真实存在。
所以闭合这一子不必再花一次模型调用：把那条**生产原文**喂给产品自己那份正则 + 真 marked，
成对跑两遍——A=现役正则（改后）、B=永不匹配（等价于改前没有这一步）——
只有「A 嵌套=0 且 B 嵌套>0」才叫这把尺有分辨力，且证明线上那份原文确实会被并成一个号。

判据（跑前写死）：
  P1 取到含双号的生产原文（取不到 ⇒ RC=2 够不着，不判）。
  P2 A 臂嵌套列表数 == 0（改后：每项一个号）。
  P3 B 臂嵌套列表数 > 0（改前：每项两个号——这条同时是 P2 的分辨力证明）。
  P4 内容不丢（对源文本算，不是拿两臂互比）：A 臂的 `<li>` 数 == 原文里"行首带列表标记"的行数；
     且 B 臂比 A 臂多出的 `<li>` 数 == 双号行数（改前每行多套出一个带号的子项，改后只去掉那层重复号，
     正文条目一条不少）。
退出码：0 四条全过｜2 取不到原文/跑手报错｜3 判据不成立（含"两臂同形 ⇒ 尺子没分辨力"）。

🔴 第一版的 P4 写成了「两臂 li 数相同」，跑出来 A=6 / B=9 直接红——那是**判据形状错**，
   不是产品坏：改前那多出来的 3 个 `<li>` 正是重复号套出的子项，本来就该消失。
   改成"对源文本算"的不变量（A == 源清单行数、B − A == 双号行数）比原式更强：它同时钉住
   「号被并掉」与「条目没被吃掉」，而原式只钉住后者的一半还钉错了方向。
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paramiko
from run_blind_eval import HOST, password

ROOT = Path("E:/AIC智能体迁移包")
SCRATCH = ROOT / "输出/_scratch"
MDX = Path("E:/AIC智能体迁移包/code/yanban/webui/src/components/Markdown.tsx")
RUNNER = ROOT / "输出/scripts/md_marker_runner.cjs"
WEBUI = "E:\\AIC智能体迁移包\\code\\yanban\\webui\\package.json"

INNER = r'''
import json, re
from companion.conversation import dialogue_manager as dm
DUP = re.compile(r"^([ \t]*(?:[-*+]|\d+[.)])[ \t]+)((?:\d+[.)]|[-*+\u00b7])[ \t]+)", re.M)
conn = dm._conn()
rows = conn.execute(
    "SELECT m.id, c.project_id, m.content FROM messages m "
    "JOIN conversations c ON c.id = m.conversation_id "
    "WHERE m.role = 'assistant' ORDER BY m.id DESC LIMIT 60").fetchall()
for r in rows:
    body = r[2] or ""
    if DUP.findall(body):
        print("RAW_B64=" + __import__("base64").b64encode(body.encode("utf-8")).decode())
        print("RAW_ID=%s PID=%s DUP=%d" % (r[0], r[1], len(DUP.findall(body))))
        break
else:
    print("RAW_MISSING=1")
'''


def nested_of(html: str) -> int:
    return len(re.findall(r"<li>(?:(?!</li>).)*?<(?:ol|ul)[ >]", html, re.S))


def arm(pattern: str, text: str) -> dict:
    spec = {"pattern": pattern, "flags": "gm", "webui": WEBUI,
            "cases": [{"name": "live", "text": text, "expectLi": []}]}
    f = SCRATCH / "r226_spec.json"
    f.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    p = subprocess.run(["node", str(RUNNER), str(f)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if p.returncode != 0 or not p.stdout.strip():
        raise RuntimeError(f"跑手 RC={p.returncode}：{(p.stderr or p.stdout)[-300:]}")
    out = json.loads(p.stdout)["out"][0]
    return {"html": out["html"], "nested": nested_of(out["html"]),
            "li": len(re.findall(r"<li>", out["html"]))}


def main() -> int:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=30)
    _i, o, e = c.exec_command("docker ps --format '{{.Names}}|{{.Ports}}'", timeout=60)
    cname = next((ln.split("|")[0] for ln in o.read().decode("utf-8", "replace").splitlines() if "8041" in ln), "")
    if not cname:
        print("🔴 没找到监听 8041 的容器 ⇒ RC=2")
        return 2
    w = c.open_sftp()
    with w.open("/tmp/r226_inner.py", "wb") as fh:
        fh.write(INNER.encode("utf-8"))
    w.close()
    _i, o, e = c.exec_command(f"docker cp /tmp/r226_inner.py {cname}:/tmp/r226_inner.py && "
                              f"docker exec {cname} python /tmp/r226_inner.py", timeout=300)
    out = o.read().decode("utf-8", "replace")
    err = e.read().decode("utf-8", "replace")
    c.close()
    import base64 as b64
    line = next((l for l in out.splitlines() if l.startswith("RAW_B64=")), "")
    if not line or "RAW_MISSING=1" in out:
        print("P1 🔴 最近 60 条助手消息里没找到含双号的生产原文 ⇒ RC=2\n", out[-300:], err[-200:])
        return 2
    meta = next((l for l in out.splitlines() if l.startswith("RAW_ID=")), "")
    text = b64.b64decode(line[len("RAW_B64="):]).decode("utf-8")
    (SCRATCH / "r226_live_raw.md").write_text(text, encoding="utf-8")
    print(f"P1 ✓ 取到生产原文 {meta}｜字节={len(text.encode('utf-8'))} "
          f"sha={hashlib.sha256(text.encode('utf-8')).hexdigest()[:16]}（已冻结到 输出/_scratch/r226_live_raw.md）")

    dup = int(re.search(r"DUP=(\d+)", meta).group(1))
    src_items = len(re.findall(r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+", text, re.M))
    real = re.search(r"const DUP_LIST_MARKER = /(.*?)/gm", MDX.read_text(encoding="utf-8")).group(1)
    A = arm(real, text)
    B = arm(r"^@@never@@$", text)
    print(f"  产品源里那份正则：/{real}/gm")
    print(f"  源文本：行首带标记的行={src_items}｜其中双号行={dup}")
    print(f"P2 A 臂（现役正则＝改后）：嵌套列表={A['nested']} li={A['li']}")
    print(f"P3 B 臂（永不匹配＝改前）：嵌套列表={B['nested']} li={B['li']}")
    p4 = A["li"] == src_items and B["li"] - A["li"] == dup
    print(f"P4 内容不丢：A 的 li({A['li']}) == 源清单行数({src_items}) ⇒ {A['li'] == src_items}；"
          f"B 比 A 多出的 li({B['li'] - A['li']}) == 双号行数({dup}) ⇒ {B['li'] - A['li'] == dup}")
    ok = A["nested"] == 0 and B["nested"] > 0 and p4 and A["li"] > 0
    (ROOT / "输出/_logs/r226_live_marker_pair.log").write_text(
        f"{meta}\nsrc_items={src_items} dup={dup}\nA nested={A['nested']} li={A['li']}\n"
        f"B nested={B['nested']} li={B['li']}\n"
        f"A html head={A['html'][:600]}\nB html head={B['html'][:600]}\n", encoding="utf-8")
    if ok:
        print("判读：P1–P4 全过 ⇒ PAIR_RC=0：线上真实双号原文过产品自己那份正则后不再套出第二层列表，"
              "而把这一步拿掉（B 臂）同一份原文就套出来 ⇒ 这把尺有分辨力，改的只是重复的那层号，条目一条不少")
        return 0
    print("判读：判据不成立（含两臂同形＝尺子没分辨力）⇒ PAIR_RC=3")
    return 3


if __name__ == "__main__":
    sys.exit(main())
