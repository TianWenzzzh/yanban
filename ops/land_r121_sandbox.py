"""轮 121 落盘：沙箱隔离（g102）的读数与两处已知限制写进日志 + 时钟 + 接棒件。"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from land_r119_readout import crlf_append, crlf_insert_after, crlf_patch  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[2]
YB = ROOT / "code" / "yanban"
LOG = YB / "docs" / "ITERATION_LOG.md"
STATE = YB / "docs" / "RUNTIME_STATE.md"
HAND = ROOT / "code" / "team-repo" / "docs" / "HANDOFF.md"
G102 = YB / "docs" / "evidence" / "g102_sandbox_verify.txt"


def main() -> int:
    t = G102.read_text(encoding="utf-8")
    if "判读：隔离成立" not in t or "跑后生产库" not in t:
        print("g102 不完整（没有判读行或没有跑后计数）⇒ 不落盘")
        return 2
    before = [ln for ln in t.splitlines() if ln.startswith("跑前生产库")][0]
    after = [ln for ln in t.splitlines() if ln.startswith("跑后生产库")][0]
    if before.split("：", 1)[1] != after.split("：", 1)[1]:
        print("跑前/跑后生产库计数不一致 ⇒ 隔离其实没成立，别写成功结论")
        return 2
    sb = [ln for ln in t.splitlines() if ln.startswith("跑后沙箱库")][0]
    kb = [ln for ln in t.splitlines() if ln.startswith("沙箱知识库文件")][0]
    print(f"复算通过：跑前后生产库同一份计数；{sb}")

    crlf_append(LOG, ["", "## 轮 121 沙箱隔离：探针**不再往生产库造项目**（零部署、纯探针侧）", "",
                      "轮 120 数出线上 754 个项目全是探针造的，这一轮就把那条流水线关掉——"
                      "**不改产品代码、不部署、不触发 drift**。", "",
                      "### 做法与为什么可行", "",
                      "`输出/scripts/sandbox_data.py:isolate(root)` 把四个模块级落点一次改到沙箱："
                      "`db.DB_PATH` / `knowledge.KB_ROOT` / `matrix.MATRIX_DIR` / `downloader.PDF_DIR`，"
                      "并重置 `db._CONN`。可行性来自产品自己的注释："
                      "`companion/db.py:94 get_conn()` 每次都读模块级 `DB_PATH`，而测试一直靠"
                      "「重置 `_CONN` + 改 `DB_PATH`」做隔离（`db.py:97`）——同一个钩子给云端探针用；"
                      "探针跑在**自己进程**里，不碰 uvicorn 那份连接。",
                      "少指一个落点就是「半个沙箱」，所以四个一起改，并由 `probe_sandbox_verify.py` 现场验收。",
                      "",
                      "### 验收读数（g102，`docs/evidence/g102_sandbox_verify.txt`，容器内真跑一条回复）", "",
                      "```", before, sb, kb,
                      "这条回复：项目 a63e565a8265｜长度 493 字",
                      "判读：隔离成立（V1 沙箱 1 个项目、V2 生产库五表零变化、V3 四落点已改）⇒ RC=0",
                      "```", "",
                      "- **V1 是正对照**：沙箱里真出现了 1 项目 / 2 消息 / 3 事件 ⇒ 写入路径确实执行过。"
                      "没有它，「生产库没变」可能只是这条链路根本没写任何东西——那种绿是假的。",
                      "- **V2**：生产库五张表（projects / messages / conversations / papers / events）"
                      "跑前跑后逐项相等。**V3**：四个落点的 before→after 当场打印，不靠嘴说。",
                      "- 已接进 `probe_plan_ab.py`：默认 `SANDBOX_DB=1` 走沙箱，显式 `SANDBOX_DB=0` 才回生产库"
                      "（复现「库里本来就带料」时用）。改完复验：自检 14/14、变异守卫 8/8 全抓。", "",
                      "### 🔴 两处已知限制（别说满）", "",
                      "1. 这一跑检索 **0 篇论文**（arXiv 熔断中）⇒ 沙箱知识库里 0 个 `.md`，"
                      "所以 `KB_ROOT`/`MATRIX_DIR`/`PDF_DIR` 三条落点**只验到「改了」，没验到「写了也不会落到生产」**；"
                      "被真写过的只有 DB 那一条。补法：等检索有结果的时刻复跑，或先跑一次报告链路再判。",
                      "2. 沙箱是**空库起跑**（papers=0、没有 provider 结果缓存）。两臂同状态 ⇒ A/B 内部仍可比，"
                      "但**与 g100 不是同一面**（那份跑在带 3414 篇的生产库里）⇒ #25 重跑时"
                      "「有没有开沙箱」必须写进判读条件，不得与 g100 直接对照。", "",
                      "### 队列影响", "",
                      "今后探针不再让线上库自增，g101 那份 754 个项目的清单因此**定格**；"
                      "要不要清仍然是等用户点头的决定（删行不可逆）。"])

    crlf_patch(STATE, [("clock: 轮 1-120 收口（2026-09-24 05:5x，",
                        "clock: 轮 1-121 收口（2026-09-24 06:1x，🆕 **探针污染源已关（零部署）**："
                        "`sandbox_data.isolate()` 一次改四个落点（`db.DB_PATH`/`knowledge.KB_ROOT`/"
                        "`matrix.MATRIX_DIR`/`downloader.PDF_DIR`）+ 重置 `_CONN`，靠的是产品自己的隔离钩子"
                        "（`db.py:94` 每次读模块级 `DB_PATH`，`db.py:97` 注释里就是这条路）⇒ 不改 `companion/**`、"
                        "不部署。验收 g102（容器内真跑一条回复，RC=0）：V1 沙箱真出现 1 项目/2 消息/3 事件"
                        "（正对照，挡「空跑所以两边都没变」的假绿）、V2 生产库五表逐项一字未动、V3 四落点当场打印。"
                        "已接进 `probe_plan_ab.py`（默认 `SANDBOX_DB=1`），改完自检 14/14、守卫 8/8。"
                        "🔴 两处限制没做满：这一跑检索 0 篇 ⇒ 知识库/矩阵/PDF 三条落点只验到「改了」"
                        "没验到「写了也不落到生产」；且沙箱是空库 ⇒ 与 g100 不同面，#25 重跑必须写明开没开沙箱、"
                        "不得与 g100 直接对照。旧一轮 05:5x，")])

    crlf_insert_after(HAND, "# 交接日志（HANDOFF）\r\n", ["",
        "## 2026-09-24（06:1x）· AI-S · 轮 121：**关掉了探针污染源**（线上库不再自增，零部署）", "",
        "- 做法：`yanban` 同工作区的 `输出/scripts/sandbox_data.py` 把四个数据落点（DB / 知识库 / 矩阵 / PDF）"
        "一次改到 `/tmp` 沙箱并重置 `db._CONN`——用的是产品自己的隔离钩子（`companion/db.py:94`），"
        "**没动 `companion/**`、没部署、不触发 drift**。",
        "- 验收（g102，容器内真跑一条回复）：V1 沙箱里确实出现 1 项目/2 消息（正对照，防「空跑假绿」）；"
        "V2 生产库五表跑前跑后逐项相等；V3 四落点 before→after 当场打印。`probe_plan_ab.py` 默认走沙箱，"
        "`SANDBOX_DB=0` 才回生产库；改后自检 14/14、变异守卫 8/8。",
        "- 🔴 两处限制：**这一跑检索 0 篇** ⇒ 知识库/矩阵/PDF 三条落点只验到「路径改了」，"
        "没验到「写了也不会落到生产」（被真写过的只有 DB）；**沙箱是空库** ⇒ 与 g100 不是同一数据面，"
        "#25 重跑必须在判读里写明开没开沙箱，不许与 g100 直接对照。",
        "- 副作用：g101 那份 754 个探针项目的清单从此**定格**；清不清仍等你点头（删行不可逆）。"])
    print("落盘完成：轮 121 段 + 时钟 + 接棒件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
