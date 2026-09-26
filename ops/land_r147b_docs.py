"""轮 147 补记落档：部署复量证据 g144 + 25k 登记 + 线上 build 行 + clock + 日志补记。"""
from __future__ import annotations

import hashlib
import pathlib
import sys

MIG = pathlib.Path("E:/AIC智能体迁移包")
ROOT = MIG / "code" / "yanban"
SCR = MIG / "输出" / "scripts"
EVD = ROOT / "docs" / "evidence"
TEST = ROOT / "tests2" / "test_measure_snapshot.py"
LOG = ROOT / "docs" / "ITERATION_LOG.md"
RT = ROOT / "docs" / "RUNTIME_STATE.md"
SNAP = ROOT / "tools" / "snapshots" / "measure-20260925k"

BUILD_ANCHOR = "线上 build：**轮 144 已部署**".encode("utf-8")
BUILD_NEW = ("线上 build：**轮 147 已部署**（`9f30425`；sync_cloud RC=0、探活 200、项目数 754→754、"
             "drift **RC=0**（45 个 .py 逐文件一致），**并加了线上行为复量**"
             "（`g144_deploy_verify_online.txt`，零模型调用：线上 `extractor.py` 的 sha256 以 `121c6d92` 开头、"
             "与本机提交份逐字节同，直接调线上那份函数六条全过——拉丁术语不再判壳、11 个水词照旧拦、"
             "「题目是 CRISPR 脱靶检测的深度学习模型」抽出 topic=CRISPR、无主题句仍不硬查；"
             "DB 的 mtime+size 跑前跑后逐位相同）。再往前一次是轮 144 已部署").encode("utf-8")

LOG_NEW = '''## 轮 147 补记（2026-09-25 09:2x–09:3x）：部署上线 + 线上零模型复量——「线上跑的就是这一版行为」这次是量出来的

本轮动的是 `companion/**` ⇒ 必须走部署，而且**不能只看部署回执**。轮 144 的教训摆在那儿：
`sync_cloud` RC=0 + drift 逐文件一致，两份闸门一起为一份根本没上线的修复背书（仓根 `leader.py`/
`orchestrator.py` 不在打包清单里）。所以这一场加的是**行为复量**：把线上那份 `extractor.py` 的 sha256
与本机提交份对账（一致才继续，否则 RC=2「后面的判定是给旧版做的」），再**直接调用线上那份函数**看判定：
`GNN`/`CRISPR` 不再判壳、`_BOILER_LATIN` 里 11 个水词逐条仍判壳、
「题目是 CRISPR 脱靶检测的深度学习模型」在线上抽出 `topic=CRISPR`、无主题句照旧不硬查。
六条全过 RC=0（`g144_deploy_verify_online.txt`）。零模型调用、零落库——DB 的 mtime+size 取在**任何产品函数
被调用之前**，跑完再取一次，逐位相同。

链路读数：`sync_cloud.py` RC=0（`/health` 200、项目数 754→754）、`check_cloud_drift.py` RC=0（45 个 .py
逐文件一致）。仪器字节从容器 `/tmp` 取回冻进 `measure-20260925k`（容器份与工作副本 sha 双向核过）。
G1 仍是 336 passed / 5 deselected / RC=0（本轮零用例增减）。
'''

CLOCK_NEW = (
    "轮 147 补记（2026-09-25 09:2x–09:3x，**已部署并做了线上行为复量**：sync RC=0（/health 200、"
    "754→754）＋drift RC=0（45 个 .py 逐文件一致）＋`probe_deployed_shell_guard.py` 零模型调用 RC=0——"
    "线上 `extractor.py` sha 以 `121c6d92` 开头、与本机提交份逐字节同，直接调线上函数六条全过"
    "（GNN/CRISPR 不再判壳、11 个水词照旧拦、「题目是 CRISPR 脱靶检测的深度学习模型」抽出 topic=CRISPR、"
    "无主题句仍不硬查），DB mtime+size 取在任何产品函数调用之前、跑完再取一次逐位相同。"
    "为什么不止步于部署回执：轮 144 就是 sync RC=0＋drift 逐文件一致却「部署了个寂寞」。"
    "仪器冻进 `measure-20260925k`；本轮零用例增减，G1 336 passed / 5 deselected / RC=0）"
)


