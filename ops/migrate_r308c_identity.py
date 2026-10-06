r"""轮 308c：把线上身份迁到平台新授权的 AIC …1022（**HTTP 侧**），MQ/群组侧保持 …05BB。

前置：CLI 登录态活着（用户重跑 `login_wutong.bat` 后立刻跑本台——token 约 1 小时就死，别放）。
背景（详见 docs/UNDERMIND_BORROW.md 未决 76）：平台在审批通过时给新记录**生成全新 AIC**、且已通过
记录客户端**永远不能再改** ⇒ 1.5.0 = …1022；老卡（1.3.0=…05BB）冻结在老机死路。要让"别人照卡调"
全链工作：证书/卡/应答身份都要是 …1022；而两张平台卡的 AMQP 收件箱都冻结为 inbox_05BB ⇒ MQ 不迁。

判据（跑前写死，跑完不许改口径）：
  M0 现读 `PARTNER_AIC`（应＝…1022）与 `PARTNER_AIC_MQ`（…05BB），两者必须不同；只读 `agent list`
     确认登录态活着（401 ⇒ RC=2，提示重登；**自报不算证据**这条沿用）。
  M1 `cert eab fetch --aic <1022> --output _scratch/r308c_1022_eab.json` rc=0 且文件非空。
  M2 `cert issue --aic <1022> --eab-file … --usage serverAuth --key-path/--cert-path` 到
     `code/yanban-registry/secrets/certs/r308c_1022_server.{key,pem}`，两件落盘。
  M3 openssl 三道：subject CN==1022、SAN 含 `URI:acps://<1022>`、EKU 含 TLS Web Server Authentication；
     缺一 ⇒ RC=3 且**不部署**（挂错身份的证书比不挂更糟）。
  M4 终结器换证：宿主备份现役 server.pem/server.key（.bak_r308c）→ 上传新件 → `docker restart
     yanban-aip-tls` → 机内 `openssl s_client` 读 peer CN 必须==1022；不过 ⇒ **自动回滚**备份并 restart ⇒ RC=3。
  M5 产品注入（子进程跑 `inject_r306_partner_files.py`，5 颗含 acs 卡材料）：INJECT_RC==0；
     随后宿主 `curl 127.0.0.1:8031/health` 的 aic==1022、运行时卡 aic==1022 且 AMQP 收件箱==inbox_05BB。
  M6 自调回路重读身份：`docker restart yanban-selfcall`，等 logs 出现新的 `SC|` 行。
  M7 照卡复验（**本机**用仓内 venv 的 acps_sdk，expected=1022 打公网 8443）：必须 `REACHED_PROTOCOL`
     （迁移前这一发是 BLOCKED：`SenderIdentityMismatchError`）。
退出码：0=全过｜2=前置不成立（未登录/常量不对）｜3=M1—M4 有一关不过（证书/终结器；已尽力回滚）｜
        4=M5—M7 有不过（产品侧没接上，要人看）。
零承诺改动范围：只动 `yanban-aip-tls`（换证书文件后 restart）与 literature 伙伴容器（注入）与
`yanban-selfcall`（restart）；不碰 leader/其他伙伴/同学的服务。
"""
from __future__ import annotations

import importlib.util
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
EAB = os.path.join(SCRATCH, "r308c_1022_eab.json")
NEW_KEY, NEW_CRT = (os.path.join(CERTS, n) for n in ("r308c_1022_server.key", "r308c_1022_server.pem"))
REMOTE_DIR = "/root/yanban_tls_r308"
SNI = "47.95.252.83.sslip.io"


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


