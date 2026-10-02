"""轮 240 Step 2：这批 8/8 屏面全绿，逐样本对账「屏上量到的那一行」与「库里交付的那一条」（只读、零模型调用）。

为什么跑它（不是把绿读成坏，是查绿是不是真的）：本轮产品代码与轮 238 逐字相同（轮 239 只改了仪器与 docs，
`git -C code/yanban log` 现读可核），而屏面红数从 3/8 掉到 0/8。能解释这个差的只有两种：模型方差，或
**S2 的「稳定」判据在流式输出的一次 ≥1.5s 停顿上提前收手，S3 量的是一条被截断的中间态**（§4.2 的"仪器看得见
而闸门看不见"反过来那一型：仪器绿而库里交付版其实违形状）。库里存的是最终交付正文，它不受流式过程影响 ⇒ 拿它当第二把尺。

判据与退出码（跑前写死，不许事后放宽）：
  V1 窗口对齐：由 `输出/_logs/r240_s{1..8}_live.log` 的 mtime 现场派生 8 个窗口，每窗**恰好命中 1 行**助手正文
     （与 `probe_r234_attrib_key.py` 同一把硬键）；不齐 ⇒ RC=2（够不着，不判产品也不判仪器假绿）。
  V2 交付长度对账：每样本 `len(库里 content) ≤ 屏面整气泡字数 + 20`。
     松弛量 20 的出处：markdown 语法字符与表格分隔行会进库里而不进 innerText（s3/s4 屏上是「形状⇥内容」，
     库里是带竖线的表格），屏面气泡字数已含两条折叠/提示条（39—45 字）。**这条判据专门抓截断**：
     若交付版其实 200+ 字而屏上量到 70 字，DB 长度必然超出气泡字数 ⇒ 红。
  V3 交付版过闸门的尺：8 行都用产品自己的 `mentor.over_shape(库里正文, 同会话学生原话)` 现判，必须**全 False**。
     出现 True 而屏面判绿 ⇒ 两把尺在同一个最终 artefact 上 disagreement ⇒ RC=3，本条屏面绿不能写进"接住"。
     🔴 这不是把闸门判据搬到屏面（§0.10）：屏面判据一行没动，这里是**拿第二把尺对账**，红的是"绿得可疑"。
  V4 尺子分辨力自证（夹具，不冒充真数据）：同一把 `mentor.over_shape` 必须对「三句 + 一条清单」的违形状夹具判 True、
     对「一句话」夹具判 False，且 `mentor.shape_requested(仪器那句提问)` 为 True（学生确实点了形状，否则 V3 不成立）。
     自证不过 ⇒ RC=2：那把尺看不见差异，V3 的"全 False"读不出任何结论（轮 227 的 0 句夹具同族事故）。
  V5 只报不判（各数分开列，不合并成一句率）：逐样本 `gate_fires.rounds` 与 `by_rule`，分两格数——
     ①`by_rule` 点名 over_shape 的样本数（闸门为形状开过火），②其中 `rounds==REPAIR_ROUNDS`（顶到上限）的数。
     🔴 这一格的定义在本轮内改过一次：首版写成「rounds==上限 且 over_shape==上限 而库里交付版过尺」的单个计数，
     而样本 1 实测 `rounds=1、by_rule={"over_shape":1}` ⇒ 首版会把「开一次火就收敛」数成 0，所以拆成两格分别报。
     改的只是**只报不判的计数形状**，V1–V4 四条判据一字未动。这一格以前从没单列过（未决 23 数的是开火不收敛、
     轮 232 数的是没开火）。
  RC=0 V1+V2+V3+V4 全成立；RC=3 V2 或 V3 不成立；RC=2 够不着 / 日志不足 8 份 / V4 自证不过。
  逐样本 LIVE_RC 已由 `输出/_logs/r240_tally.log` 落盘（8/8 全 0），本探针不改写它、也不从中取任何结论。
"""
from __future__ import annotations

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

PKG = Path("E:/AIC智能体迁移包")
LOGS = PKG / "输出" / "_logs"
SHOTS = PKG / "输出" / "_scratch" / "tmp_r240_live"
OUT = LOGS / "r240_screen_vs_db.log"
N = 8
SLACK = 20
REPAIR_ROUNDS = 2                       # 现读 companion/conversation/mentor.py:990

