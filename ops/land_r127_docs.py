"""轮 127 落文档：RUNTIME_STATE 三处 + ITERATION_LOG 追加一节（同轮 126 的做法）。

锚点必须"恰好命中一次"，换行风格必须没被翻（这仓 .md 是纯 LF）。
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban")
STATE = ROOT / "docs" / "RUNTIME_STATE.md"
LOG = ROOT / "docs" / "ITERATION_LOG.md"

CLOCK_OLD = "clock: 轮 1-126（2026-09-24 09:1x，🆕 **产物自己报「可核对性」"
CLOCK_NEW = (
    "clock: 轮 1-127（2026-09-24 09:4x，🆕 **产物封面换成综述自己的标题**：h1 原先拿项目名，"
    "而项目名就是用户那句被截断的开场白（线上真图：「我已经读了二十来篇多智能体协作的论文，想整理成一」），"
    "当文档标题读不通 ⇒ 有 report 笔记时 h1 用它自己的标题（综述：…），项目名退到 meta 副行不丢信息；"
    "没有报告时仍用项目名，且同名时不重复印第二遍。G1 **288 passed / 5 deselected**（+3 条，含"
    "「恶意报告标题不得逃成标签」）、部署 RC=0、drift RC=0、线上 curl 核对 "
    "`<h1>综述：多智能体协作</h1>` + `项目：我已经读了…`，图 `g110_cover.png`（亲眼看：封面读得通了）。"
    "旧一轮 09:1x，🆕 **产物自己报「可核对性」")

G1_OLD = "G1 pytest=285 passed"
G1_NEW = "G1 pytest=288 passed"

BUILD_OLD = "线上 build：**轮 126 已部署**（`f2ca781`；"
BUILD_NEW = ("线上 build：**轮 127 已部署**（`28b1f88`；sync_cloud RC=0、探活 200、项目数 754→754、drift RC=0。"
             "再往前一次是轮 126 的 `f2ca781`；")

LOG_ENTRY = """
## 轮 127（交付物：封面得读得通）
- 维度：可用性。改动：`companion/artifact.py` 的 h1 从"项目名"改成"有综述就用综述自己的标题"，
  项目名退到 meta 副行（`项目：…`）；两者同名时副行不出现。
- 依据是**看图**而不是测试：轮 126 那张 `g108_real_artifact.png` 顶部印的是
  「我已经读了二十来篇多智能体协作的论文，想整理成一」——项目名在产品里就是用户开场白的截断，
  15 条安全/锚点测试对它全绿，因为它不是安全问题，是"这份东西能不能拿给别人看"。
- 度量：G1 288 passed / 5 deselected（+3：有报告 / 无报告回落 / 恶意标题不得逃成标签）；
  部署 RC=0 → drift RC=0 → 线上 curl `<h1>` 与 `项目：` 逐项核对 → 截图 `g110_cover.png` 亲眼看。
- 已知限制：报告标题本身是 `综述：{topic[:40]}`，topic 仍可能被截断；这一轮只保证"封面用报告的名字"，
  没动截断规则（那是产品对 topic 的统一约定，改它要连带改笔记文件名与双链）。
"""


def patch(path: pathlib.Path, pairs: list[tuple[str, str]], append: str = "") -> None:
    raw = path.read_bytes()
    text = raw.decode("utf-8")
    cr, lf = text.count("\r"), text.count("\n")
    for old, new in pairs:
        n = text.count(old)
        if n != 1:
            print(f"锚点命中 {n} 次（要 1 次）：{path.name} :: {old[:40]}… ⇒ 不落盘")
            sys.exit(2)
        text = text.replace(old, new)
    if append:
        if not text.endswith("\n"):
            text += "\n"
        text += append
    out = text.encode("utf-8")
    after = out.decode("utf-8")
    if cr != after.count("\r") or lf > after.count("\n"):
        print(f"换行风格被动了（CR {cr} / LF {lf}）⇒ 不落盘")
        sys.exit(2)
    path.write_bytes(out)
    print(f"已写 {path.name}：{len(raw)} → {len(out)} 字节")


patch(STATE, [(CLOCK_OLD, CLOCK_NEW), (G1_OLD, G1_NEW), (BUILD_OLD, BUILD_NEW)])
patch(LOG, [], LOG_ENTRY)
