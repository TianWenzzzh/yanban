r"""轮 308：把平台在册那条智能体的入口地址**就地更新**成实测可达的那条，然后提交审核。

前置：先跑 `login_r308.py`（凭据由你自己输入）。这台全程不打印 token/口令，只印身份与状态。

🔴 为什么这台的核心不是"save"而是"先对齐 version"：`acps-cli agent save` 的实现
（`acps_cli/registry/commands.py:405-445`）是**按 name+version 定位**在册记录——
命中就 `PUT /agent/client/{id}`（更新），没命中就 `POST /agent/client`（**新建**）。
我上一轮生成的重登记材料把 version 抬到了 1.5.0，那是按"发新版本"写的；照它直接 save
会在平台上多出一条同名记录（对外可见、要靠人工删），而我们要的只是把端点从被 ICP 拦的死路
换成可达地址。所以这台先 `agent list` 读到平台那条的 version，**把 payload 的 version 对齐回去**，
再 save；并留三道硬护栏：

判据（跑前写死，跑完不许改口径）：
  R1 只读列我的智能体（`agent list --json`）。列不出来 ⇒ RC=2（登录没成/权限不够，不是线上坏）。
  R2 在册定位：必须**恰好一条** `aic` 等于运行时那颗（从 `literature_partner.py` 现读，尾段 05BB）。
     0 条 ⇒ RC=3 停止且**绝不 create**；>1 条 ⇒ 逐条印出（agent_id/version/approval_status）后 RC=3，
     因为这时候"更新哪一条"是人的决定，不是我猜的。
  R3 payload：endPoints 的 JSONRPC 取仓内 `partner_base.PUBLIC_RPC_URL`（现读，不抄字面量），
     AMQP 收件箱按该条 aic 插值；`version` 对齐 R2 读到的平台值。落 `_scratch/acs-rereg-live-<ts>.json`
     并回读断言三件：aic==R2 的 aic、version==平台那条、JSONRPC==可达常量。
  R4 `agent save` 的输出 `action` 必须是 `updated`。若出来 `created` ⇒ 立刻 RC=3，
     并在判定行里把那条新记录的 agent_id 印出来、明写"这条是误建，要去控制台禁用/删除"（申报不静默）。
  R5 `agent submit --agent-id <R2 的 id>` ⇒ 打印审核状态回执摘要。
  R6 公开 discovery 复看（不需要凭据）：我们那颗的 endPoints 里可达地址是否已生效；
     还没生效 ⇒ RC=4 并明写"已提交，平台审核生效前 discovery 仍按旧卡"，**不判成失败**。
退出码：0＝R1—R6 全过且 discovery 已更新｜2＝登录/权限不成立｜3＝定位不明或误建（停手交人）｜4＝已提交但尚未生效。
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.join(PKG, "code", "yanban")
REG = os.path.join(PKG, "code", "yanban-registry")
CLI = os.path.join(PKG, "code", "ACPs-community", "acps-cli", ".venv", "Scripts", "acps-cli.exe")
CONFIG = os.path.join(REG, "acps-cli.toml")


def out(s=""):
    print(s, flush=True)


def cli(*args, timeout=180):
    p = subprocess.run([CLI, "--config", CONFIG, *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout, cwd=REG)
    txt = (p.stdout or "") + (p.stderr or "")
    return p.returncode, txt


def first_json(txt: str):
    """CLI 有时先打一行警告再打 JSON：从第一个 { 或 [ 开始试解析。"""
    for i, ch in enumerate(txt):
        if ch in "{[":
            try:
                return json.loads(txt[i:])
            except Exception:  # noqa: BLE001
                continue
    return None


def read_constants():
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    aic = re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)
    pb = open(os.path.join(REPO, "partner_base.py"), encoding="utf-8").read()
    url = re.findall(r'^PUBLIC_RPC_URL\s*=\s*"([^"]+)"', pb, re.M)
    if not aic or not url:
        out("R0|🔴 现读 PARTNER_AIC / PUBLIC_RPC_URL 失败 ⇒ REGISTER_R308_RC=2")
        raise SystemExit(2)
    return aic[0], url[0]


def agents_of(payload):
    """`agent list` 的返回形状各版不同（data/rows/agents/裸数组），统一摊平成记录列表。"""
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    for key in ("data", "rows", "agents", "items", "list", "records"):
        v = payload.get(key)
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            for k2 in ("rows", "list", "records", "items"):
                if isinstance(v.get(k2), list):
                    return v[k2]
    return []


def field(rec: dict, *names, default=""):
    for n in names:
        if n in rec and rec[n] not in (None, ""):
            return rec[n]
    return default


def main() -> int:
    if not os.path.exists(CLI):
        out("R0|🔴 没找到 CLI %s ⇒ REGISTER_R308_RC=2" % CLI)
        return 2
    aic, rpc_url = read_constants()
    out("R0｜运行时 aic 尾段=%s｜要挂上去的可达入口=%s" % (aic[-18:], rpc_url))

    rc, txt = cli("agent", "list", "--json")
    recs = agents_of(first_json(txt)) if rc == 0 else []
    if not recs:
        out("R1｜🔴 列不出我的智能体（rc=%s）：%s ⇒ REGISTER_R308_RC=2（登录或权限不成立）"
            % (rc, txt.strip().splitlines()[-1][:160] if txt.strip() else "（无输出）"))
        return 2
    out("R1｜现读到我名下 %d 条记录" % len(recs))
    named = [r for r in recs if "研伴" in str(field(r, "name", "agentName"))]
    for r in named:
        out("     · id=%s name=%s version=%s aic=…%s status=%s"
            % (field(r, "id", "agentId", "agent_id"), field(r, "name", "agentName"),
               field(r, "version", "agentVersion"), str(field(r, "aic", "agentCode"))[-12:],
               field(r, "approvalStatus", "approval_status", "status")))

    matched = [r for r in recs if str(field(r, "aic", "agentCode")).strip() == aic]
    if len(matched) != 1:
        out("R2｜🔴 按 aic 定位到 %d 条（要求恰好 1 条）⇒ REGISTER_R308_RC=3，**绝不 create**；"
            "0 条＝平台记录不在这号下，>1 条＝更新哪一条要人判" % len(matched))
        return 3
    rec = matched[0]
    agent_id = str(field(rec, "id", "agentId", "agent_id"))
    live_version = str(field(rec, "version", "agentVersion"))
    out("R2｜✅ 定位到在册那条：agent_id=%s version=%s" % (agent_id, live_version))

    src = json.load(open(os.path.join(REG, "acs-rereg-A-05BB.json"), encoding="utf-8"))
    src["version"] = live_version                       # 🔴 对齐平台那条，走 update 不走新建
    src["aic"] = aic
    src["endPoints"] = [
        {"url": rpc_url, "transport": "JSONRPC", "security": []},
        {"url": "amqps://wt.ioa.pub:5671/acps?inbox=inbox_%s" % aic,
         "transport": "AMQP", "security": [{"mtls": []}]},
    ]
    ts = time.strftime("%Y%m%d%H%M%S")
    live_path = os.path.join(HERE, "_scratch", "acs-rereg-live-%s.json" % ts)
    os.makedirs(os.path.dirname(live_path), exist_ok=True)
    json.dump(src, open(live_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    back = json.load(open(live_path, encoding="utf-8"))
    checks = ((back["aic"] == aic, "aic 不等于运行时那颗"),
              (back["version"] == live_version, "version 没对齐平台那条"),
              (back["endPoints"][0]["url"] == rpc_url, "JSONRPC 入口不等于仓内常量"),
              ("{" not in json.dumps(back["endPoints"]), "URL 里留了未插值占位符"))
    for cond, why in checks:
        if not cond:
            out("R3｜🔴 payload 回读不过：%s ⇒ REGISTER_R308_RC=3（没提交任何东西）" % why)
            return 3
    out("R3｜payload 已回读三件齐：%s（version=%s 与平台那条一致）" % (os.path.basename(live_path), live_version))

    rc4, txt4 = cli("agent", "save", "--acs-file", live_path, "--json")
    res4 = first_json(txt4) or {}
    action = str(res4.get("action") or "")
    out("R4｜agent save rc=%s action=%s" % (rc4, action or "（没解析出来）"))
    if rc4 != 0 or action != "updated":
        new_id = ""
        if isinstance(res4.get("agent"), dict):
            new_id = str(res4["agent"].get("id") or res4["agent"].get("agentId") or "")
        out("R4｜🔴 没走成 update（action=%s）。%s" % (action or "?",
            ("误建了一条新记录 id=%s ⇒ 要去控制台禁用/删除它，我没继续 submit" % new_id) if new_id else
            "输出没带 id，见下一行原文"))
        out("     原文尾部：%s" % txt4.strip()[-300:].replace("\n", " / "))
        return 3

    rc5, txt5 = cli("agent", "submit", "--agent-id", agent_id, "--json")
    res5 = first_json(txt5) or {}
    out("R5｜agent submit rc=%s 回执摘要=%s" % (rc5, json.dumps(res5, ensure_ascii=False)[:220]
                                          if res5 else txt5.strip()[:200]))
    if rc5 != 0:
        out("判读｜🔴 submit 没成 ⇒ REGISTER_R308_RC=3（记录已更新，但未进入审核；把这行给平台方看）")
        return 3

    time.sleep(8)
    rc6, txt6 = cli("agent", "check", "--acs-file", live_path, "--json")
    out("R6｜agent check rc=%s：%s" % (rc6, (txt6.strip()[:220] or "（空）").replace("\n", " / ")))
    # 公开 discovery 复看（不需要凭据）：平台是否已把新地址发出去
    try:
        p = subprocess.run([sys.executable, os.path.join(HERE, "wutong_probe.py")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=300, cwd=PKG)
        disc = (p.stdout or "") + (p.stderr or "")
    except Exception as e:  # noqa: BLE001
        disc = "（discovery 复看没跑成：%r）" % (e,)
    hit_new = rpc_url in disc
    hit_old = "sslip.io" in disc
    out("R6｜公开 discovery：含新地址=%s 含旧 sslip=%s" % (hit_new, hit_old))
    if hit_new and not hit_old:
        out("判读｜✅ 在册那条已就地更新并提交审核，discovery 已给出可达入口 ⇒ REGISTER_R308_RC=0")
        return 0
    out("判读｜⚠️ 已 save+submit 成功，但 discovery 还没反映新地址＝**等审核生效**（不是失败）"
        "⇒ REGISTER_R308_RC=4；过一会儿再跑一次这台的 R6，或跑 probe_r307_card_reach.py 复看")
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
