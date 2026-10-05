r"""轮 306：从**公网外部调用方视角**证明「打一次 ⇒ 账本多一条」，并把这条链的每一环量出来。

为什么要单独一台（不是重复 `verify_rpc_audit_live.py`／`probe_leader_tool_rpc_r197.py`）：
那两台都是**容器内自打**（127.0.0.1），它们能证明"代码会落账"，证不了"外面的人打得进来、
打进来也落账"。而"被调用次数"这一项的分数恰恰取决于后者。本台的调用**发起在本机**
（走公网到那台机的映射端口），与任何别的团队打过来是同一条路。

判据（跑前写死，跑完不许改口径）：
  C0 目标机与基线：目标机一律现读 `data_snapshot_r302.target()`（唯一权威，绝不在本文件写死 IP）；
     容器名从 `docker ps` 现读；账本基线＝`<容器>/app/logs/amp_access_*.jsonl` 逐文件行数。
     取不到 ⇒ RC=2（仪器没连上，**不等于线上坏**）。
  C1 稳定：外部对 leader 的 `POST /rpc` 连打 N 发（默认 N=3，`{"tool":"list_tools"}` 只读工具，
     零模型调用）⇒ 每发 HTTP 200 ＋ `result.status.state=awaiting-completion`，
     且 `amp_access_yanban-leader.jsonl` 行数 **Δ==N** 且新增行的 caller 逐字==我方 senderId。
     Δ≠N ⇒ RC=3。
  C2 失败也要数：外部对在册伙伴的 `POST /rpc` 打一发 `get`（不存在的 taskId）⇒ 协议层
     `-32001`，但该伙伴的账本文件 **Δ==1**（一次失败的调用同样是一次"被调用"）。Δ==0 ⇒ RC=3。
  C3 真产物：外部对在册伙伴打一发 `start`（一句真检索请求）⇒ HTTP 200 ＋ products 非空，
     账本 Δ==1。🔴 同场必须报**这一发的墙钟秒数**，并对照 SDK 客户端硬编码的 30s 超时
     （`acps_sdk/aip/aip_rpc_client.py` 的 `timeout=30.0`）：>30s ⇒ 明写「默认 SDK 客户端会超时」，
     这是"别人调不稳"的机制候选，本台只量不修。
  C4 覆盖面：现读整本账里出现过的 `body.request.route` 值集合与每个值的条数。
     🔴 这条是"哪些入站通道会被数到"的直接读数，不靠读代码推断；`group/rpc`、群组 MQ、
     取卡 GET 若从未出现在这个集合里，就**不许**声称它们可计数。
  C6 start 不带 taskId（手搓 curl 的调用方最常犯的错）与 C7 半截 JSON body：两发都**必须各落账 1 条**
     （一次失败的调用同样是一次被调用），且协议层要回可解析的 JSON-RPC 回答。
     🔴 若 HTTP=500（崩栈）⇒ 登记成缺陷 D1 打印出来，但**不判计数链路红**（账落了就是落了）。
  C5 口径申报：C1—C3 的 senderId 是**我们自己队里的 AIC** ⇒ 按 `wutong_call_volume.py` 的 V1
     只能算「内部」，绝不读成「被平台/别人调用」。这一行必须随数打印。
退出码：0＝C1/C2/C3/C6/C7 全部逐发落账（缺陷另印）｜2＝通道或仪器没连上｜3＝有发没落账（计数链路真断了）｜4＝样本不足（N<3）。
零改动：不写远端任何文件、不重启、不动配置；远端只发 `wc -l`/`tail` 这类只读命令。
"""
from __future__ import annotations

import argparse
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


def out(s=""):
    print(s, flush=True)


