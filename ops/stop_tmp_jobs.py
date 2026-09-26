"""容器内自用的清理脚本：容器镜像是 slim python，没有 pgrep/pkill，只能自己翻 /proc。

停掉 /tmp 下被本地客户端遗忘了的评测/探针进程（客户端断开后 docker exec 的远端进程不会自己退出）。
容器 pid 1 是 Leader 服务，永远跳过。

用法：python 输出/scripts/run_cloud_probe.py 输出/scripts/stop_tmp_jobs.py [关键字]
"""
import glob
import os
import signal
import sys

KEY = sys.argv[1] if len(sys.argv) > 1 else "blind_eval"
me = os.getpid()

for path in glob.glob("/proc/[0-9]*/cmdline"):
    pid = int(path.split("/")[2])
    try:
        cmd = open(path, "rb").read().decode("utf-8", "replace").replace("\0", " ").strip()
    except OSError:
        continue
    if not cmd or pid == me or pid == 1:
        continue
    if "/tmp/" not in cmd or KEY not in cmd:
        continue
    print(f"命中 pid={pid} cmd={cmd[:90]}")
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"  已发 SIGTERM")
    except OSError as exc:
        print(f"  杀不掉：{exc}")

def cmdline(pid: int) -> str:
    try:
        return open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace").replace("\0", " ")
    except OSError:
        return ""


alive = [pid for p in glob.glob("/proc/[0-9]*/cmdline")
         if (pid := int(p.split("/")[2])) not in (os.getpid(), 1)
         and "/tmp/" in cmdline(pid) and KEY in cmdline(pid)]
print(f"清理后仍在跑的 {KEY}：{alive}")
print(f"Leader 服务 pid=1 cmd={cmdline(1).strip()[:70]}")
sys.exit(0)
