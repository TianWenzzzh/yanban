# -*- coding: utf-8 -*-
"""T0 修复：阿里云内网 docker-ce 源安装 Docker + 重跑 bootstrap（全量日志落服务器）。"""
import os
import sys
import time

import paramiko

HOST = "47.114.38.125"
PW = os.environ.get("DEPLOY_PW", "")
assert PW

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username="root", password=PW, timeout=20, look_for_keys=False, allow_agent=False)


def run(cmd, timeout=900, tail=25, label=""):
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
    text = "".join(chunks)
    lines = [l for l in text.splitlines() if l.strip()]
    print("== %s exit=%d %ds ==" % (label, code, int(time.time() - t0)))
    for l in lines[-tail:]:
        print(l)
    sys.stdout.flush()
    return code


# 1) 诊断当前 docker 状态
run("docker --version 2>&1 || echo NO_DOCKER; docker compose version 2>&1 | head -1 || true", 30, 4, "docker状态")

# 2) 阿里云内网 docker-ce 源安装
install = r'''
set -e
curl -fsSL https://mirrors.cloud.aliyuncs.com/docker-ce/linux/ubuntu/gpg | gpg --dearmor --yes -o /usr/share/keyrings/docker.gpg
echo "deb [signed-by=/usr/share/keyrings/docker.gpg] https://mirrors.cloud.aliyuncs.com/docker-ce/linux/ubuntu jammy stable" > /etc/apt/sources.list.d/docker.list
apt-get update -qq 2>&1 | tail -2
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin 2>&1 | tail -3
systemctl enable --now docker
docker --version && docker compose version
'''
run(install, 600, 12, "安装Docker(阿里内网源)")

# 3) Docker Hub 拉取加速：配置公共镜像加速器（多个备选）
daemon = r'''
mkdir -p /etc/docker
cat > /etc/docker/daemon.json <<'EOF'
{
  "registry-mirrors": [
    "https://docker.m.daocloud.io",
    "https://dockerproxy.net",
    "https://docker.1panel.live"
  ]
}
EOF
systemctl restart docker && echo DAEMON_OK
'''
run(daemon, 120, 6, "镜像加速器")

# 4) 预拉基础镜像（失败不阻断，build 时重试）
run("docker pull python:3.14-slim > /root/pull.log 2>&1; tail -2 /root/pull.log", 600, 4, "预拉python:3.14-slim")

# 5) 重跑 bootstrap（全量日志落 /root/bootstrap2.log，屏幕打尾部）
run("bash /root/bootstrap.sh /root/yanban-cloud.tar.gz > /root/bootstrap2.log 2>&1; echo BOOT_EXIT=$?; tail -45 /root/bootstrap2.log", 3600, 50, "bootstrap重跑")

ssh.close()
print("FIX DONE")