def sha(p: pathlib.Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def crlf(path: pathlib.Path, text: str) -> bytes:
    nl = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    return text.replace("\r\n", "\n").replace("\n", nl).encode("utf-8")


def main() -> int:
    body = "\n".join(ln for ln in (SCR / "_r147_verify.txt").read_text(encoding="utf-8")
                     .replace("\r\n", "\n").split("\n") if not ln.startswith("上传 ")).rstrip()
    if "判读：" not in body:
        raise SystemExit("判读：复量输出里没有判定行 ⇒ 不落证据（RC=2）")
    head = ("# 轮 147：线上复量——部署后那份 extractor.py 是不是真按新口径判（零模型调用、零落库）\n"
            "# 命令：cd 迁移包根 && MSYS_NO_PATHCONV=1 PYTHONUTF8=1 uv run --no-project --python 3.12 --with paramiko \\\n"
            "#         输出/scripts/run_cloud_probe.py 输出/scripts/probe_deployed_shell_guard.py "
            "--expect-sha <本机 companion/intent/extractor.py 的 sha256>\n"
            "# （run_cloud_probe 自己打印的「上传 …」行不属于读数，已剥掉）\n")
    (EVD / "g144_deploy_verify_online.txt").write_bytes((head + body + "\n").encode("utf-8"))
    print(f"证据落盘 g144_deploy_verify_online.txt｜{(EVD / 'g144_deploy_verify_online.txt').stat().st_size} bytes")

    digest = sha(SNAP / "probe_deployed_shell_guard.py")
    raw = TEST.read_bytes()
    if b'"measure-20260925k"' in raw:
        print("PINNED：25k 已登记，跳过")
    else:
        key = b'"measure-20260925j": {'
        if raw.count(key) != 1:
            raise SystemExit("判读：PINNED 锚 key 不是恰好 1 次 ⇒ 停手（RC=2）")
        cut = raw.index(b"}", raw.index(key))
        tail = raw.index(b"\n}", cut)
        block = crlf(TEST, '    # 25k = 轮 147 的线上行为复量（既比字节也调线上函数），字节从容器 /tmp 取回。\n'
                          '    "measure-20260925k": {\n'
                          f'        "probe_deployed_shell_guard.py":\n            "{digest}",\n'
                          '    },\n')
        TEST.write_bytes(raw[:tail + 1] + block + raw[tail + 1:])
        if digest not in TEST.read_bytes().decode("utf-8"):
            raise SystemExit("判读：PINNED 写入后 sha 不在文件里 ⇒ 停手（RC=2）")
        print("PINNED：25k 已登记（sha 由磁盘现算）")

    rt = RT.read_bytes()
    if BUILD_NEW[:60] in rt:
        print("线上 build 行：已更新，跳过")
    elif rt.count(BUILD_ANCHOR) != 1:
        raise SystemExit(f"判读：线上 build 锚点 {rt.count(BUILD_ANCHOR)} 次 ⇒ 停手（RC=2）")
    else:
        RT.write_bytes(rt.replace(BUILD_ANCHOR, BUILD_NEW, 1))
        print("线上 build 行：轮 144 → 轮 147（带复量证据）")

    raw_l = LOG.read_bytes()
    if "## 轮 147 补记" in raw_l.decode("utf-8"):
        print("ITERATION_LOG：补记已在，跳过")
    else:
        LOG.write_bytes(raw_l + crlf(LOG, "\n" + LOG_NEW))
        print("ITERATION_LOG：轮 147 补记已追加")

    rt = RT.read_bytes()
    anchor = "clock: 轮 147（".encode("utf-8")
    if "clock: 轮 147 补记".encode("utf-8") in rt:
        print("clock：已是补记，跳过")
    elif rt.count(anchor) != 1:
        raise SystemExit(f"判读：clock 锚点 {rt.count(anchor)} 次 ⇒ 停手（RC=2）")
    else:
        new = ("clock: " + CLOCK_NEW + "旧一轮 clock: 轮 147（").encode("utf-8")
        RT.write_bytes(rt.replace(anchor, new, 1))
        after = RT.read_bytes()
        if "clock: 轮 147 补记".encode("utf-8") not in after or after.count(anchor) != 1:
            raise SystemExit("判读：clock 自检不过 ⇒ 停手（RC=2）")
        print("clock：已推进到轮 147 补记")
    return 0


if __name__ == "__main__":
    sys.exit(main())
