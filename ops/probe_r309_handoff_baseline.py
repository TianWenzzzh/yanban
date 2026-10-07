r"""轮 309 基线探针（只读）：队长交接文档里四件事的**现场读数**，取数在先、修法在后。

要量的是"哪一层在坏"，不是"我觉得该改什么"（systematic-debugging Phase 1）：
  T1 TLS 三臂（本机 → 公网 8443）：①SNI=sslip.io ②不带 SNI（IP 直连） ③SNI=IP
     —— 队长读数：带 sslip.io SNI 时 ClientHello 后被重置；不带 SNI 能收到证书。要复现并定位是
     **我们的代理**还是**链路上按 SNI 拦**（未备案域名）。
  T2 TLS 同三臂但**从服务器机内**打 127.0.0.1:8443 —— 机内通、外部红 ⇒ 拦在链路/云侧；机内也红 ⇒ 我们自己的服务。
  T3 运行时身份现读：`/health` 的 aic、`/.well-known/agent-card.json` 的 aic 与 endPoints。
  T4 平台侧现读（无凭据）：公开 discovery 里我们有几张卡、各自 aic/version/endPoints。
  T5 心跳上报缺口现证：读上报器容器的代码常量与它的实际行为（它到底转了哪些文件、发过哪些主题），
     并数共享卷里 `amp_heartbeat_*.jsonl` 的**行数与最后写入时间**（在写≠在报）。
  T6 账本调用方分布（谁在调我们，外部是否仍 0）。
退出码：0=六格都取到读数（**不代表任何一格是绿的**）；2=某格通道不成立。
只读承诺：不发写请求、不改配置、不重启；对 8443 只发 TLS ClientHello 与 GET /health。
"""
from __future__ import annotations

import importlib.util
import json
import os
import socket
import ssl
import struct
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
IP = "47.95.252.83"
SNI_HOST = "47.95.252.83.sslip.io"
PORT = 8443
DISCOVER = "https://wt.ioa.pub/discovery/acps-adp-v2/discover"


def out(s=""):
    print(s, flush=True)


def tls_arm(host_sni, label, host=IP, port=PORT):
    """返回 (结论, 详情)。host_sni=None ⇒ 不发 SNI。"""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        s = socket.create_connection((host, port), timeout=12)
    except Exception as e:  # noqa: BLE001
        return "TCP_FAIL", "%s: %s" % (type(e).__name__, str(e)[:90])
    try:
        ss = ctx.wrap_socket(s, server_hostname=host_sni) if host_sni else ctx.wrap_socket(s)
        peer = ss.getpeercert(binary_form=True)
        cn = ""
        try:
            der = ss.getpeercert()
            if der:
                for rdn in der.get("subject", ()):
                    for k, v in rdn:
                        if k == "commonName":
                            cn = v
        except Exception:  # noqa: BLE001
            pass
        ss.close()
        return "TLS_OK", "peer_der=%dB cn_tail=%s" % (len(peer or b""), (cn or "?")[-13:])
    except Exception as e:  # noqa: BLE001
        return "TLS_FAIL", "%s: %s" % (type(e).__name__, str(e)[:110])
    finally:
        try:
            s.close()
        except Exception:  # noqa: BLE001
            pass


