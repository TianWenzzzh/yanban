r"""一次性读数：8443 的 TLS **数据面**（不是只握手）从公网通不通，用 Python 标准库 http.client。

为什么另开这一份：`probe_r308_tls_public.py` 的 P5 用 curl，首跑拿到
`curl: (35) Recv failure: Connection was reset`，而同一条链 Python 的 `ssl` 握手已通（P2/P3 CN 对）。
两把尺读数不同 ⇒ 必须先分清"数据面坏了"还是"curl 自己的 TLS 后端不兼容"——
真调用方是 `acps_sdk`（Python ssl），所以以 Python 面为准，curl 面只作旁证。

判线（跑前写死）：
  H1 Python GET /health 经 8443 ⇒ 200 且 JSON 里 agent==yanban-literature。
  H2 Python POST /rpc（get 一个不存在的 taskId）⇒ 体里含 -32001。
  H3 curl 同一条重跑一次，把 exit code 与 stderr 原文留着（归因用，不作为判决）。
退出码：0＝H1+H2 都过（8443 端到端可用作产品入口）｜3＝数据面不通（服务侧问题，不是规则）。
零改动：只发请求。
"""
from __future__ import annotations

import http.client
import json
import os
import re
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


def out(s=""):
    print(s, flush=True)


def partner_aic() -> str:
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    return re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)[0]


def ctx() -> ssl.SSLContext:
    c = ssl.create_default_context(cafile=TRUST)
    # 这张 AIC 证书 SAN 只有 URI:acps://<AIC>，没有 DNS/IP（未决 74(c)），主机名无从可验；
    # 身份改由 CA 链 + peer CN == 在册 AIC 两道共同保证，与 acps_sdk 默认档同一套规矩。
    c.check_hostname = False
    c.verify_mode = ssl.CERT_REQUIRED
    return c


def req(method: str, path: str, body: str | None = None) -> tuple[int, str]:
    conn = http.client.HTTPSConnection(SNI, PORT, context=ctx(), timeout=25)
    try:
        hdrs = {"Content-Type": "application/json"} if body else {}
        conn.request(method, path, body=body, headers=hdrs)
        r = conn.getresponse()
        return r.status, (r.read() or b"").decode("utf-8", "replace")
    finally:
        conn.close()


def main() -> int:
    aic = partner_aic()
    out("H0｜在册 AIC=%s｜目标=https://%s:%d" % (aic, SNI, PORT))
    ok = True
    try:
        st, txt = req("GET", "/health")
        out("H1｜Python GET /health ⇒ HTTP=%s｜%s" % (st, txt[:160]))
        ok &= (st == 200 and "yanban-literature" in txt)
    except Exception as e:  # noqa: BLE001
        out("H1|🔴 Python GET /health 异常 %r" % (e,))
        ok = False
    body = json.dumps({"jsonrpc": "2.0", "id": "p1", "method": "rpc", "params": {"command": {
        "type": "task-command", "id": "c1", "sentAt": "2026-10-06T12:00:00Z",
        "senderRole": "leader", "senderId": aic, "command": "get",
        "taskId": "nope-0000", "sessionId": "s"}}})
    try:
        st, txt = req("POST", "/rpc", body)
        out("H2｜Python POST /rpc ⇒ HTTP=%s｜%s" % (st, txt[:200]))
        ok &= "-32001" in txt
    except Exception as e:  # noqa: BLE001
        out("H2|🔴 Python POST /rpc 异常 %r" % (e,))
        ok = False
    p = subprocess.run(["curl", "-sS", "-m", "25", "--cacert", TRUST,
                        "--resolve", "%s:%d:%s" % (SNI, PORT, IP),
                        "-o", os.devnull, "-w", "%{http_code}",
                        "https://%s:%d/health" % (SNI, PORT)],
                       capture_output=True, text=True)
    out("H3｜旁证 curl（/health）⇒ exit=%s stdout=%s stderr=%s"
        % (p.returncode, (p.stdout or "").strip()[:20], (p.stderr or "").strip()[:160]))
    out("判读｜%s ⇒ TLS_DATA_RC=%s" % ("✅ Python 面端到端通（8443 可登记）" if ok
                                     else "🔴 数据面不通，先别登记", 0 if ok else 3))
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main())
