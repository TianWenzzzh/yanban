r"""轮 298 S0：只读勘察——「梧桐能不能调到我们」这条链现在断在哪一环（零改动、零写远端）。

现读起点（不是回忆）：今天 16:48 发现探针实测我们在册（`研伴·文献检索智能体`，平台分配的
`…1.BUPT.BNN2UD…`，active=true，endPoints＝平台 amqps 收件箱 ＋ `https://47.114.38.125.sslip.io/rpc`，
卡上 version=1.3.0、lastModifiedTime=2026-09-20）；而本机直连该域名四条路径**全在 TLS 握手阶段失败**。
旧记录两处口径互相打脸：`E6 安全组快照(09-19)`只写放行 22/8031/8041，`E7 调用诊断(09-20)`写 80/443 连通性
验证通过、同一份里又写 **Caddy 零握手记录**；`land_r149_docs.py:24` 把「云端 sslip https 本机不可达（err=35）」
列为冻结面。本台的第一个读数已经判掉一半：80/443/8041 **裸 TCP 全部 CONNECTED**（安全组不是断点）。

判据（跑前写死；🔴 远端只发查询命令，一个字节都不写、不重启、不动安全组）：
  R0 凭据与脱敏：SSH 口令走 `run_blind_eval.password()`，绝不打印；远端 env 只报**键名**；
     配置只 grep `listen|server_name|proxy_pass|auto_https|tls`；命中 password/auth_basic/secret/token/
     ssl_certificate_key 的**整行丢弃**。CERT_NONE 只用于「有没有人听、握不握手」，不据此信任任何内容。
  R1 本机侧：80/443/8041 裸 TCP（连上/RST/超时三态分开报，成因不同）＋ 对 sslip 域名做真 TLS 握手
     （带 SNI），报握手结果与对端证书主题。
  R2 主机侧：`ss -ltn` 挑 22/80/443/8031/8041；`docker ps`；caddy 与 nginx 是否都在跑；
     配置文件在哪（`/etc/nginx/nginx.conf`、`/etc/caddy/Caddyfile` 逐一试）并打规则行；
     主机内自打 `http://127.0.0.1:8041/health` 与 `https://<sni>:443/health`（--resolve 指回 127.0.0.1）。
  R3 版本同一性：公开入口与容器内**各自**返回的 `/health`、`/.well-known/agent-card.json` 里的版本，
     与卡上登记的 `1.3.0` 对不对得上；对不上就明写「登记的是旧卡」。
  R4 第二条通道：卡上还有平台 amqps 收件箱 ⇒ 我们侧有没有**消费者**（容器 env 键名、进程、日志里的 inbox 名）。
退出码：0＝R2/R3 至少五组主机侧读数取到｜2＝SSH 通道没连上（测不了不是线上坏）｜3＝主机侧够不着（那一环记未测）。
  🔴 本机端口 RST/超时是**有效读数**（它就是断点），不参与 RC。
天花板：① 答「断在哪一环」，不答「平台为什么没调」；② 本机不可达 ≠ 平台不可达（要 Caddy 握手日志或平台后台
  截图才能定）；③ 零产品代码、零配额、零模型调用；④ 屏面一字未看。
"""
from __future__ import annotations

import re
import socket
import ssl
import sys

HOST = "47.114.38.125"
SNI = "%s.sslip.io" % HOST
REDACT = re.compile(r"(?i)(password|passwd|secret|token|api[-_]?key|auth_basic|ssl_certificate_key)")


def out(s):
    print(s, flush=True)


