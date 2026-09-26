# -*- coding: utf-8 -*-
"""T1 修复：8031 升级 HTTPS（stunnel TLS 卸载 + compose override 端口重映射）+ ACS v1.2.0 重新提交。"""
import os
import sys
import time

import paramiko

HOST = "47.114.38.125"
PW = os.environ.get("DEPLOY_PW", "")
assert PW
BASE = r"E:\AIC智能体迁移包"

ssh = None
for attempt in range(5):
    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(HOST, username="root", password=PW, timeout=40, banner_timeout=60,
                    auth_timeout=40, look_for_keys=False, allow_agent=False)
        print("SSH OK attempt", attempt)
        break
    except Exception as e:
        print("SSH attempt", attempt, "failed:", type(e).__name__)
        time.sleep(30)
if ssh is None:
    sys.exit(1)


def run(cmd, timeout=600, tail=18, label=""):
    t0 = time.time()
    _, stdout, _ = ssh.exec_command(cmd, timeout=timeout)
    ch = stdout.channel
    chunks = []
    while True:
        while ch.recv_ready():
            chunks.append(ch.recv(4096).decode("utf-8", "replace"))
        if ch.exit_status_ready() and not ch.recv_ready():
            break
        time.sleep(1)
    while ch.recv_ready():
        chunks.append(ch.recv(4096).decode("utf-8", "replace"))
    code = ch.recv_exit_status()
    lines = [l for l in "".join(chunks).splitlines() if l.strip()]
    print("== %s exit=%d %ds ==" % (label, code, int(time.time() - t0)))
    for l in lines[-tail:]:
        print(l)
    sys.stdout.flush()
    return code


# 1) 上传证书（serverAuth 对）
sftp = ssh.open_sftp()
CERT_DIR = BASE + r"\code\yanban-registry\secrets\certs"
run("mkdir -p /opt/yanban/certs && chmod 700 /opt/yanban/certs", 30, 2, "建证书目录")
sftp.put(CERT_DIR + r"\agent-server-cert.pem", "/opt/yanban/certs/agent-server-cert.pem")
sftp.put(CERT_DIR + r"\agent-server-key.pem", "/opt/yanban/certs/agent-server-key.pem")
sftp.close()
run("chmod 600 /opt/yanban/certs/* && ls -la /opt/yanban/certs/", 30, 4, "证书就位")

# 2) compose override：literature 宿主端口改绑 127.0.0.1:18031（容器内不变，编排内网 http 不受影响）
override = '''services:
  literature:
    ports: !override
      - "127.0.0.1:18031:8031"
'''
sftp = ssh.open_sftp()
with sftp.open("/opt/yanban/yanban/docker-compose.override.yml", "w") as f:
    f.write(override)
sftp.close()
print("override 写入")

# 3) 安装 stunnel 并配置 8031 https → 127.0.0.1:18031
st_conf = r'''
set -e
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq stunnel4 2>&1 | tail -1
cat > /etc/stunnel/yanban-https.conf <<'EOF'
setuid = root
setgid = root
foreground = no

[yanban-literature]
accept = 0.0.0.0:8031
connect = 127.0.0.1:18031
cert = /opt/yanban/certs/agent-server-cert.pem
key = /opt/yanban/certs/agent-server-key.pem
EOF
# 先停 stunnel 再改容器端口映射，避免抢端口
systemctl stop stunnel4 2>/dev/null || service stunnel4 stop 2>/dev/null || true
pkill -f "stunnel" 2>/dev/null || true
echo STUNNEL_PREPARED
'''
run(st_conf, 300, 6, "stunnel 安装配置")

# 4) 重建 literature 容器（新端口映射）
run("cd /opt/yanban/yanban && docker compose up -d literature 2>&1 | tail -3 && sleep 6 && docker compose ps literature 2>&1 | tail -2", 300, 8, "重建literature")

# 5) 启动 stunnel（等容器让出 8031 以后）
run("systemctl enable --now stunnel4 2>&1 | tail -1; sleep 3; ss -tlnp | grep 8031 || netstat -tlnp 2>/dev/null | grep 8031", 120, 6, "启动stunnel")

# 6) 双路验证：本机 https + 容器内 http
run("curl -sk https://127.0.0.1:8031/health && echo '' && curl -s http://127.0.0.1:18031/health && echo ''", 60, 6, "本机双路验证")
ssh.close()
print("HTTPS SETUP DONE")
