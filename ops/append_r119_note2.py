"""轮 119 补记二：#24 做成一条命令，第一次真跑就抓到三个真缺陷。"""
import pathlib
import sys

LOG = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")
HEAD = "### 轮 119 补记二：部署后巡检串成一条命令；**离线夹具 6/6 全绿的同时，真跑第一次就坏三处**"

SECTION = """

### 轮 119 补记二：部署后巡检串成一条命令；**离线夹具 6/6 全绿的同时，真跑第一次就坏三处**

任务 #24 落地：`输出/scripts/post_deploy_checks.py` 把部署后的核对串成一条命令，三步按顺序——
**0) 并发护栏**（容器里还有探针在跑就不起跑）→ **1) 逐文件 sha 对账**（`check_cloud_drift.py`，漂移就不往下走）
→ **2) 两把尺口径差巡检**（`probe_trace_vs_count.py`，只读、零模型调用）。
退出码三态以上且分开：0 两步都过／3 分母不足（**未测不是通过**）／4 有漂移／2 护栏拦住或仪器不工作；
6 项离线夹具（含"红在该拦的那一步"与"解析不到就按拦住算，不许默认放行"）全过。

🔴 **但离线夹具 6/6 全绿的同时，第一次真跑就抓到三个缺陷**——全都是"调的是哪台机器、哪个解释器"这类
离线夹具结构上覆盖不到的东西：

1. **护栏自己是假绿的**：步骤 0 我用 `uv run python 输出/scripts/probe_ps_check.py` 在**本机 Windows**上跑了它。
   那里没有 `/proc`，`glob("/proc/[0-9]*")` 得到空集 ⇒ 它照原样印 `探针进程：0 个` ⇒
   护栏读成"没探针在跑"**放行**。修：`probe_ps_check.py` 开头加"没有 /proc ⇒ 不在容器里，
   进程清单不可信，**不报 0**"并 `exit(2)`；实测本地现在 RC=2。
   这正是轮 118 那条的镜像：**"看不见"与"看见了是 0"是两种不同的事实**，让仪器只有后者才许印数字。
2. **解释器换错**：步骤 1 用 `sys.executable`（= yanban 的 `.venv`）起 `check_cloud_drift.py`，
   那个 venv 里没有 paramiko ⇒ `ModuleNotFoundError`，判读印成 `「drift」判 blocked`。
   修：跟另外两步一样走 `uv run --with paramiko`。这条红至少是**诚实的**（它说"仪器不工作"而不是"通过"）。
3. **🔴 进度指的是上一支探针的进度**：`probe_ps_check.py` 的边车路径**写死成 `probe_out_probe_gate_yield_v2.txt`**
   （g98 那一份）。A/B 正在跑时它印出"逐样本行 76 条｜末行 mtime 4530s 前"——数字全真，**说的是昨天的跑**。
   修：挑 `/tmp/probe_out_*.txt` 里最近写入的那份并把文件名一起印出来自证。
   实测（A/B 跑到第 14 条时）：`边车 probe_out_probe_plan_ab.txt…｜进度：逐样本行 14 条…｜9s 前` ✅。

**这条要记牢**：新写的"把几步串起来"的命令，**第一次必须当场真跑一次**（哪怕只是被护栏拦住的那种跑）。
离线夹具只能证明判据函数在样例上对，证明不了它调的是哪台机器、哪个解释器、读的是谁的日志——
上面 3 个缺陷没有一个是"逻辑错"，全是**接线错**，而接线只有跑一次才知道。

顺带：护栏在真实场景里已经用上一次——A/B 在飞时我试着起部署后巡检，它点名
`PID=4001 已跑 720s python -u /tmp/probe_plan_ab.py …` 并 RC=2 拒绝起跑。
"""


def main() -> int:
    text = LOG.read_bytes().decode("utf-8")
    if HEAD in text:
        print("补记二已在，不重复追加")
        return 2
    before = text.count("\n")
    LOG.write_bytes((text + SECTION.replace("\n", "\r\n")).encode("utf-8"))
    chk = LOG.read_bytes().decode("utf-8")
    n = SECTION.count("\n")
    ok = (chk.count("\r") == chk.count("\n") and "\r\r\n" not in chk
          and chk.count("\n") == before + n and chk.startswith(text))
    print(f"append {'OK' if ok else 'FAIL'}｜行 {before} → {chk.count(chr(10))}（+{n}）｜"
          f"CR {chk.count(chr(13))} LF {chk.count(chr(10))}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