def main() -> int:
    dead = []
    out("R1｜本机裸 TCP（连上/RST/超时三态成因不同）")
    for p in (80, 443, 8041):
        try:
            with socket.create_connection((HOST, p), timeout=6):
                out("R1｜  %d：CONNECTED" % p)
        except socket.timeout:
            out("R1｜  %d：超时（丢包 ⇒ 安全组/防火墙拦）" % p)
            dead.append(p)
        except OSError as e:
            out("R1｜  %d：%s %s" % (p, type(e).__name__, str(e)[:60]))
            dead.append(p)
    out("R1｜对 %s 做真 TLS 握手（带 SNI；CERT_NONE 只测可达性，不信任内容）" % SNI)
    for p in (443, 80):
        try:
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            with socket.create_connection((HOST, p), timeout=8) as raw:
                with ctx.wrap_socket(raw, server_hostname=SNI) as tls:
                    cert = tls.getpeercert(True)
                    out("R1｜  :%d 握手成功 tls=%s 证书 DER %d 字节" % (p, tls.version(), len(cert or b"")))
        except Exception as e:
            out("R1｜  :%d 握手失败 %s: %s" % (p, type(e).__name__, str(e)[:90]))
            dead.append("tls%d" % p)

    try:
        import paramiko
    except Exception as e:
        out("🔴 R0 paramiko 不可用 %r ⇒ RC=2" % (e,))
        return 2
    sys.path.insert(0, "E:/AIC智能体迁移包/输出/scripts")
    try:
        from run_blind_eval import HOST as SSH_HOST, password
    except Exception as e:
        out("🔴 R0 读不到 SSH 目标 %r ⇒ RC=2" % (e,))
        return 2
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(SSH_HOST, username="root", password=password(), timeout=25)
    except Exception as e:
        out("🔴 R0 SSH 连不上 %s: %s ⇒ RC=2（只报类型，不复述口令）" % (type(e).__name__, str(e)[:80]))
        return 2
    out("R0｜SSH 已连（口令来自 run_blind_eval.password()，一次都没打印）")

    HITS = []

    def sh(cmd, label, limit=8):
        _, o, er = c.exec_command(cmd, timeout=45)
        lines = [ln.strip() for ln in o.read().decode("utf-8", "replace").splitlines() if ln.strip()]
        kept = [ln for ln in lines if not REDACT.search(ln)][:limit]
        if kept:
            HITS.append(label)
        out("%s｜%s" % (label, cmd.replace("\n", " ")[:120]))
        out("%s｜  取到 %d 行、脱敏后打印 %d 行%s" % (label, len(lines), len(kept),
                                          "（其余含敏感字样，整行丢弃）" if len(kept) < len(lines) else ""))
        for ln in kept:
            out("%s｜    %s" % (label, ln[:170]))
        return kept

    sh("ss -ltn | awk 'NR==1 || /:(22|80|443|8031|8041)( |$)/'", "R2 谁在听")
    sh("docker ps --format '{{.Names}}|{{.Status}}'", "R2 容器")
    sh("ps -eo comm | sort -u | grep -E '^(caddy|nginx)$'", "R2 反代进程")
    sh("ls -1 /etc/nginx/nginx.conf /etc/caddy/Caddyfile /etc/caddy 2>/dev/null", "R2 配置位置")
    sh("grep -nE 'listen|server_name|proxy_pass|auto_https|tls|root ' /etc/nginx/nginx.conf 2>/dev/null | head -20",
       "R2 nginx 规则行")
    sh("grep -nE 'listen|:443|tls|auto_https|proxy_pass|redir' /etc/caddy/Caddyfile 2>/dev/null | head -20",
       "R2 caddy 规则行")
    sh("curl -s -o /dev/null -w 'in8041=%{http_code}\\n' -m 6 http://127.0.0.1:8041/health", "R2 主机内打自己")
    sh("curl -sk -o /dev/null -w 'via443=%{http_code}\\n' -m 6 --resolve " + SNI + ":443:127.0.0.1 https://" + SNI + "/health",
       "R2 主机内经反代打")
    sh("curl -s -m 6 http://127.0.0.1:8041/health | head -c 300", "R3 容器内 health 正文")
    sh("curl -s -m 6 http://127.0.0.1:8041/.well-known/agent-card.json | head -c 260", "R3 容器内 agent-card")
    sh("curl -sk -m 8 --resolve " + SNI + ":443:127.0.0.1 https://" + SNI + "/.well-known/agent-card.json | head -c 260",
       "R3 公网入口的 agent-card")
    sh("docker exec yanban-leader-1 sh -c 'env | cut -d= -f1 | grep -iE \"amqp|rabbit|inbox|mq\"' 2>/dev/null",
       "R4 leader 侧 AMQP 键名")
    sh("docker exec yanban-literature-1 sh -c 'env | cut -d= -f1 | grep -iE \"amqp|rabbit|inbox|mq\"' 2>/dev/null",
       "R4 literature 侧 AMQP 键名")
    sh("docker exec yanban-leader-1 sh -c 'ps -eo args | grep -iE \"amqp|rabbit|kombu\" | grep -v grep' 2>/dev/null",
       "R4 消费者进程")
    sh("(journalctl -u caddy --no-pager -n 6 2>/dev/null || tail -n 6 /var/log/caddy/*.log 2>/dev/null "
       "|| echo NO_CADDY_LOG)", "R5 caddy 近期痕迹")
    sh("grep -c '' /var/log/caddy/*.log 2>/dev/null | head -3; ls -1 /var/log/caddy 2>/dev/null | head -5",
       "R5 caddy 日志文件与行数")
    c.close()
    rc = 0 if len(HITS) >= 5 else 3
    out("判读：本机裸 TCP 不可达/握手失败的有 %s（这些**是读数**：443 若在 TLS 层断就在那里）｜"
        "主机侧取到 %d 组读数｜🔴 零写远端、零重启、未动安全组" % (dead or "无", len(HITS)), flush=True)
    out("R298_RC=%d" % rc)
    return rc


if __name__ == "__main__":
    sys.exit(main())
