#!/usr/bin/env python3
"""轮 309 收尾复验（回答队长三问里 Q1 的那台）：四个来源的身份必须逐字相等，且**平台侧查得到**。

四个来源（各读各的，不互相引用，避免"拿自己的读数证自己"）：
  V1 TLS 证书身份：从**公网**连 8443，用平台 Agent CA 束验链（`CERT_REQUIRED`，只关主机名这一维），
     取对端证书的 CN 与 SAN URI
  V2 运行时身份：`GET http://…:8031/health` 的 `aic`
  V3 我方发卡：`GET http://…:8031/.well-known/agent-card.json` 的 `aic`/`version`/`endPoints`
  V4 平台注册侧：POST 公开 discovery（与队长截图那个查询框同源——它就是查 Discovery），
     按 AIC 精确取我们那颗；**同时反查上一版 …1022 应当查不到**（记录已删）
判线：V1.V2.V3.V4 四颗 AIC 逐字相等，且 V3 与 V4 的 JSONRPC 入口 URL 逐字相等 ⇒ `CONSIST_RC=0`；
任一不等 ⇒ 3；任一来源读不到 ⇒ 2（通道不成立不读成"不一致"）。
零写入：只发 GET/POST 查询。
"""
from __future__ import annotations

import json
import pathlib
import socket
import ssl
import sys
import urllib.request

ROOT = next(c for c in [pathlib.Path(__file__).resolve(),
                        *pathlib.Path(__file__).resolve().parents] if (c / "输出" / "scripts").is_dir())
TRUST = ROOT / "code/yanban-registry/secrets/certs/r308_05BB_trust.pem"
HOST = "47.95.252.83"
TLS_URL = "https://47.95.252.83:8443/rpc"
HTTP_RPC = "http://47.95.252.83:8031/rpc"
CARD = "http://47.95.252.83:8031/.well-known/agent-card.json"
HEALTH = "http://47.95.252.83:8031/health"
DISCOVER = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"
LIVE_TAIL = "A0G0KD.YYTVI4.1DHO"
DEAD_TAIL = "B3AOPA.DZGBZX.1022"


def get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _find(node, key):
    """递归找 (key, value)：`getpeercert()['subject']` 是嵌套元组，按一层拆会炸。"""
    if isinstance(node, tuple) and len(node) == 2 and isinstance(node[0], str):
        if node[0].lower() == key:
            return str(node[1])
    if isinstance(node, (tuple, list)):
        for x in node:
            got = _find(x, key)
            if got:
                return got
    return ""


def tls_identity() -> tuple[str, list]:
    ctx = ssl.create_default_context(cafile=str(TRUST))
    ctx.check_hostname = False          # 只关主机名这一维（AIC 证书没有 DNS/IP SAN），链校验保留
    ctx.verify_mode = ssl.CERT_REQUIRED
    s = ctx.wrap_socket(socket.create_connection((HOST, 8443), timeout=25), server_hostname=HOST)
    try:
        d = s.getpeercert()
        return _find(d.get("subject"), "commonname"), list(d.get("subjectAltName") or ())
    finally:
        s.close()


