"""轮 149 落档：外部池普查证据 g146 + 仪器冻结 25m + PINNED + 阻塞段落进这条已定位的堵点 + clock + 日志。

顺序照旧：先跑正常场取基线读数，再跑植入场证明仪器会红，sha 一律从磁盘现算。
"""
from __future__ import annotations

import hashlib
import os
import pathlib
import subprocess
import sys

MIG = pathlib.Path("E:/AIC智能体迁移包")
REPO = MIG / "code" / "yanban"
SCR = MIG / "输出" / "scripts"
EVD = REPO / "docs" / "evidence"
TEST = REPO / "tests2" / "test_measure_snapshot.py"
LOG = REPO / "docs" / "ITERATION_LOG.md"
RT = REPO / "docs" / "RUNTIME_STATE.md"
SNAP = REPO / "tools" / "snapshots" / "measure-20260925m"
PROBE = "probe_pool_readiness_local.py"
PY = REPO / ".venv" / "Scripts" / "python.exe"

BLOCK_ANCHOR = "- 云端 sslip https 本机不可达（err=35）：冻结面，不动它，只按基线复验。"
BLOCK_NEW = BLOCK_ANCHOR + """
- #25 规划层 A/B（轮 149 定位，`g146`）：外部提问池 206 条**逐条普查**，首问就进检索轮 0 条、
  其中 199 条一个槽位都没填上（topic/stage/goal/year/dl_level 各缺 206/206）。就算模型兜底通道
  把 topic 全拿到，confidence 上限也只有 0.231（`g145` 的 K6 实测），够不到 `ready_for_search`
  的放行阈值 ⇒ **这份池子内部不可能凑出分母**，起跑与否不取决于再跑一场，取决于先换中文料（＝#26）。
  口径注意：普查走的是规则通道（`LLM_MOCK=1`），所以 topic 那一维是**下界**不是产品实判。"""

LOG_NEW = """## 轮 149（2026-09-25 10:1x–10:3x）：#25 的堵点从"闸门"改判为"池子里根本没有槽位"——206 条逐条普查，零模型调用

轮 148 只有一例做证据（`mice killing` 拿到 topic 之后 `ready_for_search` 仍是 False）。一例不是率，
所以这一轮把整池量完：每条走**产品自己的** `extract_update` → `apply_update` → `compose_interview_reply`
/`wants_results`，一道判定都没重写；Z0 认路哨兵要求那句合取在 `prepare_context` 里逐字在且只在一处。

读数（`g146_pool_readiness_census_local.txt`，RC=3）：首问就放行的 **0 / 206** 条（门槛 POOL_MIN=46
从长跑源码现读）；`ready_for_search` 为真 **0** 条；confidence 直方图 **199 条一个槽位都没填上**、
7 条 <0.25；缺得最多的五个槽位一律是 206/206——topic、research_stage、user_goal、year_from、dl_level。
对照：g98 里线上真拿到过卡的那句中文放行=True（confidence 0.615），负对照"我刚入门，不知道做什么方向"
放行=False，方向相反 ⇒ 尺子分得开。
阈值 0.52 由 `ready_for_search` 的默认参数**现读**，不钉字面量（轮 46 那次改 0.62→0.52 已经证明它会动）。

**这一条把 #25 的"要不要起跑"改成了"起跑前先换料"**：结合轮 148 的 K6，模型通道就算把 topic 全补上，
confidence 也只到 0.231，离放行线还差一整排槽位 ⇒ 英语论坛求助句这个来源在**产品设计上**就不是它的输入分布。
#26（换掉自家提问）由此从"改进项"变成 #25 的前置条件，且换料方向明确：**带着研究处境说话的中文原话**。

仪器自证：`LLM_MOCK` 必须为真 + 给 `httpx.AsyncClient.post` 装雷（正常场触发 0）；
`PROBE_PLANT_TRIP=1` 主动撞一次雷 ⇒ 触发 1、红在 Z0b、RC=2。本轮零产品代码改动 ⇒ 不需要部署。
G1 338 passed / 5 deselected / RC=0（本轮零用例增减）。
"""

