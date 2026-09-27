# -*- coding: utf-8 -*-
"""容器空闲体检：有没有别的探针正在容器里跑（并发会互相污染分母）。

为什么单独一个文件：这条判据要在**起跑之前**看，而 `run_cloud_probe.py` 的语义是"把一个探针送进去跑"
——用它跑这条也行，但输出走的是同一份 tee，长跑场景下会把两份读数混进同一个边车文件。

🔴 为什么用 `docker top`（从宿主机看）而不是 `docker exec ... ps`：本仓实测这台镜像里**根本没有 ps**
   —— 首版写成 `docker exec ps`，拿到的是一行 `exec: "ps": executable file not found`，
   而脚本按"没有 python 行 ⇒ 空闲"下判，于是**假报了一次 RC=0 空闲**（恒真型闸门的教科书样本）。
   现在的形状：从宿主机列进程，并且**必须真的看见常驻服务**才允许说空闲，看不见就 RC=2。
判线：`docker top` 里除常驻服务（uvicorn/leader/gunicorn）之外没有别的 python 进程 ⇒ 空闲；
      一条服务都没匹配上 ⇒ 判据失明，RC=2（不许读成"空闲"）。
退出码：0=空闲可起跑｜1=有并发探针在跑（别起跑）｜2=连不上或判据失明。
"""
from __future__ import annotations

import sys

import paramiko

from run_blind_eval import HOST, password

CONTAINER = "yanban-leader-1"
SERVICE = ("uvicorn", "leader", "gunicorn")


def main() -> int:
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(HOST, username="root", password=password(), timeout=25)
    except Exception as exc:  # noqa: BLE001 — 连不上就是仪器坏，不分种
        print(f"判读：连不上跳板机（{type(exc).__name__}）⇒ 未知，不算空闲（RC=2）")
        return 2
    try:
        _, out, err = c.exec_command(f"docker top {CONTAINER} -eo pid,etime,args", timeout=90)
        txt = out.read().decode("utf-8", "replace")
        e = err.read().decode("utf-8", "replace").strip()
    finally:
        c.close()
    if not txt.strip():
        print(f"判读：docker top 没输出（{e[:80] or '空'}）⇒ 未知，不算空闲（RC=2）")
        return 2
    lines = [l.strip() for l in txt.splitlines() if "python" in l.lower()]
    svc = [l for l in lines if any(s in l for s in SERVICE)]
    probes = [l for l in lines if not any(s in l for s in SERVICE)]
    print(f"容器内 python 进程 {len(lines)} 个｜认出常驻服务 {len(svc)} 个｜疑似探针 {len(probes)} 个")
    for l in lines[:12]:
        print("   " + l[:130])
    if not svc:
        # 一条"没并发"的判据如果自己连常驻服务都没看见，那它的"空闲"是失明不是结论
        print(f"判读：一条常驻服务都没匹配上（匹配词 {SERVICE}）⇒ 容器/进程形状与判据假设不符，"
              "'空闲' 不可信（RC=2）")
        return 2
    if probes:
        print(f"判读：有 {len(probes)} 个探针类进程在跑 ⇒ 现在起第二台会互相污染分母（RC=1）")
        return 1
    print("判读：容器空闲（只剩常驻服务）⇒ 可以起跑（RC=0）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
