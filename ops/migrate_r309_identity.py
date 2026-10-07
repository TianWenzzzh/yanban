r"""轮 309：把线上身份迁到平台 1.5.1 记录新授权的 AIC …1DHO（**HTTP 侧**），MQ/群组侧保持 …05BB。

前置：**CLI 登录态必须是活的**（用户重跑 `login_wutong.bat` 后立刻跑本台）。这条不是形式主义——
实测 refresh token 自报 7 天，但服务端约 1 小时就不认，而 `auth status` 的自报不算证据。

背景（队长交接文档 + 轮 308c/309 实测）：平台在审批通过时给新记录**生成全新 AIC**、且已通过记录
客户端**永远不能再改**（registry-server `service_command.py` / `_ensure_agent_is_editable`）⇒ 1.5.1 =
…1DHO。公开 discovery 现在**两张卡并存**（轮 309 基线 T4：…1022/1.5.0 与 …1DHO/1.5.1），而线上运行
身份与证书还是 …1022 ⇒ 验收①要求的「平台在册 / 运行身份 / 证书身份」三者一致没成立。
MQ 侧不迁：**平台 1.5.1 那张卡的 AMQP 收件箱逐字仍是 `inbox_…05BB`**（取回件
`输出/证据/轮309/discovery_1DHO_原卡.json`）⇒ 这不是"机械保留老配置"，是照平台侧的冻结值走。

判据（跑前写死，跑完不许改口径）：
  M0 现读 `PARTNER_AIC`（应＝…1DHO）与 `PARTNER_AIC_MQ`（…05BB）且两者不同；`agent list` 只读确认
     登录态活着（401/rc≠0 ⇒ RC=2 提示重登）。
  M1 `cert eab fetch --aic <1DHO>` rc=0 且文件非空（**内容不打印**）。
  M2 `cert issue --usage serverAuth` 两件落盘 `code/yanban-registry/secrets/certs/r309_1DHO_server.{key,pem}`。
  M3 openssl 三道：CN==1DHO、SAN 含 `URI:acps://<1DHO>`、EKU 含 TLS Web Server Authentication；
     缺一 ⇒ RC=3 且**不部署**（挂错身份的证书比不挂更糟）。
  M4 终结器换证（后缀 `.bak_r309`，不覆盖上一轮 `.bak_r308c` 那份回滚点）→ restart `yanban-aip-tls`
     → 机内两条臂（**无 SNI** 与 **SNI=IP**）读到的 peer CN 都必须 ==1DHO；不过 ⇒ 自动回滚 ⇒ RC=3。
     （带 `…sslip.io` SNI 那一臂会被链路 RST，那是域名拦截，不是我们服务坏了——轮 309 T1/T2 实测。）
  M5 产品注入（子进程 `inject_r306_partner_files.py`，6 颗含 acs 卡材料与 companion 那棵尺子）：
     `INJECT_RC=0`；随后宿主 `curl 127.0.0.1:8031/health` 的 aic==1DHO、运行时卡 aic==1DHO、
     卡上 AMQP 收件箱==inbox_05BB、卡上 TLS 入口==`https://47.95.252.83:8443/rpc`（IP 形式）。
  M6 自调回路 `docker restart yanban-selfcall` 后必须重读到新身份（它从被调方 `/health` 现读）。
  M7 照 **1DHO 卡**复验：本机 venv 的 acps_sdk，Agent CA + 关主机名 + `expected_partner_aic=1DHO`，
     打公网 8443 必须 `REACHED_PROTOCOL`（BLOCKED＝身份那层还没接上）。
退出码：0=全过｜2=前置不成立（未登录/常量不对）｜3=M1—M4（证书/终结器，已尽力回滚）｜4=M5—M7（产品侧没接上）。
改动范围：只动 `yanban-aip-tls`（证书文件 + restart）、literature 伙伴容器（注入）、`yanban-selfcall`
（restart）。不碰 leader／其余四颗伙伴／同学那三户服务，不 build、不 recreate。
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
REPO = os.path.join(PKG, "code", "yanban")
REG = os.path.join(PKG, "code", "yanban-registry")
CERTS = os.path.join(REG, "secrets", "certs")
CLI = os.path.join(PKG, "code", "ACPs-community", "acps-cli", ".venv", "Scripts", "acps-cli.exe")
CONFIG = os.path.join(REG, "acps-cli.toml")
VENV_PY = os.path.join(REPO, ".venv", "Scripts", "python.exe")
OPENSSL = r"C:\Program Files\Git\usr\bin\openssl.exe"
SCRATCH = os.path.join(HERE, "_scratch")
EAB = os.path.join(SCRATCH, "r309_1DHO_eab.json")
NEW_KEY, NEW_CRT = (os.path.join(CERTS, n) for n in ("r309_1DHO_server.key", "r309_1DHO_server.pem"))
TRUST = os.path.join(CERTS, "r308_05BB_trust.pem")      # Agent CA 束：同一棵 CA，换叶子不换束
REMOTE_DIR = "/root/yanban_tls_r308"
BAK = "r309"
HOST_IP = "47.95.252.83"
TLS_ENTRY = "https://47.95.252.83:8443/rpc"
LEADER_ID = "1.2.156.3088.1.1.LDR001.LDR001.1.0002"


def out(s=""):
    print(s, flush=True)


def read_constants():
    src = open(os.path.join(REPO, "literature_partner.py"), encoding="utf-8").read()
    aic = re.findall(r'^PARTNER_AIC\s*=\s*"([^"]+)"', src, re.M)
    mq = re.findall(r'^PARTNER_AIC_MQ\s*=\s*"([^"]+)"', src, re.M)
    if not aic or not mq:
        out("M0|🔴 现读 PARTNER_AIC/PARTNER_AIC_MQ 失败 ⇒ MIGRATE_RC=2")
        raise SystemExit(2)
    return aic[0], mq[0]


def cli(*args, timeout=300):
    p = subprocess.run([CLI, "--config", CONFIG, *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout,
                       cwd=os.path.dirname(CONFIG))
    return p.returncode, ((p.stdout or "") + (p.stderr or "")).strip()


def openssl(*args):
    exe = OPENSSL if os.path.exists(OPENSSL) else (shutil.which("openssl") or "openssl")
    p = subprocess.run([exe, *args], capture_output=True, text=True)
    return ((p.stdout or "") + (p.stderr or "")).strip()


def peer_cn(cmd_result: str) -> str:
    m = re.search(r"\bCN\s*=\s*([^,\n]+)", cmd_result or "")
    return m.group(1).strip() if m else ""


def main() -> int:
    aic, aic_mq = read_constants()
    out("M0｜现读 PARTNER_AIC=…%s｜PARTNER_AIC_MQ=…%s" % (aic[-13:], aic_mq[-13:]))
    if aic == aic_mq:
        out("M0|🔴 两条身份相等（迁移没做或抄错）⇒ MIGRATE_RC=2")
        return 2
    rc, txt = cli("agent", "list", "--json", timeout=120)
    if rc != 0:
        out("M0|🔴 CLI 登录态不成立（rc=%s）：%s ⇒ 请重跑 login_wutong.bat 后立刻再跑本台 ⇒ MIGRATE_RC=2"
            % (rc, txt.splitlines()[-1][:160] if txt else "（无输出）"))
        return 2
    out("M0|CLI 登录态活着 ✓")

    # ── M1 EAB（内容一律不落屏幕、不进 Git；文件在 _scratch/ 下）───────────
    os.makedirs(SCRATCH, exist_ok=True)
    rc, txt = cli("cert", "eab", "fetch", "--aic", aic, "--output", EAB)
    if rc != 0 or not (os.path.exists(EAB) and os.path.getsize(EAB) > 0):
        out("M1|🔴 eab fetch 失败 rc=%s：%s ⇒ MIGRATE_RC=3" % (rc, txt[:200]))
        return 3
    out("M1|✅ EAB 已取（%d 字节，内容不打印）" % os.path.getsize(EAB))

    # ── M2 签发 serverAuth ────────────────────────────────────────────
    rc, txt = cli("cert", "issue", "--aic", aic, "--eab-file", EAB, "--usage", "serverAuth",
                  "--key-path", NEW_KEY, "--cert-path", NEW_CRT, timeout=420)
    if rc != 0 or not (os.path.exists(NEW_KEY) and os.path.exists(NEW_CRT)):
        out("M2|🔴 cert issue 失败 rc=%s：%s ⇒ MIGRATE_RC=3" % (rc, txt[-300:]))
        return 3
    out("M2|✅ 证书已签：%s + %s" % (os.path.basename(NEW_KEY), os.path.basename(NEW_CRT)))

    # ── M3 三道校验 ───────────────────────────────────────────────────
    subj = openssl("x509", "-in", NEW_CRT, "-noout", "-subject")
    san = openssl("x509", "-in", NEW_CRT, "-noout", "-ext", "subjectAltName")
    eku = openssl("x509", "-in", NEW_CRT, "-noout", "-ext", "extendedKeyUsage")
    cn = peer_cn(subj)
    ok = (cn == aic) and ("URI:acps://" + aic in san) and ("TLS Web Server Authentication" in eku)
    out("M3|CN=%s（等=%s）｜SAN 含 URI=%s｜EKU serverAuth=%s"
        % (cn[-13:], cn == aic, ("URI:acps://" + aic in san), ("TLS Web Server Authentication" in eku)))
    if not ok:
        out("M3|🔴 证书身份不符 ⇒ 不部署 ⇒ MIGRATE_RC=3")
        return 3

    # ── M4 终结器换证（带回滚）──────────────────────────────────────────
    spec = importlib.util.spec_from_file_location("ds302_r309", os.path.join(HERE, "data_snapshot_r302.py"))
    ds = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ds)
    out("M4｜目标机现读：" + ds.target())
    try:
        conn = ds._conn()
    except Exception as e:  # noqa: BLE001
        out("M4|🔴 SSH 通道不可用 %r ⇒ MIGRATE_RC=3" % (e,))
        return 3

    def r(cmd, to=180):
        _, o, er = conn.exec_command(cmd, timeout=to)
        o.channel.recv_exit_status()
        return o.read().decode("utf-8", "replace").strip(), er.read().decode("utf-8", "replace").strip()

    def cert_path(name):
        return "%s/certs/%s" % (REMOTE_DIR, name)

    o, e = r("test -e %s && echo EXISTS" % cert_path("server.pem.bak_" + BAK))
    if "EXISTS" in o:
        out("M4|🔴 后缀 %s 的证书备份已存在（这一轮已经换过一次证）⇒ 覆盖它会毁掉回滚点，停手。"
            "要再来一次就换个后缀（把脚本里的 BAK 改成 r309b）。⇒ MIGRATE_RC=2" % BAK)
        return 2
    o, e = r("cp -a %s %s && cp -a %s %s && echo BACKUP_OK"
             % (cert_path("server.pem"), cert_path("server.pem.bak_" + BAK),
                cert_path("server.key"), cert_path("server.key.bak_" + BAK)))
    if "BACKUP_OK" not in o:
        out("M4|🔴 备份现役证书失败：%s %s ⇒ MIGRATE_RC=3" % (o[:120], e[:120]))
        return 3
    out("M4|回滚方法：cp -a %s server.pem && cp -a %s server.key && docker restart yanban-aip-tls"
        "（均在 %s/certs 下，后缀 .bak_%s）"
        % (cert_path("server.pem.bak_" + BAK), cert_path("server.key.bak_" + BAK), REMOTE_DIR, BAK))
    sftp = conn.open_sftp()
    sftp.put(NEW_CRT, cert_path("server.pem"))
    sftp.put(NEW_KEY, cert_path("server.key"))
    sftp.close()
    r("chmod 600 %s; chmod 644 %s" % (cert_path("server.key"), cert_path("server.pem")))
    r("docker restart yanban-aip-tls")
    time.sleep(6)
    # 两条臂：无 SNI 与 SNI=IP。带 `…sslip.io` 那一臂**故意不测**——那条 ClientHello 在链路就被 RST
    # （轮 309 T1），拿它当判据会把「域名被拦」读成「我们证书挂错了」。
    arms = {"noSNI": "echo | openssl s_client -connect 127.0.0.1:8443 2>/dev/null "
                     "| openssl x509 -noout -subject",
             "sni=IP": "echo | openssl s_client -connect 127.0.0.1:8443 -servername %s 2>/dev/null "
                       "| openssl x509 -noout -subject" % HOST_IP}
    bad = []
    for label, cmd in arms.items():
        got, _ = r(cmd)
        cn2 = peer_cn(got)
        out("M4|臂 %s：peer CN=%s" % (label, cn2[-13:] or "（读不到）"))
        if cn2 != aic:
            bad.append((label, cn2))
    if bad:
        out("M4|🔴 换证后有臂没到新身份 %s ⇒ 回滚" % bad)
        o2, _ = r("cp -a %s %s && cp -a %s %s && docker restart yanban-aip-tls && echo ROLLBACK_OK"
                  % (cert_path("server.pem.bak_" + BAK), cert_path("server.pem"),
                     cert_path("server.key.bak_" + BAK), cert_path("server.key")))
        out("M4|回滚：%s ⇒ MIGRATE_RC=3" % o2[-14:])
        return 3
    out("M4|✅ 终结器两条臂的 peer CN 都已是 …%s" % aic[-13:])

    # ── M5 产品注入 ───────────────────────────────────────────────────
    # 🔴 注入器自己要用 paramiko（走 SSH），所以这里必须跟着**本脚本的解释器**走：
    #    仓内 venv 有 acps_sdk 而**没有 paramiko**，写死 VENV_PY 会让注入这一步根本起不来。
    #    （M7 反过来：那一发要 SDK，所以那边显式用 VENV_PY。两个解释器分工不同，别混。）
    p = subprocess.run([sys.executable, os.path.join(HERE, "inject_r306_partner_files.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
    for line in (p.stdout or "").strip().splitlines()[-4:]:
        out("M5|" + line)
    if "INJECT_RC=0" not in (p.stdout or ""):
        out("M5|🔴 注入没过 ⇒ MIGRATE_RC=4")
        return 4
    o, _ = r("curl -s -m 10 http://127.0.0.1:8031/health")
    try:
        ok_health = json.loads(o).get("aic") == aic
    except Exception:  # noqa: BLE001
        ok_health = False
    out("M5|/health aic==…%s：%s" % (aic[-13:], ok_health))
    o, _ = r("curl -s -m 10 http://127.0.0.1:8031/.well-known/agent-card.json")
    ok_card = False
    try:
        card = json.loads(o)
        eps = card.get("endPoints") or []
        amqp = [x["url"] for x in eps if x["url"].startswith("amqps://")]
        rpcs = [x for x in eps if x.get("transport") == "JSONRPC"]
        ok_card = (card.get("aic") == aic
                   and all(("inbox_" + aic_mq) in u for u in amqp)
                   and TLS_ENTRY in [x["url"] for x in rpcs]
                   and not any("sslip.io" in x["url"] for x in rpcs))
    except Exception:  # noqa: BLE001
        pass
    out("M5|运行时卡：aic 对＝%s、收件箱仍 inbox_%s、TLS 入口是 IP 形式且无被拦域名"
        % (ok_card, aic_mq[-8:]))
    if not (ok_health and ok_card):
        out("M5|🔴 产品侧身份/卡片不对（health=%s card=%s）⇒ MIGRATE_RC=4" % (ok_health, ok_card))
        return 4

    # ── M6 自调回路重读身份 ───────────────────────────────────────────
    r("docker restart yanban-selfcall")
    deadline = time.time() + 240
    seen = ""
    while time.time() < deadline:
        o, _ = r("docker logs --tail 8 yanban-selfcall 2>&1")
        if "BOOT|" in o and "SC|n=" in o:
            seen = o
            break
        time.sleep(10)
    out("M6|回路日志尾：%s" % seen.replace("\n", " / ")[:300])
    if aic[-13:] not in seen:
        out("M6|🔴 回路没重读到新身份（它该从被调方 /health 现读）⇒ MIGRATE_RC=4")
        return 4

    # ── M7 照 1DHO 卡复验（SDK 默认档身份绑定 + Agent CA + 关主机名）──────
    snippet = (
        "import asyncio, ssl\n"
        "from acps_sdk.aip.aip_rpc_client import AipRpcClient\n"
        "ctx = ssl.create_default_context(cafile=%r)\n"
        "ctx.check_hostname = False\n"
        "ctx.verify_mode = ssl.CERT_REQUIRED\n"
        "async def main():\n"
        "    cl = AipRpcClient(partner_url=%r, leader_id=%r, ssl_context=ctx,\n"
        "                      identity_binding_enabled=True, expected_partner_aic=%r)\n"
        "    try:\n"
        "        r = await cl.get_task('00000000-dead-beef-0000-000000000000', 'sess-r309-migrate')\n"
        "        print('REACHED_PROTOCOL', str(r)[:100])\n"
        "    except Exception as e:\n"
        "        kind = 'REACHED_PROTOCOL' if 'RPC Error' in str(e) else 'BLOCKED'\n"
        "        print(kind, type(e).__name__, str(e)[:220])\n"
        "asyncio.run(main())\n"
    ) % (TRUST, TLS_ENTRY, LEADER_ID, aic)
    os.makedirs(SCRATCH, exist_ok=True)
    sp = os.path.join(SCRATCH, "r309_cardprobe.py")
    open(sp, "w", encoding="utf-8").write(snippet)
    p = subprocess.run([VENV_PY, sp], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    res = ((p.stdout or "") + (p.stderr or "")).strip()
    out("M7|照卡复验：%s" % (res.splitlines()[-1][:240] if res else "（无输出）"))
    if "REACHED_PROTOCOL" not in res:
        out("M7|🔴 照 …%s 卡来调仍不通 ⇒ MIGRATE_RC=4" % aic[-13:])
        return 4

    out("判读｜✅ 身份迁移全链通过：证书 CN/SAN …%s、终结器两条臂 peer CN 同、卡 aic …%s、"
        "AMQP 收件箱仍 inbox_%s、TLS 入口 %s、照卡调用 REACHED_PROTOCOL"
        % (aic[-13:], aic[-13:], aic_mq[-8:], TLS_ENTRY))
    out("MIGRATE_RC=0")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