CLOCK_NEW = (
    "轮 149（2026-09-25 10:1x–10:3x，🔴 **#25 的堵点定性和轮 145/146 写的不是一回事**：外部提问池 206 条"
    "逐条普查（零模型调用，`LLM_MOCK=1`＋httpx 装雷触发 0，植入场 `PROBE_PLANT_TRIP=1` 红在 Z0b），"
    "首问就进检索轮 **0/206**、`ready_for_search` 为真 **0** 条、**199 条一个槽位都没填上**，"
    "缺得最多的五个槽位全是 206/206；对照按方向分开（g98 那句中文放行=True／conf 0.615，"
    "\"我刚入门，不知道做什么方向\"=False）。放行阈值 0.52 由 `ready_for_search` 默认参数现读。"
    "配上轮 148 的 K6（模型就算给 topic，confidence 也只到 0.231）⇒ 这份池子内部凑不出分母，"
    "#26 换料从改进项升级为 #25 的前置条件，方向＝带着研究处境说话的中文原话。"
    "证据 `g146_pool_readiness_census_local.txt`，仪器冻进 `measure-20260925m`；"
    "本轮零产品代码改动 ⇒ 不需要部署，G1 338 passed / 5 deselected / RC=0）"
)


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def crlf(path: pathlib.Path, text: str) -> bytes:
    nl = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    return text.replace("\r\n", "\n").replace("\n", nl).encode("utf-8")


def run(extra: dict, label: str, expect: tuple[int, ...]) -> tuple[int, str]:
    env = {k: v for k, v in os.environ.items() if k != "PROBE_PLANT_TRIP"}
    env["PYTHONUTF8"] = "1"
    env.update(extra)
    r = subprocess.run([str(PY), str(SCR / PROBE)], capture_output=True, text=True,
                       encoding="utf-8", cwd=str(REPO), env=env)
    out = (r.stdout or "").replace("\r\n", "\n")
    if r.returncode not in expect:
        raise SystemExit(f"判读：{label} RC={r.returncode} 不在 {expect} ⇒ 停手（RC=2）")
    if "判读：" not in out:
        raise SystemExit(f"判读：{label} 没有判定行 ⇒ 读数不作数（RC=2）")
    print(f"  {label}：RC={r.returncode}")
    return r.returncode, out


