"""容器内自查：还有没有探针进程在跑、跑到第几条了、边车文件还在不在长；带 `kill` 参数时顺手停掉**除自己以外**的探针。

为什么不直接 `remote_sh "for p in /proc/..."`：那条命令带引号与重定向，
经 Git Bash → paramiko 会被剥掉引号（实测 bash 直接语法报错）。带引号的逻辑写成 .py 才靠得住。
也为什么不用 `ps`/`pkill`：容器里没有 pkill，而 `ps -eo args` 曾把还在跑的 PID 2730 报成"无进程" ——
**读 /proc/*/cmdline 才是这个容器里唯一可信的进程来源**。

进度为什么要印行数与最后一行：长跑十几个小时，"活着"与"活着但卡在最后一条"是两回事，
只量字节数隔 3 秒不够判（一次重采样本来就要几十秒不动）。"""
import os
import pathlib
import signal
import sys
import time

mine = os.getpid()
if not pathlib.Path("/proc").is_dir():
    # 在 Windows 上误跑时，glob("/proc/[0-9]*") 只会得到空集 ⇒ 印「探针进程：0 个」＝假的"没在跑"。
    # 这一行就是把那个假绿关掉：读不到进程来源就明说，并报非 0。
    print("判读：这台机器没有 /proc ⇒ 不在容器里，进程清单不可信；**不报 0**（0 会被读成「没有探针在跑」）")
    sys.exit(2)
# 边车以前**写死成 gate_yield 那一个文件名**：另一支探针在跑时，它照样印 g98 的"逐样本行 76 条"，
# 读的人以为看的是在跑的那支（2026-09-24 实测到）。现在挑最近写过的那份，并把文件名印出来自证。
_cands = sorted(pathlib.Path("/tmp").glob("probe_out_*.txt"),
                key=lambda f: f.stat().st_mtime, reverse=True)
side = _cands[0] if _cands else pathlib.Path("/tmp/probe_out_（一份都没有）.txt")
hits = []
for p in pathlib.Path("/proc").glob("[0-9]*"):
    try:
        cmd = (p / "cmdline").read_bytes().replace(b"\0", b" ").decode("utf-8", "replace")
    except OSError:
        continue        # 进程刚退、或没权限读
    if "probe_" in cmd and "grep" not in cmd and int(p.name) != mine:
        hits.append((int(p.name), cmd.strip()[:90]))
size0 = side.stat().st_size if side.is_file() else -1
if "kill" in sys.argv:
    for pid, cmd in hits:
        os.kill(pid, signal.SIGTERM)
        print(f"SIGTERM → PID={pid}  {cmd}")
    time.sleep(2)
print(f"探针进程：{len(hits)} 个")
# 已跑多久：/proc/<pid>/stat 第 22 字段 starttime 是"自系统启动起"的 jiffies，
# 所以直接 uptime - start/CLK_TCK 就是墙上时长，不需要 btime。
try:
    hz = os.sysconf("SC_CLK_TCK")
    uptime = float(next(open("/proc/uptime", encoding="utf-8")).split()[0])
    for pid, cmd in hits:
        stat = (pathlib.Path("/proc") / str(pid) / "stat").read_text(encoding="utf-8")
        start = int(stat.rsplit(")", 1)[1].split()[19])   # 第 22 字段 = 跳过 pid/comm 后第 20 个
        print(f"  PID={pid}  已跑 {int(uptime - start / hz)}s  {cmd}")
except (OSError, ValueError, IndexError, StopIteration) as e:
    for pid, cmd in hits:
        print(f"  PID={pid}  {cmd}")
    print(f"  （运行时长没读到：{type(e).__name__}: {e}）")
time.sleep(3)
size1 = side.stat().st_size if side.is_file() else -1
print(f"边车 {side.name}：{size0} → {size1} 字节（隔 3s 两次量）｜"
      + ("还在长 ⇒ 进程确实活着" if size1 > size0 else "没长 ⇒ 已停，或正卡在单次长调用里"))
if side.is_file():
    lines = [l for l in side.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()]
    # 逐样本行是 `[n] 长度 …`，数它就知道跑到第几条；最后一行原样印出来，
    # 卡住时能一眼看出卡在哪个样本（而不是只知道"没长"）。
    done = [l for l in lines if l.lstrip().startswith("[")]
    print(f"进度：逐样本行 {len(done)} 条｜文件共 {len(lines)} 行｜末行 mtime "
          f"{int(time.time() - side.stat().st_mtime)}s 前")
    if lines:
        print(f"  最后一行：{lines[-1][:150]}")
else:
    print("边车不存在 ⇒ 探针没带 PROBE_TEE 起，或已被清理")