def main() -> int:
    rc = 0
    out("T1｜本机 → 公网 8443 TLS 三臂（复现队长读数）")
    for sni, label in ((SNI_HOST, "SNI=sslip.io"), (None, "无 SNI（IP 直连）"), (IP, "SNI=IP")):
        verdict, detail = tls_arm(sni, label)
        out("   %-16s ⇒ %-9s %s" % (label, verdict, detail))

    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    host, key = ds.endpoint()
    out("T2｜目标机现读：" + ds.target())
    try:
        import paramiko
        c = paramiko.SSHClient()
        c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        c.connect(host, username="root", key_filename=key, timeout=40, banner_timeout=120, auth_timeout=90)
    except Exception as e:  # noqa: BLE001
        out("T2|🔴 SSH 通道不成立 %r" % (e,))
        return 2

    def r(cmd, to=90):
        _, so, se = c.exec_command(cmd, timeout=to)
        return so.read().decode("utf-8", "replace").strip(), se.read().decode("utf-8", "replace").strip()

    out("T2｜机内自打 127.0.0.1:8443（同三臂）")
    for sni, label in ((SNI_HOST, "SNI=sslip.io"), ("", "无 SNI")):
        cmd = ("timeout 12 openssl s_client -connect 127.0.0.1:%d %s -servername %s 2>&1 "
               "| openssl x509 -noout -subject 2>&1 | head -2" % (PORT, "", sni or "-noservername"))
        if sni:
            cmd = ("timeout 12 openssl s_client -connect 127.0.0.1:%d -servername %s 2>&1 "
                   "| openssl x509 -noout -subject 2>&1 | head -2" % (PORT, sni))
        else:
            cmd = ("(printf 'GET /health HTTP/1.0\\r\\n\\r\\n'; sleep 1) | timeout 12 openssl s_client "
                   "-connect 127.0.0.1:%d -quiet 2>&1 | head -3" % PORT)
        o, e = r(cmd)
        out("   %-16s ⇒ %s" % (label, (o or e).replace("\n", " / ")[:170]))

    o, _ = r("curl -s -m 10 http://127.0.0.1:8031/health")
    out("T3｜/health（机内 8031）：%s" % o[:220])
    o, _ = r("curl -s -m 10 http://127.0.0.1:8031/.well-known/agent-card.json")
    try:
        card = json.loads(o)
        out("T3｜运行时卡 aic=…%s version=%s endPoints=%s"
            % ((card.get("aic") or "")[-13:], card.get("version"),
               [e.get("url") for e in card.get("endPoints", [])]))
    except Exception:  # noqa: BLE001
        out("T3|🔴 卡片读不到：%s" % o[:160])
        rc = 2

    o, _ = r("docker exec yanban-amp-ship grep -n 'GLOB_PREFIX\\|TOPIC =' /ship/amp_ship_r308c.py | head -5")
    out("T5｜上报器实际转什么（代码常量现读）：\n   " + o.replace("\n", "\n   "))
    o, _ = r("cd /var/lib/docker/volumes/yanban_shared-logs/_data && "
             "for f in amp_heartbeat_*.jsonl; do printf '%s lines=%s bytes=%s last=%s\\n' "
             "\"$f\" \"$(wc -l < $f)\" \"$(stat -c %s $f)\" \"$(stat -c %y $f | cut -c1-19)\"; done")
    out("T5｜心跳文件在写吗（在写≠在报）：\n   " + o.replace("\n", "\n   "))
    o, _ = r("docker logs --tail 4 yanban-amp-ship 2>&1")
    out("T5｜上报器最近日志：\n   " + o.replace("\n", "\n   "))
    o, _ = r("docker logs --tail 3 yanban-selfcall 2>&1")
    out("T6｜自调回路最近日志：\n   " + o.replace("\n", "\n   "))

    _, so, _ = c.exec_command("cat /var/lib/docker/volumes/yanban_shared-logs/_data/amp_access_yanban-literature.jsonl", timeout=60)
    rows = [json.loads(l) for l in so.read().decode("utf-8", "replace").splitlines() if l.strip()]
    import collections
    cnt = collections.Counter(((x.get("body") or {}).get("caller") or {}).get("aic") or "unknown" for x in rows)
    out("T6｜literature 账本 %d 行，caller 分布：%s" % (len(rows), {k[-14:]: v for k, v in cnt.most_common()}))
    c.close()

    ctx = ssl.create_default_context()
    req = urllib.request.Request(DISCOVER,
        data=json.dumps({"type": "explicit", "query": "研伴 科研协作 文献检索", "limit": 20}).encode(),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=40, context=ctx) as resp:
            d = json.loads(resp.read().decode("utf-8", "replace"))
        acs_map = (d.get("result") or {}).get("acsMap") or {}
        mine = {a: v for a, v in acs_map.items() if "BNN2UD" in a}
        out("T4｜公开 discovery：研伴条目 %d 张" % len(mine))
        for a, v in mine.items():
            out("   aic=…%s version=%s active=%s" % (a[-13:], v.get("version"), v.get("active")))
            for e in v.get("endPoints", []):
                out("      %s" % e.get("url"))
    except Exception as e:  # noqa: BLE001
        out("T4|🔴 discovery 读不到 %r" % (e,))
        rc = 2

    out("判读｜六格读数取齐（T1—T6）；绿不绿看上面各行 ⇒ BASELINE_RC=%d" % rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
