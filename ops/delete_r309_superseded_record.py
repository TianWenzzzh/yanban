#!/usr/bin/env python3
"""轮 309：删除已被取代的 1.5.0（…1022）登记记录——去 discovery 里那张死路卡（用户已拍板）。

护栏（跑前写死，一条不满足就什么都不做）：
  X0 登录态活着：`agent list` 只读问一次（401 ⇒ RC=2）。
  X1 从公开 discovery 取回 1.5.0 那张卡，逐字存 `输出/证据/轮309/discovery_1022_原卡.json`（证据先于动作）。
  X2 目标必须是 **version==1.5.0 且 aic 尾==A.DZGBZX.1022**，并且名下确实存在 1.5.1/…1DHO（现役那颗）——
     两者任一不成立 ⇒ RC=2 不删。🔴 删错那颗＝把在用的身份删掉，而平台删除会触发该 AIC 证书吊销。
  X3 现役链必须先证实不依赖 1022：公开 8443 的 peer CN 现读==…1DHO（迁移后 A1/A2 已证，这里再读一次）。
  X4 `agent delete --acs-file`（载荷＝X1 取回的那张卡原样）⇒ rc=0 才算删成；随后 `agent list` 复问。
零凭据：不读不打印 token；载荷里没有私钥。删除传播到 discovery 有 10—40 分钟延迟（实测），
所以"删完立刻还在"不等于失败——观察台＝`wait_r309_oldcard_gone.py`。
"""
from __future__ import annotations

import json
import os
import ssl
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
CLI = os.path.join(PKG, "code", "ACPs-community", "acps-cli", ".venv", "Scripts", "acps-cli.exe")
CONFIG = os.path.join(PKG, "code", "yanban-registry", "acps-cli.toml")
EVID = os.path.join(PKG, "输出", "证据", "轮309")
PULLED_OLD = os.path.join(EVID, "discovery_1022_原卡.json")
PAYLOAD = os.path.join(HERE, "_scratch", "r309_delete_150_acs.json")
DISCOVER = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"
OLD_TAIL, LIVE_TAIL = "A.DZGBZX.1022", "D.YYTVI4.1DHO"
TLS_URL = "https://47.95.252.83:8443/rpc"
TRUST = os.path.join(PKG, "code", "yanban-registry", "secrets", "certs", "r308_05BB_trust.pem")


def out(s=""):
    print(s, flush=True)


def cli(*args, timeout=180):
    p = subprocess.run([CLI, "--config", CONFIG, *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout,
                       cwd=os.path.dirname(CONFIG))
    return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()


def discovery_cards() -> dict:
    req = urllib.request.Request(DISCOVER,
                                 data=json.dumps({"type": "explicit", "query": "研伴 科研协作 文献检索",
                                                  "limit": 20}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=40, context=ssl.create_default_context()) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    return {a: v for a, v in ((d.get("result") or {}).get("acsMap") or {}).items() if "BNN2UD" in a}


def _find_cn(node):
    """递归找 ('commonName', v)：`getpeercert()['subject']` 是**嵌套元组**
    `(((('commonName', 'x'),), (('organizationName', 'y'),)),)`，
    按一层拆会炸（轮 308b 同一坑：`dictionary update sequence element #0 has length 10`）。"""
    if isinstance(node, tuple) and len(node) == 2 and isinstance(node[0], str):
        if node[0].lower() == "commonname":
            return str(node[1])
    if isinstance(node, (tuple, list)):
        for x in node:
            got = _find_cn(x)
            if got:
                return got
    return ""


def peer_cn() -> str:
    import socket
    ctx = ssl.create_default_context(cafile=TRUST)
    ctx.check_hostname = False          # 只关主机名这一维（AIC 证书没有 DNS/IP SAN），链校验保留
    ctx.verify_mode = ssl.CERT_REQUIRED
    host = TLS_URL.split("//", 1)[1].split("/", 1)[0].split(":")[0]
    port = int(TLS_URL.rsplit(":", 1)[1].split("/")[0])
    s = ctx.wrap_socket(socket.create_connection((host, port), timeout=20), server_hostname=host)
    try:
        return _find_cn(s.getpeercert().get("subject"))
    finally:
        s.close()


def main() -> int:
    rc, txt = cli("agent", "list", "--json", timeout=120)
    if rc != 0:
        out("X0|🔴 登录态不成立（%s）⇒ 不删 ⇒ DELETE_RC=2" % (txt.splitlines()[-1][:120] if txt else ""))
        return 2
    out("X0|登录态活着 ✓")

    cards = discovery_cards()
    old = next((v for a, v in cards.items() if a.endswith(OLD_TAIL)), None)
    live = next((v for a, v in cards.items() if a.endswith(LIVE_TAIL)), None)
    out("X1|discovery 现读：1.5.0 在=%s 1.5.1 在=%s" % (bool(old), bool(live)))
    if old is None:
        out("X1|1.5.0 那张已经不在 discovery（可能已删或已过期）⇒ 无需动作 ⇒ DELETE_RC=0")
        return 0
    os.makedirs(EVID, exist_ok=True)
    with open(PULLED_OLD, "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False, indent=2)
    out("X1|原卡已存证：%s" % os.path.relpath(PULLED_OLD, PKG))

    if not live:
        out("X2|🔴 现役 1.5.1 那张不在 discovery ⇒ 现在删 1.5.0 会让我们一张卡都不剩 ⇒ DELETE_RC=2")
        return 2
    if str(old.get("version")) != "1.5.0" or str(old.get("aic", "")).endswith(OLD_TAIL) is False:
        out("X2|🔴 取回的卡不是期望那颗（version=%s aic=…%s）⇒ DELETE_RC=2"
            % (old.get("version"), str(old.get("aic"))[-13:]))
        return 2
    out("X2|目标逐条对上：name=%s version=%s aic=…%s｜现役=aic …%s/%s"
        % (old.get("name"), old.get("version"), str(old.get("aic"))[-13:],
           str(live.get("aic"))[-13:], live.get("version")))

    cn = peer_cn()
    out("X3|公开 8443 现读 peer CN=…%s（必须==现役那颗，否则说明还有东西依赖 1.5.0）" % cn[-13:])
    if not cn.endswith(LIVE_TAIL):
        out("X3|🔴 线上证书还不是现役那颗 ⇒ 不删 ⇒ DELETE_RC=2")
        return 2

    os.makedirs(os.path.dirname(PAYLOAD), exist_ok=True)
    with open(PAYLOAD, "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False)
    rc, txt = cli("agent", "delete", "--acs-file", PAYLOAD, "--json", timeout=240)
    out("X4|delete rc=%s｜回执（截 300 字，不含凭据）：%s" % (rc, txt.replace("\n", " / ")[:300]))
    if rc != 0:
        out("X4|🔴 删除没成 ⇒ DELETE_RC=3")
        return 3
    rc2, txt2 = cli("agent", "list", "--json", timeout=120)
    gone_hint = OLD_TAIL not in txt2 and LIVE_TAIL in txt2
    out("X4|复问名下记录：1.5.0 已不在列表=%s（CLI 侧 status=deleted 时也算过）" % gone_hint)
    out("判读｜✅ 已删 1.5.0（…1022）这张死路卡；discovery 移除有 10—40 分钟延迟，观察台＝"
        "wait_r309_oldcard_gone.py ⇒ DELETE_RC=0" if rc2 == 0 else "DELETE_RC=3")
    return 0 if rc2 == 0 else 3


if __name__ == "__main__":
    sys.exit(main())
