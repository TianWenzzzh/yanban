"""等长跑探针收尾：一台只读轮询器，看到边车里那行收尾标记就退出（或边车长时间不长就报警）。

为什么要有它：判长跑只能等它跑完（部分样本不许手算），而我每三分钟问一次会一次吃掉一整轮上下文。
把它变成一条后台命令，跑完自己回来报信。

判据只看**收尾那一行**，不看进程：容器里没有 pkill、`ps` 还曾把活进程报成"无进程"，
所以"边车不再长 + 没有收尾行"才是"中途死了"的可靠形状（连续 6 次不长 ≈ 5 分钟）。

🔴 2026-09-24 修的两处同源缺陷（都是"写死上一支探针"）：
① 边车路径原来硬编码成 `probe_out_probe_gate_yield_v2.txt` ⇒ 换一支探针就会去等一份**已经跑完的旧文件**，
   第一眼就报"跑完了"。现在默认取 `/tmp` 里最近写入的那份边车，并把它印出来自证（要指定就 `--side <路径>`）。
② 收尾标记原来只认 `^样本：`（gate_yield 那支的）。现在认**全系列共用的一套**（与
   `fetch_probe_output.py` 的 TAIL 同集合 + `样本：`/`合计：`），新探针只要按约定印其中一行就能被等。

用法：PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/wait_probe_done.py [超时分钟=45]
                                                      … wait_probe_done.py --side /tmp/probe_out_probe_plan_ab.txt 30
退出码：0=跑完（有收尾行）；3=疑似中途死；4=超时仍在跑；2=仪器/连不上/读不到边车。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

CONTAINER = "yanban-leader-1"
# 各探针自己的收尾行前缀（逐个探针去源码核对过；新增探针必须印其中一种，否则等不到）
FINAL = "^样本：|^合计：|^=== 汇总|^结论：|^现场已存|^判读："
GROW_LIMIT = 6            # 连续多少次量到同样行数就判"没在长"（每次间隔 POLL 秒）
POLL = 50


def main() -> int:
    args = sys.argv[1:]
    side = next((args[i + 1] for i, a in enumerate(args[:-1]) if a == "--side"), "")
    limit = (float(next((a for a in args if a.replace(".", "").isdigit()), 45)) or 45) * 60
    try:
        import paramiko
        from run_blind_eval import HOST, password
    except Exception as e:  # noqa: BLE001 - 缺依赖与连不上都是"仪器问题"，不能当成"没跑完"
        print(f"RC=2 仪器起不来（缺依赖或 import 失败）：{type(e).__name__}: {e}")
        return 2
    c = paramiko.SSHClient()
    c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        c.connect(HOST, username="root", password=password(), timeout=25)
    except Exception as e:  # noqa: BLE001
        print(f"RC=2 连不上 {HOST}：{type(e).__name__}: {e}")
        return 2

    def ask(cmd: str) -> str:
        _, out, err = c.exec_command(f"docker exec {CONTAINER} sh -c {cmd}", timeout=40)
        return (out.read().decode("utf-8", "replace") + err.read().decode("utf-8", "replace")).strip()

    if not side:
        side = ask("'ls -t /tmp/probe_out_*.txt 2>/dev/null | head -1'")
        if not side.startswith("/tmp/probe_out_"):
            print(f"RC=2 /tmp 里找不到边车（读到 {side[:80]!r}）⇒ 探针没带 PROBE_TEE 起，或在别的容器；"
                  "这不是「没跑完」，是等错了地方")
            c.close()
            return 2
    print(f"盯的边车：{side}（收尾行认：{FINAL}）", flush=True)

    t0 = time.time()
    last, flat, lines = -1, 0, -1
    while time.time() - t0 < limit:
        got = ask(f"'grep -c -E \"{FINAL}\" {side} 2>/dev/null; wc -l < {side} 2>/dev/null'")
        parts = got.split()
        if not parts or not parts[0].isdigit():
            print(f"RC=2 读不到边车（{got[:120]!r}）⇒ 这是仪器问题，不能当成跑完了")
            c.close()
            return 2
        done, lines = int(parts[0]), int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else -1
        mins = int((time.time() - t0) / 60)
        print(f"[{mins:3d}m] 收尾行 {done}｜边车 {lines} 行", flush=True)
        if done:
            print(f"RC=0 跑完了（等 {mins} 分钟）⇒ 取回并判读：\n"
                  f"  MSYS_NO_PATHCONV=1 python 输出/scripts/fetch_probe_output.py "
                  f"code/yanban/docs/evidence/<编号>_<名字>.txt {side}\n"
                  f"  聚合结论只由该探针自己的判读段打印（部分样本不许手算）")
            c.close()
            return 0
        flat = flat + 1 if lines == last else 0
        last = lines
        if flat >= GROW_LIMIT:
            print(f"RC=3 边车连续 {flat} 次停在 {lines} 行（≈{flat * POLL}s）且没有收尾行"
                  f"⇒ 疑似中途被杀：先 probe_ps_check 看进程与这份边车的进度行")
            c.close()
            return 3
        time.sleep(POLL)
    print(f"RC=4 等了 {int(limit / 60)} 分钟仍没收尾行（最后 {lines} 行）⇒ 还在跑，别拿部分样本判")
    c.close()
    return 4


if __name__ == "__main__":
    sys.exit(main())
