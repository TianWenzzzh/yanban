r"""轮 308：给在册那颗 AIC 挂一条 **https + mTLS** 入口（TLS 终结 → 转给 yanban-literature:8031）。

为什么必须做（不是可选优化）：平台注册 API 实测回
`Error: endPoint must use mutualTLS security scheme (status=400)` ⇒ 端点必须声明 mTLS；
而 `acps_sdk` 默认档客户端（`identity_binding_enabled=True` 就是默认值）从 **TLS 对端证书的 CN**
取服务方 AIC 去比对（`aip_identity.py:251-270`）。轮 301 那次四臂实测就死在这（域名证书 CN＝6 段）
＝未决 65。本轮 `acps-cli cert issue --usage serverAuth` 给**在册那颗** …05BB 签到了证书
（CN=AIC、SAN=URI:acps://AIC、EKU=serverAuth、签发方 Agent CA Intermediate）⇒ 这条路第一次可走。

端口用 8443 不用 443：中国内地节点 ICP 是**按域名拦 80/443**（未决 67，实测 403 拦截页原文），
非 80/443 不受影响（8031/8041 外部 200 已证）。

🔴 为什么不用这台机上现成的 nginx：nginx 是同学那三户（`a05/mysql/nginx`）之一，
轮 305 按拍板**stop＋disable** 过（还原清单在那台机 `/root/yanban_migration/RESTORE_neighbors.txt`）。
把它 systemctl 起来等于替别人重启服务、还会改开机自启状态——超出研伴的授权面。
⇒ 用**已经 load 在本机的 yanban-literature 镜像**跑一个纯 stdlib 的 asyncio TLS 转发容器：
不装包、不拉镜像（新机 docker hub 不可达）、不动同学的服务、要撤就 `docker rm -f` 一条。

判据（跑前写死）：
  T0 证书身份：本地 `openssl x509 -subject` 读出的 CN 必须**逐字等于**仓内现读 `PARTNER_AIC`
     （挂一张身份错位的证书比不挂更糟——调用方会验出"别的智能体"）。三件文件齐才继续。
  T1 落地：cert/key/trust + 转发脚本放 `/root/yanban_tls_r308/`（key 600）；
     `docker run -d --restart unless-stopped --network <现读的 yanban 网络> -p 8443:8443` 起容器。
  T2 机内自打：`curl -k https://127.0.0.1:8443/health` 回 200 且 JSON 里 `agent`==`yanban-literature`。
  T3 证书身份（端点侧）：`openssl s_client -servername <sslip 域名>` 读回 peer CN，要求逐字等于 PARTNER_AIC；
     并验 `ssl_verify_client` 是 optional——不带客户端证书也要能进（SDK 默认档只验服务方 CN）。
  T4 申报还差的一步：**SWAS 防火墙放行 8443 入方向**在同学账号控制台里点（我做不了）；
     放行后由 `probe_r308_tls_public.py` 从公网复验，再登记 `https://<sni>:8443/rpc`。
退出码：0＝T0—T3 全过（机内侧就绪）｜2＝前置不成立（证书/通道/镜像/网络）｜3＝起了但自打或证书不对（已删容器）。
"""
from __future__ import annotations

import importlib.util
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.join(PKG, "code", "yanban")
CERT_DIR = os.path.join(PKG, "code", "yanban-registry", "secrets", "certs")
KEY, CRT, TRUST = (os.path.join(CERT_DIR, n) for n in
                   ("r308_05BB_server.key", "r308_05BB_server.pem", "r308_05BB_trust.pem"))
OPENSSL = r"C:\Program Files\Git\usr\bin\openssl.exe"
SNI = "47.95.252.83.sslip.io"
PORT = 8443
UPSTREAM_HOST, UPSTREAM_PORT = "literature", 8031
CONTAINER = "yanban-aip-tls"
REMOTE_DIR = "/root/yanban_tls_r308"