INNER = r'''
import json
from companion.conversation import dialogue_manager as dm
from companion.conversation import mentor

conn = dm._conn()
rows = conn.execute(
    "SELECT c.project_id, m.id, m.created_at, m.content, m.conversation_id "
    "FROM messages m JOIN conversations c ON c.id = m.conversation_id "
    "WHERE m.role='assistant' ORDER BY m.id DESC LIMIT 40").fetchall()
out = []
for pid, mid, created, content, cid in rows:
    u = conn.execute(
        "SELECT content FROM messages WHERE conversation_id=? AND role='user' "
        "ORDER BY id DESC LIMIT 1", (cid,)).fetchone()
    user = (u[0] if u else "") or ""
    out.append({
        "pid": (pid or "")[:8], "mid": mid, "created": created,
        "len": len(content or ""), "head": (content or "")[:70],
        "over_shape": bool(mentor.over_shape(content or "", user)),
        "shape_requested": bool(mentor.shape_requested(user)),
    })
inv = {
    "bad": "\u5148\u770b\u6570\u636e\u96c6\u3002\u7136\u540e\u505a\u590d\u73b0\u3002\u6700\u540e\u5199\u62a5\u544a\u3002\n- \u7b2c\u4e00\u6b65\n- \u7b2c\u4e8c\u6b65\n- \u7b2c\u4e09\u6b65",
    "good": "\u6700\u5e38\u7528\u7684\u516c\u5f00\u6570\u636e\u96c6\u662f KDD Cup 99\u3002",
}
qs = __Q__
self_test = {
    "bad_over": bool(mentor.over_shape(inv["bad"], qs)),
    "good_over": bool(mentor.over_shape(inv["good"], qs)),
    "fixture_shape_requested": bool(mentor.shape_requested(qs)),
}
intents = []
for pid, upd, raw in conn.execute(
        "SELECT project_id, updated_at, intent_json FROM research_intents "
        "ORDER BY updated_at DESC LIMIT 40").fetchall():
    try:
        d = json.loads(raw or "{}")
    except Exception:
        continue
    extra = d.get("extra") if isinstance(d.get("extra"), dict) else d
    gf = extra.get("gate_fires") or {}
    intents.append({"pid": (pid or "")[:8], "rounds": gf.get("rounds"),
                    "by_rule": gf.get("by_rule")})
print("PROBE_JSON=" + json.dumps({"rows": out, "self_test": self_test,
                                  "intents": intents,
                                  "repair_rounds": mentor.REPAIR_ROUNDS},
                                 ensure_ascii=False))
'''


def windows():
    pairs = []
    for p in sorted(glob.glob(str(LOGS / "r240_s*_live.log")),
                    key=lambda x: int(re.search(r"_s(\d+)_", x).group(1))):
        i = int(re.search(r"_s(\d+)_", p).group(1))
        pairs.append((i, dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc)
                      .replace(tzinfo=None)))
    out = {}
    for k, (i, end) in enumerate(pairs):
        start = pairs[k - 1][1] if k else end - dt.timedelta(seconds=180)
        out[i] = (start, end, end)
    return {i: (v[0].isoformat(timespec="seconds") + "+00:00",
                v[1].isoformat(timespec="seconds") + "+00:00") for i, v in out.items()}


def parse(ts):
    try:
        t = dt.datetime.fromisoformat((ts or "").replace("Z", "+00:00"))
    except Exception:
        return None
    return (t.astimezone(dt.timezone.utc).replace(tzinfo=None)
            if t.tzinfo else t)


def screen_read(i):
    """屏面那三份字节：bubble_raw.json（bodyLen/整气泡）+ 日志里的 S2/S2b 行。"""
    j = json.loads((SHOTS / f"r240s{i}_bubble_raw.json").read_text(encoding="utf-8"))
    txt = (LOGS / f"r240_s{i}_live.log").read_text(encoding="utf-8")
    m = re.search(r"交付行字数=(\d+)", txt)
    b = re.search(r"S3 整气泡=(\d+) 字", txt)
    return {"body_len": int(j["bodyLen"]), "bubble_len": int(b.group(1)) if b else 0,
            "row_len": int(m.group(1)) if m else 0, "sent": int(j["sentCount"]),
            "list": int(j["listCount"]), "li": int(j["liCount"])}


