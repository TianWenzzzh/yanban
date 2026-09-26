"""在云端容器里跑一条只读命令，打印输出。用法：python remote_sh.py "命令"

命令一律走 sys.argv，不进任何文件；本脚本不做任何写操作。
"""
from __future__ import annotations

import sys

import paramiko

from run_blind_eval import HOST, password

CONTAINER = "yanban-leader-1"


def main() -> int:
    cmd = sys.argv[1]
    inside = len(sys.argv) < 3 or sys.argv[2] != "--host"   # 默认进容器；--host 在宿主机上跑
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=25)
    full = (f"docker exec {CONTAINER} sh -c {chr(39)}{cmd}{chr(39)}" if inside else cmd)
    _, out, err = c.exec_command(full, timeout=180)
    sys.stdout.write(out.read().decode("utf-8", "ignore"))
    e = err.read().decode("utf-8", "ignore")
    if e.strip():
        sys.stdout.write("[stderr] " + e[:800])
    ec = out.channel.recv_exit_status()
    c.close()
    return ec


if __name__ == "__main__":
    sys.exit(main())