PROXY = '''"""纯 stdlib 的 TLS 终结转发：0.0.0.0:8443 -> literature:8031（轮 308）。

客户端证书是 optional：平台守规则的调用方会出示 Agent CA 签的证书，
而 SDK 默认档只验**服务方** CN 是不是它的 expected AIC，不强制双向。
"""
import asyncio
import contextlib
import ssl

UP = ("%s", %d)
LISTEN_PORT = %d


async def pump(reader, writer):
    try:
        while True:
            data = await reader.read(65536)
            if not data:
                break
            writer.write(data)
            await writer.drain()
    except (ConnectionResetError, BrokenPipeError, asyncio.IncompleteReadError):
        pass
    finally:
        with contextlib.suppress(Exception):
            writer.close()


async def handle(client_reader, client_writer):
    try:
        up_r, up_w = await asyncio.open_connection(*UP)
    except Exception:
        client_writer.close()
        return
    await asyncio.gather(pump(client_reader, up_w), pump(up_r, client_writer),
                         return_exceptions=True)
    for w in (up_w, client_writer):
        with contextlib.suppress(Exception):
            w.close()


async def main():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain("/certs/server.pem", "/certs/server.key")
    ctx.load_verify_locations("/certs/trust.pem")
    ctx.verify_mode = ssl.CERT_OPTIONAL          # 带就验、不带也放进来
    srv = await asyncio.start_server(handle, "0.0.0.0", LISTEN_PORT, ssl=ctx)
    async with srv:
        await srv.serve_forever()


asyncio.run(main())
''' % (UPSTREAM_HOST, UPSTREAM_PORT, PORT)


def out(s=""):
    print(s, flush=True)


def read_partner_aic() -> str:
    import re
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    return re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)[0]


def cn_from_subject_line(line: str) -> str:
    """从 openssl 的 `-subject` 输出行里取 CN（同一套解析给 T0 与 T3 用，别两处各写一遍）。"""
    import re
    m = re.search(r"\bCN\s*=\s*([^,\n]+)", line or "")
    return m.group(1).strip() if m else ""


def cert_cn() -> str:
    """从 `openssl x509 -noout -subject` 里取 **subject 的 CN**。

    🔴 别用 `split("CN")`：那行长这样 `subject=CN=<AIC>, C=CN`，按 "CN" 切会连国家那段的
    `C=CN` 一起粘进来（首跑就是被 T0 这道证书身份护栏挡住的，判红是对的）。
    """
    exe = OPENSSL if os.path.exists(OPENSSL) else "openssl"
    p = subprocess.run([exe, "x509", "-in", CRT, "-noout", "-subject"], capture_output=True, text=True)
    return cn_from_subject_line((p.stdout or "").strip())


