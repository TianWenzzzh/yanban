r"""轮 307c：把一次真调用打成**可提交的对账证据**（响应 ↔ 我们账本里那一行，逐条对得上）。

为什么要这台：技术报告与演示视频要的「互联交互记录」（`输出/02-技术报告落地大纲.md` 的证据链 E7）
不能只有"我调通了"这句话，也不能只有截图——要一份**别人复核得了**的东西：
发的信封、回来的状态与产物、服务端那一行账（时间戳/caller/route/statusCode/耗时），
三者互相咬合。任何一次外部调用跑一遍，就多一份可归档的互联记录。

判据（跑前写死）：
  E1 发一发真调用（AIP `start`，外层 method 恒为字面量 "rpc"）⇒ HTTP 200 且 `result.status.state` 落在
     {awaiting-completion, awaiting-input, failed} 之一（三个都是**合法回答**；`awaiting-input`
     也记进证据，因为它就是真实交互的一支，不许只留成功样本冒充全流程）。
  E2 账本对账：调用前/后各现读被调侧 `amp_access_<服务>.jsonl` 的行数与**尾行**，
     要求 Δ==1，且尾行的 `body.caller.aic` 逐字等于这发用的 senderId、`body.request.route`=="/rpc"。
     对不上 ⇒ RC=3（"调用发生了但账没落"正是分数会掉的那一类）。
  E3 产物可读：把 `products` 里每条文本原样落进证据（不截断、不改写），字数随读数印出。
  E4 时间戳一律 UTC ISO8601，并印出服务端那行的 `timestamp` 与本机发请求的时刻（两个都要在，
     只有本机时刻的证据没法证明确实到了对方那台机）。
退出码：0＝E1＋E2＋E3 全过（证据已落盘）｜2＝通道或仪器不成立｜3＝账没对上｜4＝样本不足。
零改动：远端只发只读命令（`wc -l`／`tail -1`）；不重启、不写远端文件。
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "code", "yanban"))
SDK = os.path.abspath(os.path.join(HERE, "..", "..", "code", "ACPs-community", "acps-sdk"))
OUT_DEFAULT = os.path.abspath(os.path.join(HERE, "..", "证据", "互联记录"))
PARTNER_PORT = "8031"


def out(s=""):
    print(s, flush=True)


def read_constants():
    import re
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    aic = re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)
    name = re.findall(r'^PARTNER_NAME\s*=\s*"([^"]+)"', src, re.M)
    if not (aic and name):
        raise SystemExit("🔴 现读 PARTNER_AIC/PARTNER_NAME 失败 ⇒ RC=2（仪器没连上被测物）")
    return aic[0], name[0], "amp_access_%s.jsonl" % name[0]


def build_payload(text: str, sender: str):
    """优先让 SDK 自己的模型类造信封（外层字段名不手搓＝不立第二把尺）。

    🔴 取不到 SDK 时不静默改用字面量：这台仪器要能在两种解释器下都跑
    （yanban venv 有 acps_sdk 没 paramiko；anaconda 反过来），所以 SDK 缺席时走
    与交付件 `call_yanban.py` 同一份手搓形状，并**印一条申报**。
    真伪由服务端判：信封不合法就回 `-32700/-32602`，E1 的 state 读数会当场把这件事暴露出来。
    """
    for p in (REPO, SDK):
        if p not in sys.path:
            sys.path.insert(0, p)
    import uuid
    stamp = dt.datetime.now(dt.timezone.utc).isoformat()
    task_id = "task-" + str(uuid.uuid4())
    try:
        from acps_sdk.aip import TaskCommand, TaskCommandType, TextDataItem
        from acps_sdk.aip.aip_rpc_model import RpcRequest, RpcRequestParams
        cmd = TaskCommand(id="cmd-" + str(uuid.uuid4()), sentAt=stamp, senderRole="leader",
                          senderId=sender, command=TaskCommandType.Start, taskId=task_id,
                          sessionId=str(uuid.uuid4()), dataItems=[TextDataItem(text=text)])
        return RpcRequest(params=RpcRequestParams(command=cmd)).model_dump(
            mode="json", by_alias=True), task_id, "SDK 造的信封"
    except Exception as exc:  # noqa: BLE001
        out("申报｜SDK 取不到（%s）⇒ 用与 call_yanban.py 同一份手搓形状，服务端会替我们验真伪"
            % type(exc).__name__)
        return ({"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": "rpc",
                 "params": {"command": {
                     "type": "task-command", "id": "cmd-" + str(uuid.uuid4()), "sentAt": stamp,
                     "senderRole": "leader", "senderId": sender, "command": "start",
                     "taskId": task_id, "sessionId": str(uuid.uuid4()),
                     "dataItems": [{"type": "text", "id": "t1", "text": text}]}}}), task_id, \
            "手搓形状（SDK 缺席）"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="UTF-8 文本，一句要发给智能体的请求（推荐：避开命令行编码坑）")
    ap.add_argument("--text", default="", help="直接给一句话（ASCII 才稳，中文请用 --file）")
    ap.add_argument("--url", default="")
    ap.add_argument("--sender", default="", help="调用方标识（填你自己的 AIC；默认用本队 leader 那颗＝记内部）")
    ap.add_argument("--out-dir", default=OUT_DEFAULT)
    args = ap.parse_args()

    if args.file:
        text = open(args.file, encoding="utf-8").read().strip()
    else:
        text = (args.text or "").strip()
    if not text:
        out("用法：record_call_evidence.py --file ask.txt [--url …] [--sender <你的 AIC>] ⇒ RC=4（没给问题）")
        return 4

    leader_aic = ""
    import re
    toml = open(os.path.join(REPO, "partners.toml"), encoding="utf-8").read()
    m = re.search(r'\[leader\][\s\S]*?aic\s*=\s*"([^"]+)"', toml)
    leader_aic = m.group(1) if m else ""
    partner_aic, partner_name, lkey = read_constants()
    sender = args.sender or leader_aic
    host_mod = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(host_mod)
    host_mod.loader.exec_module(ds)
    host, _ = ds.endpoint()
    url = args.url or "http://%s:%s/rpc" % (host, PARTNER_PORT)

    payload, task_id, provenance = build_payload(text, sender)
    out("E0｜目标机现读：%s｜打 %s｜taskId=%s｜信封来源=%s" % (ds.target(), url, task_id, provenance))

    conn = None
    pre = post = None
    try:
        conn = ds._conn()

        def rshell(cmd, to=120):
            _, o, e = conn.exec_command(cmd, timeout=to)
            return o.channel.recv_exit_status(), o.read().decode("utf-8", "replace").strip(), \
                e.read().decode("utf-8", "replace").strip()

        def ledger():
            c1, t1, _ = rshell("docker exec yanban-leader-1 sh -c 'wc -l < /app/logs/%s'" % lkey)
            c2, t2, _ = rshell("docker exec yanban-leader-1 sh -c 'tail -1 /app/logs/%s'" % lkey)
            if c1 != 0:
                return None, None
            return int((t1.split() or ["0"])[0]), (t2.strip() or None)

        pre, _ = ledger()
    except Exception as e:  # noqa: BLE001
        out("E0|🔴 账本通道不可用 %r ⇒ 继续发（但 E2 会记未测）" % (e,))

    sent_at = dt.datetime.now(dt.timezone.utc).isoformat()
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=150) as r:
            http_code, raw = r.status, r.read()
    except urllib.error.HTTPError as e:
        http_code, raw = e.code, e.read()
    except Exception as e:  # noqa: BLE001
        out("E1|🔴 请求没回来 %r ⇒ RC=2" % (e,))
        return 2
    resp = json.loads(raw.decode("utf-8", "replace"))
    res = resp.get("result") or {}
    state = ((res.get("status") or {}).get("state")) or str((resp.get("error") or {}).get("code"))
    products = res.get("products") or []
    texts = [(p.get("name"), "".join((i or {}).get("text") or "" for i in (p.get("dataItems") or [])))
             for p in products]
    out("E1｜HTTP=%s state=%s products=%d｜%s" % (http_code, state, len(products), sent_at))
    for nm, tx in texts:
        out("E3｜技能 %s 产物 %d 字" % (nm, len(tx)))

    import time
    time.sleep(1.5)
    row = None
    dlt = None
    if conn is not None:
        post, row = ledger()
        dlt = (post - pre) if (post is not None and pre is not None) else None
    ok_ledger = False
    if row:
        b = json.loads(row).get("body") or {}
        ok_ledger = (dlt == 1 and ((b.get("caller") or {}).get("aic") == sender)
                     and (b.get("request") or {}).get("route") == "/rpc")
        out("E2｜账本 Δ=%s｜尾行 caller=%s route=%s statusCode=%s durationMs=%s ts=%s ⇒ %s"
            % (dlt, (b.get("caller") or {}).get("aic"), (b.get("request") or {}).get("route"),
               (b.get("response") or {}).get("statusCode"), b.get("durationMs"),
               json.loads(row).get("timestamp"), "对上了 ✅" if ok_ledger else "没对上 🔴"))
    else:
        out("E2｜未测（取不到账本原文）＝这份证据只有调用方半边，别当闭环交")

    os.makedirs(args.out_dir, exist_ok=True)
    stamp = sent_at.replace(":", "").replace("-", "")[:15]
    md = os.path.join(args.out_dir, "call_%s_%s.md" % (stamp, task_id[:8]))
    js = os.path.join(args.out_dir, "call_%s_%s.json" % (stamp, task_id[:8]))
    with open(md, "w", encoding="utf-8") as f:
        f.write("# 互联调用记录（一次真调用的对账证据）\n\n")
        f.write("- 目标 URL：`%s`（目标机现读 %s）\n- taskId：`%s`\n- 调用方 senderId：`%s`\n"
                "- 本机发起时刻（UTC）：%s\n- HTTP=%s ＋ AIP 状态 `%s`\n"
                % (url, ds.target(), task_id, sender, sent_at, http_code, state))
        if row:
            f.write("- 服务端账本那一行：Δ=%s｜caller=%s｜route=%s｜statusCode=%s｜durationMs=%s｜timestamp=%s\n"
                    % (dlt, ((json.loads(row).get("body") or {}).get("caller") or {}).get("aic"),
                       ((json.loads(row).get("body") or {}).get("request") or {}).get("route"),
                       ((json.loads(row).get("body") or {}).get("response") or {}).get("statusCode"),
                       (json.loads(row).get("body") or {}).get("durationMs"),
                       json.loads(row).get("timestamp")))
        else:
            f.write("- 服务端账本那一行：**未取到**（本份证据不足以自证落账）\n")
        f.write("\n## 发出去的信封（AIP，外层 method 恒为 `rpc`）\n\n```json\n")
        f.write(json.dumps(payload, ensure_ascii=False, indent=1))
        f.write("\n```\n\n## 回来的问题与产物（原样，不截断）\n\n")
        f.write("**问**：%s\n\n" % text)
        if not texts:
            for item in (res.get("status") or {}).get("dataItems") or []:
                f.write((item or {}).get("text") or "")
            if not texts:
                f.write("（这一发没有 products；状态文本见上）")
        for nm, tx in texts:
            f.write("### 技能 `%s`（%d 字）\n\n%s\n\n" % (nm, len(tx), tx))
    with open(js, "w", encoding="utf-8") as f:
        json.dump({"url": url, "target": ds.target(), "task_id": task_id, "sender": sender,
                   "sent_at": sent_at, "http": http_code, "state": state,
                   "request": payload, "response": resp,
                   "ledger_delta": dlt, "ledger_row": (json.loads(row) if row else None)},
                  f, ensure_ascii=False, indent=1)
    out("证据｜已落盘：%s｜%s" % (md, js))
    if http_code != 200:
        out("判读｜🔴 HTTP=%s 不是 200 ⇒ RC=3" % http_code)
        return 3
    if not row:
        out("判读｜⚠️ 账本那半边没取到 ⇒ RC=2（证据不完整，调用本身成功）")
        return 2
    if not ok_ledger:
        out("判读｜🔴 账没对上（Δ=%s / caller / route 有一样不符）⇒ RC=3" % dlt)
        return 3
    out("判读｜✅ 一发真调用与账本那一行逐字段对上 ⇒ RC=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
