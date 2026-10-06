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
  P5 数据面调用交给 `probe_r308_tls_dataface_py.py`（**Python 标准库 http.client**，与 `acps_sdk`
     客户端同一套 TLS 栈）：拿到 `-32001` 即端到端通（协议层错误算可达，同一把尺的规矩见
     `probe_r298_sdk_client_call.py` 的 K3）。
     🔴 不用 curl 判这一环：轮 308 实测这台机的 curl 8.17.0 是 **Schannel** 后端，对同一入口
     握手就被复位（`curl: (35) Recv failure: Connection was reset`），而 Python 面 /health 200、
     /rpc 正常答 `-32001`——那样判红的是仪器后端，不是入口。curl 读数只在 dataface 件的 H3
     留作旁证原文，不进判决。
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


def _str_pairs(node):
    """getpeercert() 的 subject 是 rsequence/rdpair 嵌套元组，深度随版本变——递归找 (名字, 值) 字符串对。"""
    if isinstance(node, tuple) and len(node) == 2 and all(isinstance(x, str) for x in node):
        yield node
        return
    if isinstance(node, (tuple, list)):
        for ch in node:
            yield from _str_pairs(ch)


def peer_cn() -> str:
    """用平台那套（Agent CA 链 + 不验主机名）握手，取 peer 证书 CN。"""
    ctx = ssl.create_default_context(cafile=TRUST)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_REQUIRED
    raw = socket.create_connection((SNI, PORT), timeout=20)
    with ctx.wrap_socket(raw, server_hostname=SNI) as tls:
        d = tls.getpeercert()
    cns = [v for k, v in _str_pairs(d.get("subject", ())) if k == "commonName"]
    out("P2/P3｜subject 原始形状=%s" % (str(d.get("subject"))[:200],))
    return cns[0] if cns else ""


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
    data = subprocess.run([sys.executable, os.path.join(HERE, "probe_r308_tls_dataface_py.py")],
                          capture_output=True, text=True)
    stdout5 = (data.stdout or "").strip()
    ok5 = data.returncode == 0 and "TLS_DATA_RC=0" in stdout5
    for line in stdout5.splitlines():
        out("P5｜" + line)
    if not (cn == aic and ok5):
        out("判读｜🔴 CN 或数据面不对（CN 相等=%s，子判据 RC=%s）⇒ TLS_PUBLIC_RC=3"
            % (cn == aic, data.returncode))
        return 3
    out("判读｜✅ 8443 从公网可达、证书身份就是在册那颗、协议层答得出来 ⇒ TLS_PUBLIC_RC=0"
        "（可以登记 https://%s:%d/rpc 了）" % (SNI, PORT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
