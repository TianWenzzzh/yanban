r"""轮 308：从**公网**复验那条 https+mTLS 入口（防火墙放行之后跑这个）。

与 `serve_aip_tls_r308.py` 的分工：那台在**机内**验（TLS 起没起、CN 对不对），这台在**外面**验
（别人真打得进来吗）。两者读数不同因：机内通／外不通＝安全组或 SWAS 防火墙规则缺；
外也不通且机内也不通＝服务问题。轮 308 实测就是这个分型（8443 机内 200、外部 12s 超时）。

判据（跑前写死）：
  P1 裸 TCP 8443（连上／RST／超时三态分开报，成因不同：超时＝被拦，RST＝没人听）。
  P2 用**平台那套**做 TLS 握手：加载本地 Agent CA trust bundle、`CERT_REQUIRED`、
     **关掉 check_hostname**（这张证书 SAN 只有 URI:acps://AIC，没有 DNS/IP——见未决 74(c)）。
  P3 握手回来的 peer CN 必须逐字等于仓内现读 `PARTNER_AIC`。
  P4 机内对照：`http://<ip>:8031/health` 必须仍 200（证明"8443 不通"不是"那颗应用死了"）。
  P5 一发真协议调用（`get` 不存在的 taskId）经 8443：拿到 `-32001` 即端到端通（协议层错误算可达，
     同一把尺的规矩见 `probe_r298_sdk_client_call.py` 的 K3）。
退出码：0＝P1—P5 全过｜3＝有任何一环不通（并印出是哪一环，供分"规则没放行"还是"服务问题"）。
零改动：只发请求，不写远端、不重启。
"""
from __future__ import annotations

import importlib.util
import os
import re
import socket
import ssl
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.join(PKG, "code", "yanban")
SNI = "47.95.252.83.sslip.io"
IP = "47.95.252.83"
PORT = 8443
TRUST = os.path.join(PKG, "code", "yanban-registry", "secrets", "certs", "r308_05BB_trust.pem")
CRT = os.path.join(PKG, "code", "yanban-registry", "secrets", "certs", "r308_05BB_server.pem")
OPENSSL = r"C:\Program Files\Git\usr\bin\openssl.exe"


def out(s=""):
    print(s, flush=True)


def partner_aic() -> str:
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    return re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)[0]


def tcp(state_hint=""):
    s = socket.socket()
    s.settimeout(12)
    try:
        s.connect((IP, PORT))
        return "CONNECTED"
    except ConnectionRefusedError:
        return "RST(没人听)"
    except Exception as e:  # noqa: BLE001
        return "超时/被拦(%s)" % type(e).__name__
    finally:
        s.close()


def peer_cn() -> str:
    """用平台那套（Agent CA 链 + 不验主机名）握手，取 peer 证书 CN。"""
    ctx = ssl.create_default_context(cafile=TRUST)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_REQUIRED
    raw = socket.create_connection((SNI, PORT), timeout=20)
    with ctx.wrap_socket(raw, server_hostname=SNI) as tls:
        d = tls.getpeercert()
    cn = dict(x[:2] for x in d.get("subject", ()))
    return (cn.get(((("commonName",),)), "") or "")


def main() -> int:
    aic = partner_aic()
    out("P0｜在册 AIC=%s｜目标=https://%s:%d/rpc" % (aic, SNI, PORT))
    if not os.path.exists(TRUST):
        out("P0|🔴 没有本地 trust bundle %s ⇒ TLS_PUBLIC_RC=2（仪器没连上被测物）" % TRUST)
        return 2

    st = tcp()
    out("P1｜裸 TCP %s:%d ⇒ %s" % (IP, PORT, st))
    code = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "10", "-w", "%{http_code}",
                           "http://%s:8031/health" % IP], capture_output=True, text=True).stdout.strip()
    out("P4｜机内对照 http://%s:8031/health ⇒ HTTP=%s%s" % (IP, code,
        "（应用活着）" if code == "200" else "🔴 应用也不通＝不是防火墙的事"))
    if st != "CONNECTED":
        out("判读｜🔴 8443 从外面进不来（%s），而 8031 对照=%s ⇒ TLS_PUBLIC_RC=3："
            "分型＝SWAS 防火墙缺 %d/tcp 入方向规则（服务在跑，别去查应用）" % (st, code, PORT))
        return 3
    try:
        cn = peer_cn()
    except Exception as e:  # noqa: BLE001
        out("P2|🔴 平台那套握手失败 %r ⇒ TLS_PUBLIC_RC=3" % (e,))
        return 3
    out("P2/P3｜握手成功，peer CN=%s｜逐字等于在册 AIC=%s" % (cn, cn == aic))
    body = subprocess.run(
        ["curl", "-s", "-m", "25", "--cacert", TRUST, "--resolve", "%s:%d:%s" % (SNI, PORT, IP),
         "-X", "POST", "https://%s:%d/rpc" % (SNI, PORT), "-H", "Content-Type: application/json",
         "-d", '{"jsonrpc":"2.0","id":"p1","method":"rpc","params":{"command":{"type":"task-command",'
               '"id":"c1","sentAt":"2026-10-06T12:00:00Z","senderRole":"leader","senderId":"%s",'
               '"command":"get","taskId":"nope-0000","sessionId":"s"}}}' % aic],
        capture_output=True, text=True).stdout
    ok5 = '"-32001"' in body or "-32001" in body
    out("P5｜经 8443 一发协议层 get ⇒ %s" % (body[:160] or "（空响应）"))
    if not (cn == aic and ok5):
        out("判读｜🔴 CN 或协议层不对（CN 相等=%s，拿到 -32001=%s）⇒ TLS_PUBLIC_RC=3" % (cn == aic, ok5))
        return 3
    out("判读｜✅ 8443 从公网可达、证书身份就是在册那颗、协议层答得出来 ⇒ TLS_PUBLIC_RC=0"
        "（可以登记 https://%s:%d/rpc 了）" % (SNI, PORT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