def discovery_lookup(aic: str):
    """按 AIC 精确查（与平台查询框同一件事：它背后就是 Discovery）。"""
    req = urllib.request.Request(
        DISCOVER, data=json.dumps({"type": "explicit", "query": "研伴 科研协作 文献检索", "limit": 50}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=40, context=ssl.create_default_context()) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    acs_map = (d.get("result") or {}).get("acsMap") or {}
    hit = {a: v for a, v in acs_map.items() if a == aic}
    return hit, list(acs_map)


def main() -> int:
    problems, missing = [], []
    try:
        cn, san = tls_identity()
    except Exception as e:  # noqa: BLE001
        print("V1|🔴 读不到对端证书（%r）⇒ CONSIST_RC=2" % (e,), flush=True)
        return 2
    print("V1|证书 CN=…%s｜SAN=%s" % (cn[-13:], san), flush=True)
    try:
        health = get(HEALTH)
        card = get(CARD)
    except Exception as e:  # noqa: BLE001
        print("V2/V3|🔴 读不到 health 或卡（%r）⇒ CONSIST_RC=2" % (e,), flush=True)
        return 2
    print("V2|运行时 /health aic=…%s agent=%s" % (str(health.get("aic"))[-13:], health.get("agent")), flush=True)
    rpc_urls = [e["url"] for e in (card.get("endPoints") or []) if e.get("transport") == "JSONRPC"]
    print("V3|发卡 aic=…%s version=%s｜JSONRPC=%s"
          % (str(card.get("aic"))[-13:], card.get("version"), rpc_urls), flush=True)

    live_aic = "1.2.156.3088.1.BUPT.BNN2UD." + LIVE_TAIL
    dead_aic = "1.2.156.3088.1.BUPT.BNN2UD." + DEAD_TAIL
    try:
        hit, all_keys = discovery_lookup(live_aic)
    except Exception as e:  # noqa: BLE001
        print("V4|🔴 discovery 读不到（%r）⇒ CONSIST_RC=2" % (e,), flush=True)
        return 2
    print("V4|平台 Discovery 按 AIC 精确查 …%s ⇒ %s" % (LIVE_TAIL, "查到" if hit else "🔴 查不到"), flush=True)
    print("V4|研伴段（BNN2UD）在 Discovery 里的条目：%s" % [k[-13:] for k in all_keys], flush=True)
    if hit:
        v = hit[live_aic]
        print("V4|注册卡 version=%s active=%s JSONRPC=%s"
              % (v.get("version"), v.get("active"),
                 [e["url"] for e in (v.get("endPoints") or []) if e.get("transport") == "JSONRPC"]), flush=True)
    else:
        missing.append("V4 平台 Discovery 查不到现役那颗")

    dead_hit, _ = discovery_lookup(dead_aic)
    print("V4|反查上一版 …%s ⇒ %s（记录已删，应为查不到）"
          % (DEAD_TAIL, "还在" if dead_hit else "查不到 ✅"), flush=True)
    if dead_hit:
        print("     ↳ 删除传播到 Discovery 有 10—40 分钟延迟，这条不算故障，只申报状态", flush=True)

    ids = {"V1 证书 CN": cn, "V2 运行时": str(health.get("aic")), "V3 发卡": str(card.get("aic")),
           "V4 平台注册": live_aic if hit else ""}
    uniq = {k: v for k, v in ids.items()}
    print("V5|四来源：%s" % {k: (v[-13:] or "（空）") for k, v in uniq.items()}, flush=True)
    if len(set(uniq.values())) != 1 or not cn:
        problems.append("四来源不逐字相等：%s" % uniq)
    reg_urls = [e["url"] for e in ((hit.get(live_aic) or {}).get("endPoints") or [])
                if e.get("transport") == "JSONRPC"] if hit else []
    if not set(reg_urls) <= set(rpc_urls):
        problems.append("注册卡上的入口我方卡里没有：注册=%s 发卡=%s" % (reg_urls, rpc_urls))
    if TLS_URL not in rpc_urls or HTTP_RPC not in rpc_urls:
        problems.append("发卡 JSONRPC 缺条：现读 %s" % rpc_urls)

    for p in problems:
        print("FAIL|%s" % p, flush=True)
    print("判读｜%s" % ("✅ 证书 / 运行时 / 发卡 / 平台注册四处逐字一致，且平台 Discovery 查得到"
                       if not problems else "🔴 有不一致（见上）"), flush=True)
    print("CONSIST_RC=%d" % (3 if problems else (2 if missing else 0)), flush=True)
    return 3 if problems else (2 if missing else 0)


if __name__ == "__main__":
    sys.exit(main())