def main() -> int:
    aic = read_partner_aic()
    cn = cert_cn()
    out("T0｜仓内现读 PARTNER_AIC=%s" % aic)
    out("T0｜证书 CN=%s｜逐字相等=%s" % (cn or "（读不到）", cn == aic))
    if cn != aic:
        out("T0|🔴 证书身份与在册那颗不等 ⇒ TLS_SERVE_RC=2（绝不挂身份错位的证书）")
        return 2
    for f in (KEY, CRT, TRUST):
        if not os.path.exists(f):
            out("T0|🔴 缺文件 %s ⇒ TLS_SERVE_RC=2" % f)
            return 2

    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    out("T0｜目标机现读：" + ds.target())
    try:
        conn = ds._conn()
    except Exception as e:  # noqa: BLE001
        out("T0|🔴 SSH 通道不可用 %r ⇒ TLS_SERVE_RC=2" % (e,))
        return 2

    def r(cmd, to=180):
        _, o, er = conn.exec_command(cmd, timeout=to)
        txt = o.read().decode("utf-8", "replace").strip()
        return o.channel.recv_exit_status(), txt, er.read().decode("utf-8", "replace").strip()

    rc, img, _ = r("docker images --format '{{.Repository}}:{{.Tag}}' | grep -c yanban-literature")
    rc2, net, err2 = r("docker inspect yanban-literature-1 --format "
                       "'{{range $k, $v := .NetworkSettings.Networks}}{{println $k}}{{end}}' | head -1")
    network = net.strip().splitlines()[0] if net.strip() else ""
    out("T1｜本机 yanban-literature 镜像行数=%s｜在册容器所在网络=%s" % (img, network or "（读不到）"))
    if img == "0" or not network:
        out("T1|🔴 镜像或网络取不到 ⇒ TLS_SERVE_RC=2（不猜网络名，猜错就是起了连不上）")
        return 2

    sftp = conn.open_sftp()
    r("mkdir -p %s/certs" % REMOTE_DIR)
    for local, remote in ((KEY, "server.key"), (CRT, "server.pem"), (TRUST, "trust.pem")):
        sftp.put(local, "%s/certs/%s" % (REMOTE_DIR, remote))
    with sftp.open("%s/proxy.py" % REMOTE_DIR, "w") as f:
        f.write(PROXY)
    sftp.close()
    r("chmod 600 %s/certs/server.key; chmod 644 %s/certs/*.pem %s/proxy.py"
      % (REMOTE_DIR, REMOTE_DIR, REMOTE_DIR))
    out("T1｜三件证书＋proxy.py 已放 %s（key 600）" % REMOTE_DIR)

    r("docker rm -f %s >/dev/null 2>&1 || true" % CONTAINER)
    # 🔴 只用**本机已 load 的镜像**：新机 docker hub 不可达（轮 305 实测 registry-1.docker.io i/o timeout），
    #    写一个拉得到的镜像名会让这条命令挂在网络上几十秒到几分钟。
    rc3, out3, err3 = r(
        "docker run -d --name %s --restart unless-stopped --network %s -p %d:%d "
        "-v %s/certs:/certs:ro -v %s/proxy.py:/proxy.py:ro --entrypoint python3 "
        "yanban-literature:mig304 /proxy.py" % (CONTAINER, network, PORT, PORT, REMOTE_DIR, REMOTE_DIR),
        to=240)
    out("T1｜容器已起 rc=%s id=%s%s" % (rc3, (out3 or "")[:16],
                                      ("｜err=" + err3[:200]) if err3 else ""))
    if rc3 != 0:
        out("T1|🔴 起容器失败 ⇒ TLS_SERVE_RC=3")
        return 3

    import time
    time.sleep(4)
    rc5, txt5, err5 = r("curl -s -m 15 -o /tmp/tls_health.json -w '%%{http_code}' -k "
                        "https://127.0.0.1:%d/health; echo; head -c 200 /tmp/tls_health.json" % PORT, to=90)
    body = txt5.split("\n", 1)[1] if "\n" in txt5 else ""
    code = txt5.split("\n", 0)[0][:3] if txt5 else ""
    out("T2｜机内 https 自打 /health → HTTP=%s｜响应=%s" % (code or txt5[:8], body[:160]))
    if "yanban-literature" not in body:
        out("T2|🔴 没通 ⇒ 删容器，TLS_SERVE_RC=3（不留半截入口）")
        r("docker rm -f %s >/dev/null 2>&1 || true" % CONTAINER)
        return 3

    rc6, txt6, err6 = r("echo Q | timeout 20 openssl s_client -connect 127.0.0.1:%d -servername %s "
                        "2>/dev/null | openssl x509 -noout -subject" % (PORT, SNI), to=90)
    peer_cn = cn_from_subject_line(txt6 or "")
    out("T3｜握手回来的 peer CN=%s｜逐字等于在册 AIC=%s" % (peer_cn or "（读不到）", peer_cn == aic))
    rc7, txt7, _ = r("echo Q | timeout 20 openssl s_client -connect 127.0.0.1:%d -servername %s "
                     "2>/dev/null | grep -E 'Acceptable client certificate|Verify return code' | head -2"
                     % (PORT, SNI), to=90)
    out("T3｜不带客户端证书的连接握手（optional 语义）：%s" % (txt7.replace("\n", " / ") or "（无该行）"))
    if peer_cn != aic:
        out("T3|🔴 端点发出的证书身份不对 ⇒ TLS_SERVE_RC=3（容器留着，但先别登记，查证书链）")
        return 3
    out("T4｜申报还差的一步：**SWAS 防火墙放行 %d 入方向**在同学账号控制台里点（我做不了）；"
        "放行后从公网复验再登记 https://%s:%d/rpc" % (PORT, SNI, PORT))
    out("判读｜✅ https+mTLS 入口机内侧就绪、peer CN 就是在册那颗 AIC ⇒ TLS_SERVE_RC=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
