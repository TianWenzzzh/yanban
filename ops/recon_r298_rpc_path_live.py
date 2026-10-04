r"""轮 298 S0b：登记 URL 的**通路实测**（只读、零副作用；验「平台照卡来调会发生什么」）。

现读起点（S0 那台，`输出/_logs/r298_s0_recon2.log`）：443 本机 TLS 握手成功（TLSv1.3）、主机在听
22/80/443/8041、`http://127.0.0.1:8041/health=200`、经 443 反代也是 200 ⇒ 传输层通；
但 `/.well-known/agent-card.json` 在 8041 与经 443 **都是 `{"detail":"Not Found"}`**，且 leader/literature
容器 env 里**没有任何 amqp/rabbit/inbox 键名、也没有消费者进程** ⇒ 卡上登记的第二个入口（平台 amqps 收件箱）
我们这边没人收。

本台只答三问（判据跑前写死）：
  P1 caddy 把公网 443 的哪些路径转给哪个 upstream（`docker exec caddy-https` 读它的 Caddyfile，
     只打 route/uri/handle/reverse_proxy/sslip/端口行；命中 password/token/secret 的整行丢弃）。
  P2 照登记的 `https://<sni>/rpc` **POST 一次只读方法** `tasks/get`（参数是一个不存在的任务号 ⇒ 零副作用、
     零模型调用、零检索配额），报 HTTP 码与响应体前 200 字；再对 `http://127.0.0.1:8041/rpc` 打同一发做对照
     （两码不同 ⇒ 断在反代路由，两码相同且是 JSON-RPC 信封 ⇒ 通路本身没问题）。
  P3 审计有没有真记到这一笔：P2 之后现读被调容器的 AMP access 日志尾部（只报**行数增量与 caller 字段的
     命名空间**，不打印任何凭据类字段）。🔴 这一笔是**自测**（caller 是我们自己的段），按
     `wutong_call_volume.py` 的 V1 口径算**内部**，绝不能读成「被平台调用」。
退出码：0＝P1..P3 三组都取到｜2＝SSH 通道没连上｜3＝某组够不着（那一环记未测，不读成「通」）。
天花板：本台**不**证明平台调用过我们；「平台是否真打进来」仍要 caddy 访问日志或平台后台记录（S0 里
  journalctl 是 No entries、/var/log/caddy 为空 ⇒ 那一格现读为**未测**）。
"""
from __future__ import annotations

import json
import re
import sys

HOST = "47.114.38.125"
SNI = "%s.sslip.io" % HOST
REDACT = re.compile(r"(?i)(password|passwd|secret|token|api[-_]?key|auth_basic|ssl_certificate_key)")
KEEP = re.compile(r"(?i)(route|uri|handle|reverse_proxy|sslip|:443|:80\b|8041|8021|8031|tls|acme)")
BODY = json.dumps({"jsonrpc": "2.0", "id": "r298-probe", "method": "tasks/get",
                   "params": {"id": "no-such-task-r298"}})


def out(s):
    print(s, flush=True)


def main() -> int:
    try:
        import paramiko
        from run_blind_eval import HOST as SSH_HOST, password
    except Exception as e:
        out("🔴 R0 通道不可用 %r ⇒ RC=2" % (e,))
        return 2
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(SSH_HOST, username="root", password=password(), timeout=25)
    except Exception as e:
        out("🔴 R0 SSH 连不上 %s ⇒ RC=2" % type(e).__name__)
        return 2
    got = []

    def sh(cmd, label, limit=10):
        _, o, er = c.exec_command(cmd, timeout=50)
        lines = [ln.strip() for ln in o.read().decode("utf-8", "replace").splitlines() if ln.strip()]
        kept = [ln for ln in lines if not REDACT.search(ln)][:limit]
        if kept:
            got.append(label)
        out("%s｜取到 %d 行、脱敏后打印 %d 行" % (label, len(lines), len(kept)))
        for ln in kept:
            out("%s｜    %s" % (label, ln[:180]))
        return kept

    out("=== P1 caddy 的路由（在容器里，不在 /etc/caddy）===")
    sh("docker exec caddy-https sh -c 'cat /etc/caddy/Caddyfile 2>/dev/null | head -80'", "P1 Caddyfile")
    sh("docker exec caddy-https sh -c 'cat /etc/caddy/Caddyfile 2>/dev/null' | grep -nE "
       "'route|uri|handle|reverse_proxy|sslip|8041|8021|8031|tls|acme' | head -25", "P1 路由行")
    out("=== P2 照登记 URL 打一发只读 POST ===")
    sh("curl -s -o /tmp/r298_pub.txt -w 'pub_rpc_http=%{http_code}\\n' -m 10 -X POST "
       "-H 'Content-Type: application/json' --resolve " + SNI + ":443:127.0.0.1 "
       "-d '" + BODY + "' https://" + SNI + "/rpc; head -c 220 /tmp/r298_pub.txt; echo", "P2 经公网 443")
    sh("curl -s -o /tmp/r298_dir.txt -w 'dir_rpc_http=%{http_code}\\n' -m 10 -X POST "
       "-H 'Content-Type: application/json' -d '" + BODY + "' http://127.0.0.1:8041/rpc; "
       "head -c 220 /tmp/r298_dir.txt; echo", "P2 直打 8041")
    sh("curl -s -o /dev/null -w 'card_443=%{http_code}\\n' -m 8 --resolve " + SNI + ":443:127.0.0.1 "
       "https://" + SNI + "/.well-known/agent.json; curl -s -o /dev/null -w 'card_8041=%{http_code}\\n' "
       "-m 8 http://127.0.0.1:8041/.well-known/agent.json", "P2 卡的另一条路径")
    out("=== P3 审计有没有真记到（只报增量与 caller 命名空间）===")
    sh("docker exec yanban-literature-1 sh -c 'ls -1 /app/logs 2>/dev/null | head -6; "
       "for f in /app/logs/*access*; do echo \"$f $(wc -l < $f)\"; done 2>/dev/null | head -6'", "P3 日志面")
    sh("docker exec yanban-literature-1 sh -c 'tail -n 3 /app/logs/amp_access.jsonl 2>/dev/null' "
       "| cut -c1-200", "P3 末三行")
    sh("docker exec yanban-leader-1 sh -c 'for f in /app/logs/*access*; do echo \"$f $(wc -l < $f)\"; done 2>/dev/null | head -6'",
       "P3 leader 日志面")
    c.close()
    rc = 0 if len(got) >= 4 else 3
    out("判读：三组里取到 %d 项 %s｜🔴 P2 是自测调用（caller＝我们自己的段），按 V1 口径算内部，"
        "绝不读成「被平台调用」｜零写远端（只落 /tmp/r298_*.txt）" % (len(got), got))
    out("R298B_RC=%d" % rc)
    return rc


if __name__ == "__main__":
    sys.path.insert(0, "E:/AIC智能体迁移包/输出/scripts")
    sys.exit(main())