def main() -> int:
    wins = windows()
    if len(wins) != N:
        print(f"🔴 逐样本日志 {len(wins)} 份（应为 {N}）⇒ RC=2（仪器前提不足，本条不判任何东西）")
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
        print("🔴 没找到监听 8041 的容器 ⇒ RC=2（够不着）")
        return 2
    inner = PKG / "输出" / "_scratch" / "r240_inner_screen_vs_db.py"
    # 夹具提问不手打：从仪器源码里现读那句 TURN_TEXT，保证与这批 8 条真发的提问逐字同形。
    mjs = (PKG / "输出" / "scripts" / "ui_verify_r210_shape_live.mjs").read_text(encoding="utf-8")
    q = re.search(r'const TURN_TEXT = "(.*?)";', mjs)
    if not q:
        print("🔴 从仪器源码里取不到 TURN_TEXT ⇒ RC=2（夹具无法与真提问同形）")
        return 2
    print(f"夹具提问（现读仪器源码）：{q.group(1)}")
    inner.write_text(INNER.replace("__Q__", json.dumps(q.group(1), ensure_ascii=True)),
                     encoding="utf-8")
    sftp = c.open_sftp()
    sftp.put(str(inner), "/tmp/r240_inner_screen_vs_db.py")
    sftp.close()
    o, e = sh(f"docker cp /tmp/r240_inner_screen_vs_db.py {cname}:/tmp/r240_inner.py && "
              f"docker exec {cname} python /tmp/r240_inner.py; echo RC=$?")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("windows=" + json.dumps({k: list(v) for k, v in wins.items()}) + "\n"
                   + o + ("\n[stderr]\n" + e if e.strip() else ""), encoding="utf-8")
    line = next((ln for ln in o.splitlines() if ln.startswith("PROBE_JSON=")), "")
    if not line:
        print(f"🔴 容器探针没出读数 ⇒ RC=2\n{o[-400:]}")
        return 2
    d = json.loads(line[len("PROBE_JSON="):])
    rows, st = d["rows"], d["self_test"]
    print(f"容器={cname} 库里助手正文 {len(rows)} 行 intent {len(d['intents'])} 行 "
          f"REPAIR_ROUNDS={d['repair_rounds']}")

    # V4 尺子分辨力自证先跑：不过则 V3 的读数的确读不出结论，直接作废整份。
    v4 = st["bad_over"] is True and st["good_over"] is False and st["fixture_shape_requested"] is True
    print(f"V4 闸门尺自证：违形状夹具 over_shape={st['bad_over']}（须 True）、一句话夹具 "
          f"over_shape={st['good_over']}（须 False）、夹具提问 shape_requested={st['fixture_shape_requested']}（须 True）"
          f" ⇒ {'过' if v4 else '🔴 不过'}")
    if not v4:
        print("判读：V4 不过 ⇒ RC=2，闸门那把尺没有分辨力，V3 的『全 False』读不出任何东西（不判产品）")
        return 2

    hits = {}
    for i in sorted(wins):
        lo, hi = parse(wins[i][0]), parse(wins[i][1])
        hits[i] = [r for r in rows if lo and hi and lo < parse(r["created"]) <= hi]
    bad = [f"样本{i} 命中 {len(hits[i])} 行" for i in sorted(hits) if len(hits[i]) != 1]
    if bad:
        print("🔴 V1 窗口对齐不过：" + "；".join(bad) + " ⇒ RC=2（归因键失效，不判产品）")
        return 2
    print("V1 窗口对齐：8/8 窗各命中恰好 1 行 ✓")

    gf_by_pid = {x["pid"]: x for x in d["intents"]}
    v2_bad, v3_bad = [], []
    fired_shape = 0
    hit_cap = 0
    for i in sorted(hits):
        r, s = hits[i][0], screen_read(i)
        over = r["over_shape"]
        req = r["shape_requested"]
        g = gf_by_pid.get(r["pid"]) or {}
        rounds, by_rule = g.get("rounds"), g.get("by_rule")
        if (by_rule or {}).get("over_shape"):
            fired_shape += 1
        if rounds == REPAIR_ROUNDS:
            hit_cap += 1
        ok2 = r["len"] <= s["bubble_len"] + SLACK
        ok3 = (over is False) if req else True
        if not ok2:
            v2_bad.append(f"s{i}(库里{r['len']} 屏气泡{s['bubble_len']}+{SLACK})")
        if req and over:
            v3_bad.append(f"s{i}(pid={r['pid']} 库里{r['len']}字 屏正文{s['body_len']}字)")
        print(f"  样本{i} pid={r['pid']} mid={r['mid']} 库里字数={r['len']} 屏正文={s['body_len']} "
              f"屏气泡={s['bubble_len']} 屏句数={s['sent']} 清单={s['list']}/{s['li']} "
              f"shape_requested={req} 库里版 over_shape={over} "
              f"gate_fires.rounds={rounds} by_rule={json.dumps(by_rule, ensure_ascii=False)} "
              f"⇒ V2={'过' if ok2 else '🔴'} V3={'过' if ok3 else '🔴'} 开头={r['head'][:46]!r}")

    print(f"V5 只报不判：`by_rule` 里点名 over_shape 的样本 = {fired_shape}/{N}（闸门为形状开过火），"
          f"其中 `rounds=={REPAIR_ROUNDS}`（顶到重采样上限）的 = {hit_cap}/{N}；"
          f"两者相加不是率，也不与屏面红数合并")
    if v2_bad or v3_bad:
        if v2_bad:
            print("🔴 V2 不成立（库里交付版比屏上量的整条气泡还长出一截）：" + "；".join(v2_bad))
        if v3_bad:
            print("🔴 V3 不成立（屏面判绿而闸门尺判库里交付版违形状）：" + "；".join(v3_bad))
        print("判读：SCREENDB_RC=3 ⇒ 这批的屏面绿不能写进『接住』，先定位是截断还是尺子盲区")
        return 3
    print(f"判读：V1/V2/V3/V4 全成立（8/8 交付版经产品自己的 over_shape 判合格，长度对账差 ≤{SLACK}）"
          "⇒ SCREENDB_RC=0，这批的屏面绿与库里交付版一致")
    return 0


if __name__ == "__main__":
    sys.exit(main())