def load_authority():
    """目标机与连接方式一律从 data_snapshot_r302 取（唯一权威）。"""
    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def build_envelopes(leader_aic: str, partner_aic: str, topic: str):
    """外层字段名一律由 SDK 自己的模型类产生，不手搓（手搓＝第二把尺）。"""
    sys.path.insert(0, SDK)
    from acps_sdk.aip import TaskCommand, TaskCommandType, TextDataItem
    from acps_sdk.aip.aip_rpc_model import RpcRequest, RpcRequestParams
    import uuid
    from datetime import datetime, timezone

    def req(cmd: TaskCommand) -> bytes:
        return json.dumps(RpcRequest(params=RpcRequestParams(command=cmd)).model_dump(
            mode="json", by_alias=True), ensure_ascii=False).encode()

    def base(command_type, sender, task_id=None, text=None, with_task_id=True):
        return TaskCommand(
            id="cmd-" + str(uuid.uuid4()),
            sentAt=datetime.now(timezone.utc).isoformat(),
            senderRole="leader",
            senderId=sender,
            command=command_type,
            # 🔴 形状照 SDK 客户端自己造的来（`AipRpcClient.start_task` 里 task_id 缺省时
            #    生成 `task-<uuid4>`，`_create_task_command` 把 id 写成 `cmd-<uuid4>`）；
            #    本台第一轮就是因为漏了 taskId 让端点 500 崩栈，那条读数作废过。
            taskId=task_id if task_id or with_task_id else None,
            sessionId=str(uuid.uuid4()),
            dataItems=[TextDataItem(text=text)] if text else None,
        )

    calls = []
    for _ in range(3):
        calls.append(("leader-tools", req(base(TaskCommandType.Start, leader_aic,
                                               task_id="task-" + str(uuid.uuid4()),
                                               text=json.dumps({"tool": "list_tools", "args": {}})))))
    calls.append(("partner-get-missing", req(base(TaskCommandType.Get, leader_aic,
                                                  task_id="00000000-dead-beef-0000-000000000000"))))
    calls.append(("partner-start-search", req(base(TaskCommandType.Start, leader_aic,
                                                   task_id="task-" + str(uuid.uuid4()), text=topic))))
    # A4＝手搓调用方的常见错法：start 不带 taskId。今天这台机上的行为是 500 崩栈（未修则记缺陷）。
    calls.append(("partner-start-no-taskid", req(base(TaskCommandType.Start, leader_aic,
                                                      with_task_id=False, text=topic))))
    calls.append(("partner-bad-json", b'{"method":"rpc","params":{'))
    return calls, partner_aic


def post(url: str, body: bytes, timeout: float):
    t0 = time.monotonic()
    rq = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"},
                                method="POST")
    try:
        with urllib.request.urlopen(rq, timeout=timeout) as r:
            raw = r.read()
            return r.status, raw, time.monotonic() - t0
    except urllib.error.HTTPError as e:
        return e.code, e.read(), time.monotonic() - t0
    except Exception as e:  # noqa: BLE001 — 通道失败要报成因，不能冒充"没落账"
        return None, (type(e).__name__ + ": " + str(e))[:200].encode(), time.monotonic() - t0


def read_constants():
    """AIC / 伙伴名一律现读仓内那两处，不抄字面量（partners.toml 里没有伙伴 AIC，实测）。"""
    import re
    toml = open(os.path.join(REPO, "partners.toml"), encoding="utf-8").read()
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    leader = re.findall(r'\[leader\][\s\S]*?aic\s*=\s*"([^"]+)"', toml)
    aic = re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)
    name = re.findall(r'^PARTNER_NAME\s*=\s*"([^"]+)"', src, re.M)
    if not (leader and aic and name):
        out("🔴 现读 leader AIC／伙伴 AIC／伙伴名失败（leader=%s aic=%s name=%s）⇒ RC=2（仪器没连上被测物）"
            % (bool(leader), bool(aic), bool(name)))
        raise SystemExit(2)
    return leader[0], aic[0], name[0]


