"""轮 119 补记一：跑到一半的接续信息 + 自报一次"跑期间改了仪器"。"""
import pathlib
import sys

LOG = pathlib.Path(r"E:\AIC智能体迁移包\code\yanban\docs\ITERATION_LOG.md")
HEAD = "### 轮 119 补记一：A/B 在跑，接续只要三条命令（另自报：跑期间我动了这台仪器）"

SECTION = """

### 轮 119 补记一：A/B 在跑，接续只要三条命令（另自报：跑期间我动了这台仪器）

**起跑时间**：2026-09-24 05:02（本机）。12 对 × 两臂 = 24 条回复上限，实测约 1.5 分钟/条 ⇒ 预计 05:4x 收尾。
料 = g98 靶子池去重后前 12 个真实提问；两臂逐情景交替（case i 先 A 后 B）。
哨兵已在真数据上生效：case 1 臂 A `计划=有`、臂 B `计划=无` ⇒ 打桩咬到了（S1 的前两条实测）。
⚠️ 这只是**逐条原始行**，按规矩不判任何聚合结论（`case 2 臂 A 卡 0` 就是供给抖的现场）。

**接续三条命令**（工作目录 `E:\\AIC智能体迁移包`，都不烧模型）：

    MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/fetch_probe_output.py \\
        code/yanban/docs/evidence/g99_plan_ab_n24.txt /tmp/probe_out_probe_plan_ab.txt
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/mutate_plan_ab_selfcheck.py
    PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe 输出/scripts/probe_plan_ab.py --selfcheck

判读不需要另写脚本：**聚合与判据是探针自己跑完整份后打印的**（S1/S2/S3/P1/P2 见本轮正文），
取回的那份文本末尾就是 `判读：…` 行 + 退出码。冻结成快照时**必须从容器取回 `/tmp/probe_plan_ab.py` 那份字节**
（用 `fetch_frozen_instruments.py`），不要复制工作副本。

🔴 **自报一次违规**：我在 05:03–05:05（跑期间）改了这台仪器的 `--selfcheck` 项——
把一项 M 拆成 M/N（新增"两条规划路径必须一起掐"的断言），并补了配套守卫
`mutate_plan_ab_selfcheck.py`（8 条变异全被抓、逐条红在该抓的项上）。
**改的只有自检层，判据与主逻辑一字未动**，所以这份读数仍然属于"跑的那一版"；
但规矩就是规矩：**钉进仓的字节必须等于产出读数的字节**，因此快照按上面那条从容器取回，
并在工作副本上重跑一次 `--selfcheck` 与变异守卫（14/14、8/8）作为"两版都在看着判据"的证据。
下次起长跑之前把仪器锁死：**跑期间只读，要改就等跑完**（这条已是我记在案的老规矩，本轮是第三次发生）。

**中途核对**（想知道是"在算"还是"已死"，别看本地管道）：

    PYTHONUTF8=1 uv run --no-project --with paramiko python 输出/scripts/probe_ps_check.py
"""


def main() -> int:
    text = LOG.read_bytes().decode("utf-8")
    if HEAD in text:
        print("补记一已在，不重复追加")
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