def main() -> int:
    rc_n, out_n = run({}, "① 正常场（普查）", (0, 3))
    rc_p, out_p = run({"PROBE_PLANT_TRIP": "1"}, "② 植入：主动撞雷", (2,))
    if "Z0b 不成立" not in out_p:
        raise SystemExit("判读：植入场没红在 Z0b ⇒ 雷是装饰，不落档（RC=2）")

    head = ("# 轮 149：外部提问池 206 条逐条普查——#25 的堵点到底在闸门还是槽位（零模型调用、零网络）\n"
            "# 命令：cd code/yanban && PYTHONUTF8=1 ./.venv/Scripts/python.exe "
            "../../输出/scripts/probe_pool_readiness_local.py\n"
            "#   第二段＝PROBE_PLANT_TRIP=1 的植入负控制（主动撞一次 httpx 雷，期望红在 Z0b、RC=2）\n"
            "# 判定不重写：逐条走产品自己的 extract_update → apply_update → compose_interview_reply/wants_results，\n"
            "#   合取形状由 Z0 认路哨兵比对 `prepare_context` 源码；放行阈值由 `ready_for_search` 默认参数现读。\n")
    ev = EVD / "g146_pool_readiness_census_local.txt"
    ev.write_bytes((head + f"\n===== ① 正常场（RC={rc_n}）=====\n{out_n}"
                    + f"\n===== ② 植入：主动撞一次真请求（RC={rc_p}）=====\n{out_p}").encode("utf-8"))
    print(f"证据落盘 {ev.name}｜{ev.stat().st_size} bytes")

    SNAP.mkdir(parents=True, exist_ok=True)
    dest, src = SNAP / PROBE, SCR / PROBE
    if dest.is_file() and dest.read_bytes() != src.read_bytes():
        raise SystemExit("判读：快照里已有一份不同字节的同名仪器 ⇒ 先查是谁改的（RC=2）")
    dest.write_bytes(src.read_bytes())
    digest = sha(dest)
    assert digest == sha(src), "冻结件与工作副本不同字节"
    (SNAP / "README.md").write_bytes((
        "轮 149 的普查量具：外部提问池逐条走产品自己的判定链，量「首问能不能进检索轮」与「槽位填到哪」"
        "（零模型调用：LLM_MOCK 必须为真 + httpx 装雷，植入场红在 Z0b）。\n\n"
        "读数：放行 0/206、`ready_for_search` 0 条、199 条一个槽位都没填上；正对照 g98 那句中文放行=True"
        "（confidence 0.615），负对照放行=False。confidence 上限 0.231 那条来自 g145 的 K6，不在本仪器里。\n\n"
        "| 文件 | sha256 |\n| --- | --- |\n"
        f"| `{PROBE}` | `{digest}` |\n").encode("utf-8"))
    print(f"快照 measure-20260925m 已冻结｜sha={digest[:16]}…（与工作副本逐字节核过）")

    raw = TEST.read_bytes()
    if b'"measure-20260925m"' in raw:
        print("PINNED：25m 已登记，跳过")
    else:
        key = b'"measure-20260925l": {'
        if raw.count(key) != 1:
            raise SystemExit("判读：PINNED 锚 key 不是恰好 1 次 ⇒ 停手（RC=2）")
        cut = raw.index(b"}", raw.index(key))
        tail = raw.index(b"\n}", cut)
        block = crlf(TEST, '    # 25m = 轮 149 的外部池普查（本机跑，判据全部现读产品函数/参数）。\n'
                          '    "measure-20260925m": {\n'
                          f'        "{PROBE}":\n            "{digest}",\n'
                          '    },\n')
        TEST.write_bytes(raw[:tail + 1] + block + raw[tail + 1:])
        if digest not in TEST.read_bytes().decode("utf-8"):
            raise SystemExit("判读：PINNED 写入后 sha 不在文件里 ⇒ 停手（RC=2）")
        print("PINNED：25m 已登记（sha 由磁盘现算）")

    rt = RT.read_bytes()
    if "#25 规划层 A/B（轮 149 定位" in rt.decode("utf-8"):
        print("阻塞段：已在，跳过")
    elif rt.count(BLOCK_ANCHOR.encode("utf-8")) != 1:
        raise SystemExit(f"判读：阻塞段锚点 {rt.count(BLOCK_ANCHOR.encode('utf-8'))} 次 ⇒ 停手（RC=2）")
    else:
        RT.write_bytes(rt.replace(BLOCK_ANCHOR.encode("utf-8"), BLOCK_NEW.encode("utf-8"), 1))
        print("阻塞段：#25 的堵点已按普查结论落进 RUNTIME_STATE")

    raw_l = LOG.read_bytes()
    if "## 轮 149" in raw_l.decode("utf-8"):
        print("ITERATION_LOG：轮 149 已在，跳过")
    else:
        LOG.write_bytes(raw_l + crlf(LOG, "\n" + LOG_NEW))
        print("ITERATION_LOG：轮 149 条目已追加")

    anchor = "clock: 轮 148（".encode("utf-8")
    rt = RT.read_bytes()
    if "clock: 轮 149（".encode("utf-8") in rt:
        print("clock：已是轮 149，跳过")
    elif rt.count(anchor) != 1:
        raise SystemExit(f"判读：clock 锚点 {rt.count(anchor)} 次 ⇒ 停手（RC=2）")
    else:
        RT.write_bytes(rt.replace(anchor, ("clock: " + CLOCK_NEW + "旧一轮 clock: 轮 148（").encode("utf-8"), 1))
        after = RT.read_bytes()
        if "clock: 轮 149（".encode("utf-8") not in after or after.count(anchor) != 1:
            raise SystemExit("判读：clock 自检不过 ⇒ 停手（RC=2）")
        print("clock：已推进到轮 149")
    return 0


if __name__ == "__main__":
    sys.exit(main())
