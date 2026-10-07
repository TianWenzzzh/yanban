r"""轮 307：卡是别人照着调的 ⇒ **卡上广告的地址必须从公网打得通**（现读，不读代码）。

为什么单独一台（`verify_r299_partner_bytes_live.py` 与 `check_cloud_drift.py` 都看不见这件事）：
那两台比的是"线上跑的是不是本地这份代码"。代码一致而**广告错地址**照样全绿——
而广告错地址的直接后果就是"没人调得进来、次数永远 0"：轮 306 之前 `PUBLIC_RPC_URL` 指着
老机那条被 ICP 按域名拦的 `https://47.114.38.125.sslip.io/rpc`（实测拿到 403 拦截页原文，未决 67），
任何照卡来的调用方第一发就撞死在那条死路上。

判据（跑前写死）：
  K0 目标机现读 `data_snapshot_r302.target()`；从**本机经公网** GET `http://<host>:8031/.well-known/agent-card.json`
     ⇒ 取不到卡 RC=2（通道没连上，不是线上坏）。
  K1 卡里每条 `transport=JSONRPC/HTTP` 的 endpoint 逐个从公网打一发协议层请求
     （`POST <url>`，空 body 就够——问的是"有没有人收"，不是"业务对不对"）：
     收到任何 JSON-RPC 信封（含 `-32700`）＝可达；TCP 连上却 TLS 握手被断/拿到 HTML 拦截页＝**不可达**，
     两者要分开印（成因不同，处置也不同：后者多半是备案/反代问题）。
     🔴 两条臂按 URL 选：`http://` 走明文；`https://` 走 **AIP 形状**（信任链＝平台 Agent CA 束、
     `CERT_REQUIRED` 保留、只关主机名那一维）——这张证书的 SAN 只有 `URI:acps://<AIC>` 没有 DNS/IP
     （未决 74(c)），拿默认档去打会把一条真通的地址读成死路（未决 75(b) 就是这条）。
  K2 卡上若出现**已知死路**（`sslip.io` 那条被拦的域名）⇒ 判红 RC=3，并印出是哪一条。
  K3 AMQP 那条只申报"卡上写了什么地址"，不去连（连它要用平台 MQ 凭据，属另一件事，别在这台里顺手做）。
  K4 逐条印出"卡上广告的 aic"与"运行时自报的 aic"（`GET :8031/health`）是否同一颗——
     不同颗就是未决 65 那层错位，调用方按卡验身份会判不匹配。这台只报事实不判红。
退出码：0＝所有广告的 HTTP 类端点都可达｜2＝取不到卡/通道不成立｜3＝有广告的端点打不通。
零改动：不写远端、不重启、不动登记材料。
"""
from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEAD_HINTS = ("sslip.io",)      # 已实测被 ICP 按域名拦掉的那族地址
TRUST = os.path.abspath(os.path.join(HERE, "..", "..", "code", "yanban-registry",
                                     "secrets", "certs", "r308_05BB_trust.pem"))


def out(s=""):
    print(s, flush=True)


