r"""轮 308：三臂证明「SDK 默认档调用方现在能按身份规则进得来」（未决 65 那一格的结案读数）。

轮 301 的读数停在：默认档（`identity_binding_enabled=True`，这就是 SDK 默认值）客户端从
**TLS 对端证书的 CN** 取服务方 AIC（`aip_identity.py:251-270`），而我们 443 上挂的是**域名证书**
⇒ `InvalidPeerCertificateError: AIC 必须包含 10 段，当前为 6 段`。本轮给在册那颗签了
serverAuth 证书（CN=AIC）并挂在 :8443 上，所以要验的不是"通不通"，而是**这把尺会不会认**：

  A 默认档 binding=True ∧ expected＝在册那颗 …05BB ∧ 信任 Agent CA
    ⇒ 必须**进到协议层**（拿到 JSON-RPC 回答；`get` 一个不存在的 taskId 回 `-32001` 就是到了）。
  B 默认档 binding=True ∧ expected＝**另一颗** AIC（我们持证的旧那颗 …19KN）
    ⇒ 必须**被拦住**。这一臂是分辨力对照：没有它，A 通了也说不清是"证书对了"还是"根本没验"。
  C binding=True ∧ expected＝05BB 但**不加载平台信任链**（用客户端默认 CA）
    ⇒ 必须**握手失败**（证书链不被公共信任）。这条把"必须走平台信任链、不是浏览器那套"写实。

跑在哪：`yanban-aip-tls` 那颗容器里（它挂著 /certs/trust.pem，且用的就是 yanban-literature 镜像
⇒ acps_sdk 在里面），打 `https://127.0.0.1:8443/rpc`（机内侧，与公网只差一条防火墙规则）。
零产品代码改动、零模型调用；只在容器 /tmp 落探针自己的输出。
退出码：0＝A 到协议层且 B、C 都按预期被拦｜2＝容器/通道不成立｜3＝有一臂不符合预期（身份链没闭上）。
"""
from __future__ import annotations

import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.join(PKG, "code", "yanban")
CONTAINER = "yanban-aip-tls"

RUNNER = r'''
import asyncio, json, ssl, sys, uuid
sys.path.insert(0, "/app")
from acps_sdk.aip.aip_rpc_client import AipRpcClient
from acps_sdk.aip import aip_identity

AIC_OK = sys.argv[1]
AIC_BAD = sys.argv[2]
URL = "https://127.0.0.1:8443/rpc"

def ctx_with_bundle():
    """平台那套信任形状：验链（Agent CA）＋**不验主机名**。

    🔴 为什么必须关掉 check_hostname：这张证书的 SAN 只有 `URI:acps://<AIC>`（本轮 openssl 实测），
    没有任何 DNS/IP 条目——AIP 的身份是"CN 里那颗 AIC + Agent CA 链"，不是域名。
    留着默认主机名校验就会得到 `IP address mismatch / certificate is not valid for '127.0.0.1'`
    （首跑 A、B 两臂都是这么死的，那不是"身份链断了"，是我用错了校验方式）。
    这条要写进对外指引：**用平台信任链，不要用浏览器/公共 CA 那套**。
    🔴 关掉的只有"主机名"这一维：`verify_mode=CERT_REQUIRED` ＋ cafile=Agent CA 链**保留**
    （中间人没有 Agent CA 签出来的证书就过不了握手），并且 SDK 随后还会断言
    `CN == expected_partner_aic`（B 臂就是专门用来证明这条断言真的会咬人的）。
    """
    c = ssl.create_default_context(cafile="/certs/trust.pem")
    c.check_hostname = False
    c.verify_mode = ssl.CERT_REQUIRED
    return c

async def arm(name, expected, binding, bundle):
    try:
        kw = {}
        if bundle:
            kw["ssl_context"] = ctx_with_bundle()
        cl = AipRpcClient(partner_url=URL, leader_id="1.2.156.3088.1.1.LDR001.LDR001.1.0002",
                          identity_binding_enabled=binding, expected_partner_aic=expected, **kw)
        r = await cl.get_task("00000000-dead-beef-0000-000000000000", "sess-r308-probe")
        print("%s|REACHED_PROTOCOL|%s" % (name, str(r)[:180]))
    except Exception as e:
        # 🔴 协议层的 JSON-RPC 错误算"到了"（同一把尺的规矩见 probe_r298_sdk_client_call.py 的 K3）：
        #    能回 `-32001 Task not found` 说明 TLS 握手、CA 链、CN=AIC 比对全过了，只是那颗 taskId 不存在。
        kind = "REACHED_PROTOCOL" if "RPC Error" in str(e) else "BLOCKED"
        print("%s|%s|%s: %s" % (name, kind, type(e).__name__, str(e)[:200]))

async def main():
    await arm("A", AIC_OK, True, True)
    await arm("B", AIC_BAD, True, True)
    await arm("C", AIC_OK, True, False)

asyncio.run(main())
'''


