r"""轮 308：把平台在册那条智能体的入口地址**就地更新**成实测可达的那条，然后提交审核。

前置：先跑 `login_r308.py`（凭据由你自己输入）。这台全程不打印 token/口令，只印身份与状态。

🔴 轮 308 按控制台实况改过一次口径（这里写的是**改后**的版本）：控制台「我的智能体」列表里
我们那颗同名并存着 1.0.0／1.2.0／1.3.0（已通过）与 1.1.0（已驳回），且 1.2.0/1.3.0 的处理意见是
「自动审核通过（规则 registry-a…）」、提交到处理只花 8 分钟 ⇒ **一个版本一条记录**就是这个平台改卡片的
正常路径。我第一版把 `agent save` 的"按 name+version 定位"当成"会污染出重复记录"，据此强制对齐
平台现有 version 走 update——前提错了，已改口：默认提交**新版本**（`YANBAN_NEW_VERSION`，当前 1.5.0），
同版本已存在时才走 update（幂等复跑用）。两条路都要求随后 submit 的是这一条自己的 agent_id。

判据（跑前写死，跑完不许改口径）：
  R1 只读列我的智能体（`agent list --json`）。列不出来 ⇒ RC=2（登录没成/权限不够，不是线上坏）。
  R2 在册定位：按 aic（从 `literature_partner.py` 现读，尾段 05BB）筛出我们那颗的全部版本并印出来；
     一条都没有 ⇒ RC=3 停手（这号下没有在册那颗，不猜要更新谁）。
  R3 payload：endPoints 的 JSONRPC 取仓内 `partner_base.PUBLIC_AIP_TLS_URL`（现读，不抄字面量）
     并**必须声明 mtls**（平台守规则：明文＋security 空会被原样退回 400），AMQP 收件箱按该 aic 插值，
     version＝目标版本；落 `_scratch/acs-rereg-live-<ts>.json`，回读逐件断言：aic 对、version 对、
     JSONRPC 地址等于常量、JSONRPC 带 security、ACS 里有 mtls 这个 scheme、目标版本要么不存在、
     要么已拿到它的 id、URL 无占位符。
  R4 `agent save` 的 `action` 必须是 `updated` 或 `created`（两个都是合法路径）；拿不到这条的
     agent_id ⇒ RC=3 且**不 submit**（记录已存在但没进审核，交回人点按钮或给我 id）。
  R5 `agent submit --agent-id <这一条的 id>` ⇒ 打印审核状态回执摘要。
  R6 公开 discovery 复看（不需要凭据）：读 `wutong_probe.py` 落盘的证据件，只认**我们这颗 aic** 的
     endPoints 里新地址是否已生效（屏幕上只打名字不打 URL，拿 stdout 比 URL 是一条永远假的判据）；
     还没生效 ⇒ RC=4 并明写"已提交，等自动审核/人工审核生效"，**不判成失败**。
退出码：0＝R1—R6 全过且 discovery 已更新｜2＝登录/权限不成立｜3＝定位不明或拿不到 id（停手交人）｜4＝已提交但尚未生效。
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


def _utf8_stdout():
    """同 login_r308：cmd 默认代码页 936 打不出 🔴/✅ 会崩，统一 UTF-8 ＋ errors=replace。"""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:  # noqa: BLE001
            pass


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
    tls_url = re.findall(r'^PUBLIC_AIP_TLS_URL\s*=\s*"([^"]+)"', pb, re.M)
    if not aic or not url or not tls_url:
        out("R0|🔴 现读 PARTNER_AIC / PUBLIC_RPC_URL / PUBLIC_AIP_TLS_URL 失败 ⇒ REGISTER_R308_RC=2")
        raise SystemExit(2)
    return aic[0], url[0], tls_url[0]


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
    _utf8_stdout()
    if not os.path.exists(CLI):
        out("R0|🔴 没找到 CLI %s ⇒ REGISTER_R308_RC=2" % CLI)
        return 2
    aic, rpc_url, tls_url = read_constants()
    out("R0｜运行时 aic 尾段=%s｜登记入口（mTLS）=%s｜另有一条给人和脚本的明文入口=%s"
        % (aic[-18:], tls_url, rpc_url))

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
    if not matched:
        out("R2｜🔴 按 aic 定位到 0 条 ⇒ REGISTER_R308_RC=3（这号下没有在册那颗，不猜要更新谁）")
        return 3
    versions = {str(field(r, "version", "agentVersion")) for r in matched}
    out("R2｜✅ 在册同名记录共 %d 条，版本集合=%s（这平台的形态＝一个版本一条记录，"
        "1.2.0/1.3.0 都是几分钟内自动审核通过 ⇒ 改卡片走**新版本**，不是原地改）"
        % (len(matched), sorted(versions)))
    # 🔴 轮 308 按控制台实况改口：早先这里强制"对齐平台那条的 version 以走 update"，
    #    前提错了（把新版本记录当成重复污染）。现在：新版本不存在 ⇒ 走 create（正常路径）；
    #    已存在同版本 ⇒ 走 update（幂等复跑用），两条路都要求随后 submit 的是**这一条**的 id。
    want_version = os.environ.get("YANBAN_NEW_VERSION", "1.5.0")
    same = [r for r in matched if str(field(r, "version", "agentVersion")) == want_version]
    agent_id = str(field(same[0], "id", "agentId", "agent_id")) if same else ""
    live_version = want_version
    out("R2｜目标版本=%s（%s）｜已存在的 agent_id=%s"
        % (want_version, "已存在⇒走 update" if same else "不存在⇒走 create", agent_id or "（新记录，save 后取）"))

    src = json.load(open(os.path.join(REG, "acs-rereg-A-05BB.json"), encoding="utf-8"))
    src["version"] = live_version                       # 新版本走 create、同名同版本走 update
    src["aic"] = aic
    src["endPoints"] = [
        {"url": tls_url, "transport": "JSONRPC", "security": [{"mtls": []}]},
        {"url": "amqps://wt.ioa.pub:5671/acps?inbox=inbox_%s" % aic,
         "transport": "AMQP", "security": [{"mtls": []}]},
    ]
    ts = time.strftime("%Y%m%d%H%M%S")
    live_path = os.path.join(HERE, "_scratch", "acs-rereg-live-%s.json" % ts)
    os.makedirs(os.path.dirname(live_path), exist_ok=True)
    json.dump(src, open(live_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    back = json.load(open(live_path, encoding="utf-8"))
    # 🔴 占位符只查 **URL 字符串**，别查 json.dumps 整段——dict 序列化本来就带大括号，
    #    那样写是一条**永远红**的坏判据（仓里 `tests2/test_partner_card_routes.py:74-75` 记着这个坑，
    #    我在这台新仪器上又犯了一次，R3 首跑就是被它挡住的）。
    urls = [str(e.get("url", "")) for e in back["endPoints"]]
    checks = ((back["aic"] == aic, "aic 不等于运行时那颗"),
              (back["version"] == live_version, "version 不等于目标版本"),
              (back["endPoints"][0]["url"] == tls_url, "JSONRPC 入口不等于仓内 PUBLIC_AIP_TLS_URL"),
              (bool(back["endPoints"][0].get("security")),
               "JSONRPC 入口没声明 mtls——平台会原样回 400 `endPoint must use mutualTLS security scheme`"),
              ("mtls" in (back.get("securitySchemes") or {}), "ACS 里没有名为 mtls 的 securityScheme"),
              (live_version not in versions or bool(agent_id), "目标版本已存在却没拿到它的 id"),
              (not any("{" in u for u in urls), "URL 里留了未插值占位符：%s" % urls))
    for cond, why in checks:
        if not cond:
            out("R3｜🔴 payload 回读不过：%s ⇒ REGISTER_R308_RC=3（没提交任何东西）" % why)
            return 3
    out("R3｜payload 回读逐件齐（共 %d 件）：%s（version=%s，现有版本=%s）"
        % (len(checks), os.path.basename(live_path), live_version, sorted(versions)))

    rc4, txt4 = cli("agent", "save", "--acs-file", live_path, "--json")
    res4 = first_json(txt4) or {}
    action = str(res4.get("action") or "")
    out("R4｜agent save rc=%s action=%s" % (rc4, action or "（没解析出来）"))
    if rc4 != 0 or action not in ("updated", "created"):
        out("R4｜🔴 save 没成（action=%s）。原文尾部：%s"
            % (action or "?", txt4.strip()[-300:].replace("\n", " / ")))
        return 3
    new_id = ""
    if isinstance(res4.get("agent"), dict):
        new_id = str(res4["agent"].get("id") or res4["agent"].get("agentId") or "")
    target_id = new_id or agent_id
    if not target_id:
        out("R4｜🔴 拿不到这条记录的 agent_id（save 回执没带 id）⇒ REGISTER_R308_RC=3，"
            "记录已存在但未 submit——去控制台点「提交审核」或告我 id")
        return 3
    out("R4｜✅ %s：agent_id=%s" % ("新建版本记录" if action == "created" else "原地更新", target_id))

    rc5, txt5 = cli("agent", "submit", "--agent-id", target_id, "--json")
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
    hit_new = hit_old = False
    our_urls: list[str] = []
    # 🔴 判据换过一次形状：原来写 `rpc_url in disc`（disc＝wutong_probe 的 stdout），但 discovery 复看
    # 只把**名字**打到屏幕上、URL 在它落盘的证据件里 ⇒ 那是一条永远假的判据，会把"已生效"也读成 RC=4。
    # 现在改成读那份证据件，并且只认**我们这颗 aic** 的 endPoints。
    m = re.search(r"证据已落盘：(\S+\.json)", disc)
    if m and os.path.exists(m.group(1)):
        ev = json.load(open(m.group(1), encoding="utf-8"))
        for a in ev.get("agents", []):
            if str(a.get("aic", "")).strip() == aic:
                our_urls += [u for u in (a.get("endPoints") or []) if u]
        hit_new = tls_url in our_urls
        hit_old = any("47.114.38.125" in u for u in our_urls)
    else:
        out("R6｜⚠️ 没取到 discovery 证据件（路径缺失或不存在）⇒ 这一格读数缺失，只能按'尚未生效'处理")
    out("R6｜公开 discovery：我们那颗在册 endPoints=%s｜含新地址=%s 含老机死路=%s"
        % (our_urls or "（发现结果里没有我们这颗 ⇒ 还没对外生效）", hit_new, hit_old))
    if hit_new and not hit_old:
        out("判读｜✅ 在册那条已就地更新并提交审核，discovery 已给出可达入口 ⇒ REGISTER_R308_RC=0")
        return 0
    out("判读｜⚠️ 已 save+submit 成功，但 discovery 还没反映新地址＝**等审核生效**（不是失败）"
        "⇒ REGISTER_R308_RC=4；过一会儿再跑一次这台的 R6，或跑 probe_r307_card_reach.py 复看")
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