def build_main(topic: str, path: str) -> int:
    """--build：用带 SDK 的解释器把四支信封冻结成文件（外层字段名全部由 SDK 模型类产生）。
    分段的原因（实测，不是洁癖）：yanban venv 有 acps_sdk 没 paramiko，anaconda 反过来，
    任何单一解释器都跑不完整台 ⇒ 信封先落成可核对的产物，发送/对账那一段只读这个产物。"""
    leader_aic, partner_aic, _ = read_constants()
    envs, _ = build_envelopes(leader_aic, partner_aic, topic)
    items = []
    for n, b in envs:
        txt = b.decode("utf-8")
        # 半截 JSON 那一支必须原样存（存成对象就没了"坏 body"这个形状）
        items.append({"name": n, "raw": txt} if n == "partner-bad-json"
                     else {"name": n, "body": json.loads(txt)})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False, indent=1)
    got = json.load(open(path, encoding="utf-8"))
    if [x["name"] for x in got] != [x["name"] for x in items]:
        out("BUILD|🔴 落盘回读名字序列不等 ⇒ RC=2")
        return 2
    out("BUILD｜已冻结 %d 支 SDK 信封 → %s（leader-tools×3 / partner-get-missing / partner-start-search / partner-start-no-taskid / partner-bad-json）"
        % (len(got), path))
    out("BUILD｜下一步用带 paramiko 的解释器跑：--payloads 同一路径")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3, help="leader 连打发数（C1 的 N）")
    ap.add_argument("--skip-product", action="store_true", help="跳过 C3（不烧文献检索）")
    ap.add_argument("--topic", default="检索多智能体协作方向的文献 3 篇")
    ap.add_argument("--build", action="store_true", help="只冻结 SDK 信封（用 yanban venv 跑）")
    ap.add_argument("--payloads", default=os.path.join(HERE, "..", "_scratch", "r306_envelopes.json"),
                    help="发送段读取的信封文件（用 anaconda 跑）")
    args = ap.parse_args()
    if args.build:
        return build_main(args.topic, os.path.abspath(args.payloads))

    sys.path.insert(0, REPO)
    ds = load_authority()
    out("C0｜目标机现读：" + ds.target())
    try:
        conn = ds._conn()
    except Exception as e:  # noqa: BLE001
        out("C0|🔴 SSH 通道不可用 %r ⇒ RC=2（仪器没连上，不读成线上坏）" % (e,))
        return 2

    def rshell(cmd, to=120):
        _, o, er = conn.exec_command(cmd, timeout=to)
        txt = o.read().decode("utf-8", "replace").strip()
        rc = o.channel.recv_exit_status()
        err = er.read().decode("utf-8", "replace").strip()
        return rc, txt, err

    rc, names, err = rshell("docker ps --format '{{.Names}}'")
    if rc != 0 or not names:
        out("C0|🔴 现读容器列表失败 rc=%s %s ⇒ RC=2" % (rc, err[:160]))
        return 2
    leader = next((n for n in names.split() if "leader" in n), None)
    out("C0｜容器 %d 颗，账本读取点＝%s:/app/logs" % (len(names.split()), leader))

    def counts():
        cmd = ("docker exec %s sh -c 'for f in /app/logs/amp_access_*.jsonl; do "
               "printf \"%%s %%s\\\\n\" \"$(basename $f)\" \"$(wc -l < $f)\"; done'" % leader)
        rc2, t2, e2 = rshell(cmd, to=120)
        if rc2 != 0:
            return None, e2
        d = {}
        for ln in t2.splitlines():
            p = ln.split()
            if len(p) == 2 and p[1].isdigit():
                d[p[0]] = int(p[1])
        return d, ""

    base_counts, e = counts()
    if base_counts is None:
        out("C0|🔴 读不到账本行数 %s ⇒ RC=2" % e[:160])
        return 2
    out("C0｜账本基线（行数）：" + " ".join("%s=%d" % (k.replace("amp_access_", "").replace(".jsonl", ""), v)
                                          for k, v in sorted(base_counts.items()))
        + "｜合计 %d" % sum(base_counts.values()))

    LEADER_AIC, PARTNER_AIC, PARTNER_NAME = read_constants()
    pfile = os.path.abspath(args.payloads)
    if not os.path.exists(pfile):
        out("🔴 信封文件不存在：%s ⇒ 先用带 SDK 的解释器跑 --build（RC=2＝仪器没连上，不是线上坏）" % pfile)
        return 2
    loaded = json.load(open(pfile, encoding="utf-8"))
    envs = [(p["name"], (p.get("raw", "") if "raw" in p
                         else json.dumps(p["body"], ensure_ascii=False)).encode("utf-8"))
            for p in loaded]
    if [n for n, _ in envs] != ["leader-tools"] * 3 + ["partner-get-missing", "partner-start-search",
                                                       "partner-start-no-taskid", "partner-bad-json"]:
        out("🔴 信封名单不符（信封是别的 build 产的？）⇒ RC=2｜实读 %s" % [n for n, _ in envs])
        return 2

    host, _ = ds.endpoint()
    U_LEADER = "http://%s:8041/rpc" % host
    U_PARTNER = "http://%s:8031/rpc" % host

    fails, notes, defects = [], [], []
    out("C5｜口径：以下所有调用 senderId＝我方 leader AIC（%s…）⇒ 按 wutong_call_volume 的 V1 "
        "记「内部」，不读成被外部调用" % LEADER_AIC[:18])

    # ── C1 leader 连打 N 发
    n = args.n
    want = [e for e in envs if e[0] == "leader-tools"][:n]
    codes = []
    for i, (_, body) in enumerate(want, 1):
        st, raw, dur = post(U_LEADER, body, 40)
        state = ""
        try:
            j = json.loads(raw)
            state = ((j.get("result") or {}).get("status") or {}).get("state", "") or \
                    str((j.get("error") or {}).get("code", ""))
        except Exception:  # noqa: BLE001
            state = "unparsed:" + raw[:60].decode("utf-8", "replace")
        codes.append((st, state))
        out("C1.%d｜HTTP=%s state=%s %.1fs" % (i, st, state, dur))
        if st != 200 or state != "awaiting-completion":
            fails.append("C1.%d 未拿到 200/awaiting-completion" % i)
    after, e = counts()
    if after is None:
        out("C1|🔴 复 reading 账本失败 %s ⇒ RC=2" % e[:120])
        return 2
    lkey = "amp_access_yanban-leader.jsonl"
    d = after.get(lkey, 0) - base_counts.get(lkey, 0)
    out("C1｜leader 落账 Δ=%d（期望 ==%d）" % (d, n))
    if d != n:
        fails.append("C1 Δ=%d ≠ N=%d ⇒ 有发没数到" % (d, n))
    # 账本行的真实形状（轮 305 曾在"有没有 caller 字段"上量错过两次 ⇒ 每次现读一行，不引用旧结论）
    rcx, last, exx = rshell("docker exec %s sh -c 'tail -1 /app/logs/%s'" % (leader, lkey))
    shape = ""
    if rcx == 0 and last.strip():
        try:
            row = json.loads(last)
            b = row.get("body") or {}
            shape = ("顶层键=%s｜route=%s｜caller=%s｜状态码=%s｜耗时ms=%s"
                     % (sorted(row), (b.get("request") or {}).get("route"),
                        (b.get("caller") or {}).get("aic") or (b.get("caller") or {}).get("serviceName"),
                        (b.get("response") or {}).get("statusCode"), b.get("durationMs")))
            if shape and (b.get("caller") or {}).get("aic") != LEADER_AIC:
                fails.append("C1 最后一行的 caller 不等于我方 senderId（读的是 %s）"
                             % ((b.get("caller") or {}).get("aic"),))
        except Exception as e:  # noqa: BLE001
            shape = "尾行解析失败 %r" % (e,)
    out("C1｜尾行形状：%s" % shape)
    base_counts = after

    # ── C2 伙伴 get（协议层报错也要落账）
    body = [e for e in envs if e[0] == "partner-get-missing"][0][1]
    st, raw, dur = post(U_PARTNER, body, 30)
    key = "amp_access_%s.jsonl" % PARTNER_NAME
    if key not in base_counts:
        out("C2|🔴 在册伙伴的账本文件不在账里（%s 不在 %s）⇒ RC=2（那颗容器没在建账，落账判据无从谈起）"
            % (key, sorted(base_counts)))
        return 2
    pre = base_counts.get(key, 0)
    errcode = ""
    try:
        errcode = str((json.loads(raw).get("error") or {}).get("code", ""))
    except Exception:  # noqa: BLE001
        errcode = "unparsed"
    time.sleep(1.2)
    after, e = counts()
    d2 = (after or {}).get(key, 0) - pre
    out("C2｜伙伴 get 不存在 taskId：HTTP=%s 协议码=%s %.1fs｜伙伴落账 Δ=%d（期望 1）"
        % (st, errcode, dur, d2))
    if st is None:
        out("C2|🔴 伙伴端口没连上 %s ⇒ RC=2" % raw[:120])
        return 2
    if d2 != 1:
        fails.append("C2 失败的调用没落账（Δ=%d）⇒ 计数会漏掉这一类" % d2)
    base_counts = after or base_counts

    # ── C3 真产物
    if args.skip_product:
        notes.append("C3 跳过（--skip-product）＝真检索那一发的端到端时长与落账本轮无读数")
    else:
        body = [e for e in envs if e[0] == "partner-start-search"][0][1]
        pre = base_counts.get(key, 0)
        st, raw, dur = post(U_PARTNER, body, 180)
        nprod, chars, state = 0, 0, ""
        try:
            res = json.loads(raw).get("result") or {}
            state = ((res.get("status") or {}).get("state")) or ""
            prods = res.get("products") or []
            nprod = len(prods)
            chars = sum(len(str((d0 or {}).get("text") or ""))
                        for p in prods for d0 in (p.get("dataItems") or []))
        except Exception as ex:  # noqa: BLE001
            notes.append("C3 响应解析失败 %r" % (ex,))
        time.sleep(1.2)
        after, e = counts()
        d3 = (after or {}).get(key, 0) - pre
        out("C3｜伙伴 start 真检索：HTTP=%s state=%s products=%d 产物字数=%d 墙钟=%.1fs｜伙伴落账 Δ=%d（期望 1）"
            % (st, state, nprod, chars, dur, d3))
        out("C3｜对照 SDK 客户端硬超时 30.0s：%s" %
            ("🔴 本发 %.1fs > 30s ⇒ 用默认 AipRpcClient 的调用方会超时（虽然服务端已完成并落账）" % dur
             if dur > 30 else "✅ 本发 %.1fs ≤ 30s ⇒ 默认客户端不会超时" % dur))
        if d3 != 1:
            fails.append("C3 真产物那一发没落账（Δ=%d）" % d3)
        base_counts = after or base_counts

    # ── C6 start 不带 taskId（手搓调用方的错法）／C7 半截 JSON：两发都**必须落账**，
    #    且协议层要给出可解析的 JSON-RPC 回答；今天若回 HTTP 500 崩栈＝调用方拿不到任何可用信息，
    #    这条登记成缺陷 D1（本台只量不修，修在代码那一步）。
    for tag, arm in (("C6", "partner-start-no-taskid"), ("C7", "partner-bad-json")):
        body = [e for e in envs if e[0] == arm][0][1]
        pre = base_counts.get(key, 0)
        st, raw, dur = post(U_PARTNER, body, 60)
        parsed = ""
        try:
            j = json.loads(raw)
            parsed = ("error=%s" % (j.get("error") or {}).get("code") if j.get("error")
                      else "result.state=%s" % ((j.get("result") or {}).get("status") or {}).get("state"))
        except Exception:  # noqa: BLE001
            parsed = "响应不是 JSON（%s…）" % raw[:60].decode("utf-8", "replace")
        time.sleep(1.2)
        after, e = counts()
        dd = (after or {}).get(key, 0) - pre
        out("%s｜伙伴 %s：HTTP=%s %s %.1fs｜落账 Δ=%d（期望 1）" % (tag, arm, st, parsed, dur, dd))
        if dd != 1:
            fails.append("%s 这一发没落账（Δ=%d）⇒ 这类调用在白挨" % (tag, dd))
        if st == 500:
            defects.append("%s＝HTTP 500（崩栈，调用方拿不到可解析回答）" % tag)
        base_counts = after or base_counts

    # ── C4 route 分布（哪些通道真被数到过）：整本账才百来行，取回本地算，别在远端拼引号
    rc4, t4, e4 = rshell("docker exec %s sh -c 'cat /app/logs/amp_access_*.jsonl'" % leader, to=120)
    if rc4 == 0:
        import collections
        routes = collections.Counter()
        for ln in t4.splitlines():
            ln = ln.strip()
            if not ln:
                continue
            try:
                row = json.loads(ln)
            except Exception:  # noqa: BLE001
                continue
            routes[((row.get("body") or {}).get("request") or {}).get("route") or "?"] += 1
        out("C4｜账本里出现过的 route＝%s（＝历史上被数到过的入站通道；没出现过的通道不许声称可计数）"
            % dict(routes))
    else:
        out("C4|🔴 取不到账本原文（%s）＝通道覆盖读数缺，别改口说全了" % e4[:120])

    for nline in notes:
        out("申报｜" + nline)
    for dline in defects:
        out("缺陷｜" + dline)
    if n < 3:
        out("判读｜N=%d < 3 ⇒ RC=4（样本不足，不充当「稳定」那份读数）" % n)
        return 4
    if fails:
        out("判读｜🔴 计数链路有发没落账：" + "；".join(fails) + " ⇒ RC=3")
        return 3
    out("判读｜✅ 外部发起的 %d+1+1+2 发逐发落账（含失败与坏 body）⇒ 计数这一环稳｜"
        "缺陷 %d 条（回答形状，不影响计数）：%s" % (n, len(defects), "；".join(defects) or "无"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