def http_post_jsonrpc(url: str, body: bytes = b"{}", timeout: int = 15):
    """空 body 也能问出"有没有人收"：AIP 端点会回 `-32700 Parse error` 的 JSON-RPC 信封。

    🔴 返回体要**整份**交给判据（首跑踩过：这里先 `raw[:200]` 截断，判据再去 json.loads 那份截断件，
    于是一条好好回话的端点被判成"不可达"——仪器把被测物说错了比没测更糟）。
    打印时才截。
    """
    req = urllib.request.Request(url, data=body, method="POST",
                                headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return None, (type(e).__name__ + ": " + str(e))[:200].encode()


def mtls_post_jsonrpc(url: str, body: bytes = b"{}", timeout: int = 15):
    """AIP 那条 mTLS 入口的**正确打法**（未决 75(b) 要求先把这条臂装上，才谈得上把 8443 广告进卡）。

    为什么不能走默认档：AIC 证书的 SAN 只有 `URI:acps://<AIC>`、**没有 DNS/IP**（未决 74(c)），
    按浏览器那套主机名校验必失败 ⇒ 默认档会把一条真通的地址读成"打不通"。
    🔴 这里只关**主机名**这一维：`verify_mode=CERT_REQUIRED` 保留、信任链仍是平台 Agent CA 束
    （`code/yanban-registry/secrets/certs/r308_05BB_trust.pem`）——中间人没有 Agent CA 签的证书就过不了握手。
    这与"关掉验证"不是一回事，交接文档禁的是后者。
    """
    import ssl
    ctx = ssl.create_default_context(cafile=TRUST)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_REQUIRED
    req = urllib.request.Request(url, data=body, method="POST",
                                headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except Exception as e:  # noqa: BLE001
        return None, (type(e).__name__ + ": " + str(e))[:200].encode()


def main() -> int:
    import importlib.util
    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    host, _ = ds.endpoint()
    out("K0｜目标机现读：" + ds.target())

    card_url = "http://%s:8031/.well-known/agent-card.json" % host
    try:
        with urllib.request.urlopen(card_url, timeout=20) as r:
            card = json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        out("K0|🔴 取不到卡 %s（%r）⇒ CARD_RC=2（通道没连上，不读成线上坏）" % (card_url, e))
        return 2
    out("K0｜卡取到：%s｜version=%s active=%s" % (card.get("name"), card.get("version"), card.get("active")))

    bad, dead = [], []
    for e in card.get("endPoints") or []:
        url, tr = e.get("url") or "", e.get("transport")
        if any(h in url for h in DEAD_HINTS):
            dead.append(url)
            out("K2｜🔴 卡上广告着已知死路：%s" % url)
            continue
        if tr in ("JSONRPC", "HTTP", "HTTPS"):
            # 两条臂按 URL 选：https 那条必须走 AIP 的形状（Agent CA＋不验主机名），
            # 否则就是把一条真通的地址读成死路（未决 75(b) 记过这件事，本轮补的正是这条臂）。
            arm = mtls_post_jsonrpc if url.startswith("https://") else http_post_jsonrpc
            code, raw = arm(url)
            has_envelope = False
            try:
                has_envelope = str(json.loads(raw.decode("utf-8", "replace")).get("jsonrpc", "")) == "2.0"
            except Exception:  # noqa: BLE001 — 拿不到信封就是不可达，成因在上一行印
                pass
            ok = code is not None and has_envelope
            detail = ("回了合法 JSON-RPC 信封" if has_envelope
                      else (raw[:120].decode("utf-8", "replace") if raw else "无响应体"))
            out("K1｜打 %s（臂=%s）⇒ HTTP=%s｜返回：%s"
                % (url, "mTLS/AIP" if arm is mtls_post_jsonrpc else "明文", code, detail))
            out("    └ 判定：%s" % ("可达 ✅" if ok else "不可达 🔴（成因见上一行的返回体）"))
            if not ok:
                bad.append(url)
        elif tr == "AMQP":
            out("K3｜AMQP 那条只申报地址不连接（连它要平台 MQ 凭据）：%s" % url)

    # K4 卡的 aic 与运行时自报的 aic 是否同一颗
    try:
        with urllib.request.urlopen("http://%s:8031/health" % host, timeout=15) as r:
            health = json.loads(r.read().decode("utf-8", "replace"))
    except Exception:  # noqa: BLE001
        health = {}
    out("K4｜卡 aic=%s｜运行时自报 aic=%s｜同一颗=%s（不同颗＝未决 65 那层身份错位，这台只报事实）"
        % (card.get("aic"), health.get("aic"), card.get("aic") == health.get("aic")))

    if dead:
        out("判读｜🔴 卡上仍广告 %d 条已知死路 ⇒ CARD_RC=3" % len(dead))
        return 3
    if bad:
        out("判读｜🔴 广告的 HTTP 类端点有 %d 条打不通：%s ⇒ CARD_RC=3" % (len(bad), " ".join(bad)))
        return 3
    out("判读｜✅ 卡上每一条可打通的端点都实测可达，且没有广告已知死路 ⇒ CARD_RC=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
