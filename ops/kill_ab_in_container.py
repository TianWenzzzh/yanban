"""容器内清理：停掉上一场被发现带键名缺陷的 A/B 探针，并报告它是否真的不在了。

为什么需要单独一场：`run_cloud_probe` 走 `docker exec`，本地把 runner 杀掉不等于容器里那个
python 也死了——它可能还在继续烧 GLM 配额并往边车里写。
镜像里没有 pgrep/pkill（最小镜像），所以这里直接扫 `/proc/*/cmdline`，
按**整条命令行**匹配目标脚本名，再逐个 kill；匹配不到就如实说"已经不在了"。
"""
import os
import signal
import sys

TARGET = "probe_gap_subquery_ab.py"


def find() -> list[int]:
    me = os.getpid()
    out = []
    for d in os.listdir("/proc"):
        if not d.isdigit() or int(d) == me:
            continue
        try:
            raw = open(f"/proc/{d}/cmdline", "rb").read().decode("utf-8", "replace")
        except OSError:
            continue
        parts = [p for p in raw.split("\x00") if p]
        if len(parts) >= 2 and "python" in parts[0] and any(TARGET in p for p in parts[1:]):
            out.append(int(d))
    return out


pids = find()
print(f"扫描 /proc：匹配 {TARGET} 的 python 进程 {len(pids)} 个 {pids}")
for p in pids:
    try:
        os.kill(p, signal.SIGTERM)
    except OSError as exc:
        print(f"  kill {p} 失败：{exc}")
for _ in range(6):
    left = find()
    if not left:
        break
    sys.stdout.flush()
    import time
    time.sleep(1.0)
left = find()
side = "/tmp/probe_out_probe_gap_subquery_ab.txt"
n = len(open(side, encoding="utf-8").readlines()) if os.path.isfile(side) else 0
print(f"清理后仍存活 {len(left)} 个｜边车 {side} 现有 {n} 行")
print("判读：" + ("上一场 A/B 已停 ⇒ 可以改完键名重跑（RC=0）" if not left
                 else f"还有 {len(left)} 个没停 ⇒ 不许重跑，先人工看（RC=2）"))
sys.exit(0 if not left else 2)
