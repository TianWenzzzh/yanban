"""把任意探针脚本送进云端容器里跑（只有那里有 GLM 密钥），逐行打印输出。

用法：python 输出/scripts/run_cloud_probe.py <本地脚本路径> [传给脚本的参数...]
      探针需要额外数据文件时，把文件路径作为一个参数传进来——存在的文件会被一起上传，
      其余参数原样传给脚本（探针自己按名字去 /tmp 找它）。
口令与 run_blind_eval 同源：环境变量 DEPLOY_PW 优先，否则就地从任务书读——都不打印、不落盘。
"""
from __future__ import annotations

import pathlib
import sys

import paramiko

from run_blind_eval import HOST, password

CONTAINER = "yanban-leader-1"


def main() -> int:
    local = pathlib.Path(sys.argv[1]).resolve()
    rest = sys.argv[2:]
    # 数据文件靠"存不存在"判别，所以路径必须先解析成绝对路径：
    # 传相对路径时判别会静默失败，参数被当成脚本 argv 送进去，
    # 探针于是拿着一个文件路径去 int()（实测踩过：ValueError: invalid literal for int()）。
    # /tmp/ 开头的参数**是容器内路径**（探针自己去那儿找数据），本地当然不存在 —— 这条护栏
    # 是为"本地路径打错"设的，不该拦显式的容器路径；不豁免的话 `--cases /tmp/x.json` 会被拒。
    missing = [a for a in rest if a.endswith((".py", ".json", ".txt"))
               and not a.startswith("/tmp/") and not pathlib.Path(a).is_file()]
    if missing:
        print(f"这些看着像数据文件的参数在当前工作目录下不存在：{missing}\n"
              f"（cwd={pathlib.Path.cwd()}）——请传绝对路径，别让它静默变成脚本参数。", file=sys.stderr)
        return 2
    extras = [pathlib.Path(a).resolve() for a in rest if pathlib.Path(a).is_file()]
    args = " ".join(a for a in rest if not pathlib.Path(a).is_file())
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    c.connect(HOST, username="root", password=password(), timeout=25)
    sftp = c.open_sftp()
    for f in [local, *extras]:
        sftp.put(str(f), f"/root/{f.name}")
        print(f"上传 {f.name}（{f.stat().st_size} 字节）", flush=True)
    sftp.close()
    cp = " && ".join(f"docker cp /root/{f.name} {CONTAINER}:/tmp/{f.name}"
                     for f in [local, *extras])
    # `--detach`：把长跑丢进容器后台再立刻回来（探针自己会把输出 tee 到 /tmp/probe_out_<脚本名>.txt）。
    # 为什么要有这条：exec_command 的 timeout=9000s 只有 2.5 小时，而 #25 这类 A/B 要跑约 3 小时——
    # 占着通道等它，超时就会把一份**正在出数**的长跑掐在半路，剩下的只有半份读数。
    # 起跑后一律用 wait_probe_done.py（后台 waiter）等收尾行，别把轮询烧成对话轮次。
    detach = "--detach" in rest
    rest = [a for a in rest if a != "--detach"]
    args = " ".join(a for a in rest if not pathlib.Path(a).is_file())
    if detach:
        run = (f"docker exec -d {CONTAINER} sh -c "
               f"'cd /app && python -u /tmp/{local.name} {args} </dev/null "
               f">/tmp/probe_run_{local.stem}.log 2>&1'")
        for cmd in (cp, run):
            _, out, err = c.exec_command(cmd, timeout=600)
            out.channel.recv_exit_status()
            e = err.read().decode("utf-8", "replace")
            if e.strip():
                print(f"[stderr] {e.strip()[-400:]}", file=sys.stderr, flush=True)
        c.close()
        print(f"已 detached 起跑：/tmp/{local.name} {args}")
        print(f"边车（探针自己 tee）：/tmp/probe_out_{local.stem}.txt｜裸日志：/tmp/probe_run_{local.stem}.log")
        print(f"等收尾：PYTHONUTF8=1 uv run --no-project --python 3.12 --with paramiko "
              f"python 输出/scripts/wait_probe_done.py --side /tmp/probe_out_{local.stem}.txt 60")
        return 0
    last_rc = 0
    for cmd in (cp, f"docker exec {CONTAINER} python -u /tmp/{local.name} {args}"):
        _, out, err = c.exec_command(cmd, timeout=9000)
        for line in out:
            print(line.rstrip(), flush=True)
        e = err.read().decode("utf-8", "replace")
        if e.strip():
            print("[stderr]", e.strip()[-800:], file=sys.stderr, flush=True)
        last_rc = out.channel.recv_exit_status()
    c.close()
    # 探针的判定结果必须穿出来：上一版取的是 "echo done" 的状态，
    # 于是探针明确判"不通过"时链路仍然 RC=0——仪器假绿和产品假绿同级。
    # 也不能压成 1：`probe_rubric_anchors` 用 2=仪器不工作、5=仪器未过线，
    # 这两件事的下一步动作完全相反（g79b/g79c 两份读数都只留下 ANCHOR_RC=1，分不出来）。
    return last_rc


if __name__ == "__main__":
    sys.exit(main())
