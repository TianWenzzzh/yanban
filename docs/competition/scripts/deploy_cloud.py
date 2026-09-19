# -*- coding: utf-8 -*-
"""阿里云 ECS 一键部署（T0）：SFTP 上传 → bootstrap 两段式 → 输出末尾日志。
密码从环境变量 DEPLOY_PW 读取，不落盘、不打印。GLM Key 经 SFTP 传 .env，不进命令行。"""
import os
import sys
import time

import paramiko

HOST = "47.114.38.125"
USER = "root"
PW = os.environ.get("DEPLOY_PW", "")
assert PW, "DEPLOY_PW not set"

BASE = r"E:\AIC智能体迁移包"
PKG = BASE + r"\输出\云端部署\yanban-cloud.tar.gz"
BOOT = BASE + r"\输出\云端部署\bootstrap.sh"
ENVF = BASE + r"\code\yanban\.env"  # 含真实 GLM_API_KEY（.env 不入 git，SFTP 直传）


def run(ssh, cmd, timeout=900, show_tail=15):
    t0 = time.time()
    stdin, stdout, stderr = ssh.exec_command(cmd, timeout=timeout)
    out_chunks = []
    ch = stdout.channel
    while True:
        while ch.recv_ready():
            out_chunks.append(ch.recv(4096).decode("utf-8", "replace"))
        if ch.exit_status_ready() and not ch.recv_ready():
            break
        time.sleep(1)
    while ch.recv_ready():
        out_chunks.append(ch.recv(4096).decode("utf-8", "replace"))
    code = ch.recv_exit_status()
    text = "".join(out_chunks)
    lines = [l for l in text.splitlines() if l.strip()]
    print("---- exit=%d elapsed=%ds ----" % (code, int(time.time() - t0)))
    for l in lines[-show_tail:]:
        print(l)
    sys.stdout.flush()
    return code, text


ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect(HOST, username=USER, password=PW, timeout=20, look_for_keys=False, allow_agent=False)
print("SSH OK:", HOST)

# 0) 环境速览
run(ssh, "uname -a && (docker --version || echo NO_DOCKER) && df -h / | tail -1 && free -m | head -2", timeout=60, show_tail=6)

# 1) 上传
sftp = ssh.open_sftp()
print("上传 tar.gz ...")
sftp.put(PKG, "/root/yanban-cloud.tar.gz")
print("上传 bootstrap.sh ...")
sftp.put(BOOT, "/root/bootstrap.sh")
print("上传 .env（GLM Key，不回显）...")
sftp.put(ENVF, "/root/env-upload")
st = sftp.stat("/root/yanban-cloud.tar.gz")
print("远程文件大小:", st.st_size)
sftp.close()

# 2) bootstrap 第一段（装 Docker + 解包，遇到占位 .env 会退出）
code, _ = run(ssh, "bash /root/bootstrap.sh /root/yanban-cloud.tar.gz", timeout=1200, show_tail=12)
print("bootstrap#1 exit:", code)

# 3) 放置真实 .env → 重跑
run(ssh, "mkdir -p /opt/yanban/yanban && cp /root/env-upload /opt/yanban/yanban/.env && grep -c GLM_API_KEY /opt/yanban/yanban/.env >/dev/null && echo ENV_OK", timeout=30, show_tail=3)

# 4) bootstrap 第二段（compose 构建 + 探活，最耗时）
code, text = run(ssh, "bash /root/bootstrap.sh /root/yanban-cloud.tar.gz", timeout=3000, show_tail=40)
print("bootstrap#2 exit:", code)

# 5) 收尾：清理上传的 env 副本（密钥不留在 /root）
run(ssh, "rm -f /root/env-upload && echo CLEANED", timeout=30, show_tail=2)
ssh.close()
print("ALL DONE")