def out(s=""):
    print(s, flush=True)


def main() -> int:
    import re
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    aic_ok = re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)[0]
    aic_bad = "1.2.156.3088.1.BUPT.BNN2UD.FCVKF6.LNA1Y9.19KN"   # 我们另持一张证书的那颗（旧登记身份）
    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    out("T0｜目标机现读：%s｜expected 正确值=…%s｜对照值=…%s" % (ds.target(), aic_ok[-12:], aic_bad[-12:]))
    try:
        conn = ds._conn()
    except Exception as e:  # noqa: BLE001
        out("T0|🔴 SSH 通道不可用 %r ⇒ SDK_ID_RC=2" % (e,))
        return 2

    def r(cmd, to=240):
        _, o, er = conn.exec_command(cmd, timeout=to)
        return o.channel.recv_exit_status(), o.read().decode("utf-8", "replace"), \
            er.read().decode("utf-8", "replace")

    rc, names, _ = r("docker ps --format '{{.Names}}'")
    if CONTAINER not in names.split():
        out("T0|🔴 没有容器 %s（在跑：%s）⇒ SDK_ID_RC=2" % (CONTAINER, " ".join(names.split())))
        return 2
    sftp = conn.open_sftp()
    with sftp.open("/tmp/r308_sdk_identity.py", "w") as f:
        f.write(RUNNER)
    sftp.close()
    r("docker cp /tmp/r308_sdk_identity.py %s:/tmp/p.py" % CONTAINER)
    rc2, txt, err = r("docker exec %s python3 /tmp/p.py %s %s" % (CONTAINER, aic_ok, aic_bad), to=300)
    lines = [l for l in (txt + err).splitlines() if l.startswith(("A|", "B|", "C|"))]
    for l in lines:
        out("   " + l)
    got = {l.split("|", 1)[0]: l for l in lines}
    if len(got) != 3:
        out("判读｜🔴 三臂只取到 %d 臂：%s ⇒ SDK_ID_RC=2（仪器没连上，不读成身份链断了）"
            % (len(got), (txt + err).strip()[-200:]))
        return 2
    # 🔴 先排"仪器自己用错 API"这一类：三臂都栽在同一个 TypeError/AttributeError 上时，
    #    网络与 TLS 根本没过——那种 BLOCKED 是**假对照**（首跑就是这样：get_task 少传 session_id，
    #    三臂同一句 TypeError，B/C 看着"被拦住了"其实是探针自己崩的）。
    local_faults = {"TypeError", "AttributeError", "NameError", "ImportError"}
    a_cls = got["A"].split("|", 2)[2].split(":", 1)[0].strip() if got["A"].count("|") >= 2 else ""
    if a_cls in local_faults:
        out("判读｜🔴 A 臂死在探针自己的调用上（%s）⇒ SDK_ID_RC=2：这是仪器坏了，不是线上坏，"
            "也不许把 B/C 的 BLOCKED 当成对照过了" % a_cls)
        return 2
    bad = []
    if "REACHED_PROTOCOL" not in got["A"]:
        bad.append("A 默认档＋正确 expected 没进到协议层（＝未决 65 那格仍未闭）")
    if "BLOCKED" not in got["B"]:
        bad.append("B 换了 expected 还照样通 ⇒ 根本没验身份，A 的\"通\"不算证据")
    if "BLOCKED" not in got["C"]:
        bad.append("C 不加载平台信任链也通 ⇒ 这条链不是靠 Agent CA 立住的，读数要重看")
    if bad:
        out("判读｜🔴 " + "；".join(bad) + " ⇒ SDK_ID_RC=3")
        return 3
    out("判读｜✅ A 到协议层、B/C 各自被拦 ⇒ 身份链闭上：SDK 默认档调用方按平台信任链进得来 ⇒ SDK_ID_RC=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