def main() -> int:
    aic, aic_mq = read_constants()
    out("M0｜现读 PARTNER_AIC=…%s｜PARTNER_AIC_MQ=…%s" % (aic[-13:], aic_mq[-13:]))
    if aic == aic_mq:
        out("M0|🔴 两条身份相等（迁移没做或抄错）⇒ MIGRATE_RC=2")
        return 2
    rc, txt = cli("agent", "list", "--json", timeout=120)
    if rc != 0:
        out("M0|🔴 CLI 登录态不成立（rc=%s）：%s ⇒ 请重跑 login_wutong.bat ⇒ MIGRATE_RC=2"
            % (rc, txt.splitlines()[-1][:140] if txt else "（无输出）"))
        return 2
    out("M0|CLI 登录态活着 ✓")

    # M1 EAB
    os.makedirs(SCRATCH, exist_ok=True)
    rc, txt = cli("cert", "eab", "fetch", "--aic", aic, "--output", EAB)
    if rc != 0 or not (os.path.exists(EAB) and os.path.getsize(EAB) > 0):
        out("M1|🔴 eab fetch 失败 rc=%s：%s ⇒ MIGRATE_RC=3" % (rc, txt[:200]))
        return 3
    out("M1|✅ EAB 已取（%d 字节，内容不打印）" % os.path.getsize(EAB))

    # M2 签发
    rc, txt = cli("cert", "issue", "--aic", aic, "--eab-file", EAB, "--usage", "serverAuth",
                  "--key-path", NEW_KEY, "--cert-path", NEW_CRT, timeout=420)
    if rc != 0 or not (os.path.exists(NEW_KEY) and os.path.exists(NEW_CRT)):
        out("M2|🔴 cert issue 失败 rc=%s：%s ⇒ MIGRATE_RC=3" % (rc, txt[-300:]))
        return 3
    out("M2|✅ 证书已签：%s + %s" % (os.path.basename(NEW_KEY), os.path.basename(NEW_CRT)))

    # M3 三道校验
    subj = openssl("x509", "-in", NEW_CRT, "-noout", "-subject")
    san = openssl("x509", "-in", NEW_CRT, "-noout", "-ext", "subjectAltName")
    eku = openssl("x509", "-in", NEW_CRT, "-noout", "-ext", "extendedKeyUsage")
    m_cn = re.search(r"\bCN\s*=\s*([^,\n]+)", subj or "")
    cn = m_cn.group(1).strip() if m_cn else ""
    ok = (cn == aic) and ("URI:acps://" + aic in san) and ("TLS Web Server Authentication" in eku)
    out("M3|CN=%s（等=%s）｜SAN 含 URI=%s｜EKU serverAuth=%s" %
        (cn[-13:], cn == aic, ("URI:acps://" + aic in san), ("TLS Web Server Authentication" in eku)))
    if not ok:
        out("M3|🔴 证书身份不符 ⇒ 不部署 ⇒ MIGRATE_RC=3")
        return 3

    # M4 终结器换证（带回滚）
    spec = importlib.util.spec_from_file_location("ds302", os.path.join(HERE, "data_snapshot_r302.py"))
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

    o, e = r("cp -a %s/certs/server.pem %s/certs/server.pem.bak_r308c && "
             "cp -a %s/certs/server.key %s/certs/server.key.bak_r308c && echo BACKUP_OK"
             % (REMOTE_DIR, REMOTE_DIR, REMOTE_DIR, REMOTE_DIR))
    if "BACKUP_OK" not in o:
        out("M4|🔴 备份现役证书失败：%s %s ⇒ MIGRATE_RC=3" % (o[:120], e[:120]))
        return 3
    sftp = conn.open_sftp()
    sftp.put(NEW_CRT, "%s/certs/server.pem" % REMOTE_DIR)
    sftp.put(NEW_KEY, "%s/certs/server.key" % REMOTE_DIR)
    sftp.close()
    r("chmod 600 %s/certs/server.key; chmod 644 %s/certs/server.pem" % (REMOTE_DIR, REMOTE_DIR))
    r("docker restart yanban-aip-tls")
    time.sleep(5)
    o, e = r("echo | openssl s_client -connect 127.0.0.1:8443 -servername %s 2>/dev/null "
             "| openssl x509 -noout -subject" % SNI)
    m_cn2 = re.search(r"\bCN\s*=\s*([^,\n]+)", o or "")
    peer_cn = m_cn2.group(1).strip() if m_cn2 else ""
    if peer_cn != aic:
        out("M4|🔴 换证后 peer CN=%s（期望 …%s）⇒ 回滚" % (peer_cn[-13:] or "（读不到）", aic[-13:]))
        o2, _ = r("cp -a %s/certs/server.pem.bak_r308c %s/certs/server.pem && "
                  "cp -a %s/certs/server.key.bak_r308c %s/certs/server.key && docker restart yanban-aip-tls "
                  "&& echo ROLLBACK_OK" % (REMOTE_DIR, REMOTE_DIR, REMOTE_DIR, REMOTE_DIR))
        out("M4|回滚：%s ⇒ MIGRATE_RC=3" % o2[-12:])
        return 3
    out("M4|✅ 终结器 peer CN 已换成 …%s" % aic[-13:])

    # M5 产品注入
    p = subprocess.run([sys.executable, os.path.join(HERE, "inject_r306_partner_files.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=420)
    tail5 = (p.stdout or "").strip().splitlines()[-3:]
    for line in tail5:
        out("M5|" + line)
    if "INJECT_RC=0" not in (p.stdout or ""):
        out("M5|🔴 注入没过 ⇒ MIGRATE_RC=4")
        return 4
    o, _ = r("curl -s -m 10 http://127.0.0.1:8031/health")
    try:
        import json as _json
        ok_health = _json.loads(o).get("aic") == aic
    except Exception:  # noqa: BLE001
        ok_health = False
    out("M5|/health aic==新身份：%s｜%s" % (ok_health, o[:160]))
    o, _ = r("curl -s -m 10 http://127.0.0.1:8031/.well-known/agent-card.json")
    try:
        card = _json.loads(o)
        amqp = [e["url"] for e in card.get("endPoints", []) if e["url"].startswith("amqps://")]
        ok_card = card.get("aic") == aic and all(("inbox_" + aic_mq) in u for u in amqp)
    except Exception:  # noqa: BLE001
        ok_card = False
    # 🔴 首跑踩过：这里原来用 `'"aic": "%s"' in o` 做子串判据——FastAPI 出的是**无空格**压缩 JSON
    # （`"aic":"…"`），字面量带空格永远不命中 ⇒ 产品明明已切好却被判红（假红一次，读数在案）。
    # 所有这类判据一律走 json.loads 解析，别对序列化细节做字面假设。
    out("M5|卡片 aic==新身份 且 AMQP 收件箱==inbox_%s：%s" % (aic_mq[-8:], ok_card))
    if not (ok_health and ok_card):
        out("M5|🔴 产品侧身份/卡片不对 ⇒ MIGRATE_RC=4")
        return 4

    # M6 回路重读
    r("docker restart yanban-selfcall")
    time.sleep(15)
    o, _ = r("docker logs --tail 6 yanban-selfcall 2>&1")
    out("M6|回路日志尾：%s" % o.replace("\n", " / ")[:300])
    if "SC|n=" not in o:
        out("M6|🔴 回路重启后没发下一发 ⇒ MIGRATE_RC=4")
        return 4

    # M7 照卡复验（venv 的 SDK；expected=1022）
    snippet = (
        "import asyncio, ssl\n"
        "from acps_sdk.aip.aip_rpc_client import AipRpcClient\n"
        "ctx = ssl.create_default_context(cafile=%r)\n"
        "ctx.check_hostname = False\n"
        "ctx.verify_mode = ssl.CERT_REQUIRED\n"
        "async def main():\n"
        "    cl = AipRpcClient(partner_url='https://%s:8443/rpc', leader_id=%r, ssl_context=ctx,\n"
        "                      identity_binding_enabled=True, expected_partner_aic=%r)\n"
        "    try:\n"
        "        r = await cl.get_task('00000000-dead-beef-0000-000000000000', 'sess-r308c-migrate')\n"
        "        print('REACHED_PROTOCOL', str(r)[:100])\n"
        "    except Exception as e:\n"
        "        kind = 'REACHED_PROTOCOL' if 'RPC Error' in str(e) else 'BLOCKED'\n"
        "        print(kind, type(e).__name__, str(e)[:200])\n"
        "asyncio.run(main())\n"
    ) % (os.path.join(CERTS, "r308_05BB_trust.pem"), SNI, "1.2.156.3088.1.1.LDR001.LDR001.1.0002", aic)
    sp = os.path.join(SCRATCH, "r308c_cardprobe.py")
    open(sp, "w", encoding="utf-8").write(snippet)
    p = subprocess.run([VENV_PY, sp], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    res = ((p.stdout or "") + (p.stderr or "")).strip()
    out("M7|照卡复验：%s" % res.splitlines()[-1][:220] if res else "M7|（无输出）")
    if "REACHED_PROTOCOL" not in res:
        out("M7|🔴 照 1022 卡来调仍不通 ⇒ MIGRATE_RC=4")
        return 4

    out("判读｜✅ 身份迁移全链通过：证书 …%s、卡 aic …%s、MQ 收件箱 inbox_%s、照卡调用 REACHED_PROTOCOL"
        % (aic[-13:], aic[-13:], aic_mq[-8:]))
    out("MIGRATE_RC=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
