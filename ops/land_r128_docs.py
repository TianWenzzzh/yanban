"""轮 128 落文档：RUNTIME_STATE 三处 + ITERATION_LOG 追加一节（同前两轮的锚点断言做法）。"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(r"E:/AIC智能体迁移包/code/yanban")
STATE = ROOT / "docs" / "RUNTIME_STATE.md"
LOG = ROOT / "docs" / "ITERATION_LOG.md"

CLOCK_OLD = "clock: 轮 1-127（2026-09-24 09:4x，🆕 **产物封面换成综述自己的标题**"
CLOCK_NEW = (
    "clock: 轮 1-128（2026-09-24 10:1x，🆕 **产物不再把 Python 的 list repr 印给用户**："
    "`engine.py:129` 把来源存成列表 `[source]`，产物用 `str()` 拼元信息 ⇒ 线上真实产物的 ref-1 印成 "
    "`2026｜Tsinghua Science and Technology｜['crossref']`（转义后是 `&#x27;`）。"
    "新增 `_text()`：列表→`·` 连接、其余→去空白字符串；参考文献的 年/期刊/来源 三格统一走它。"
    "🔴 这条又是**测试全绿、看图才见**的一类：夹具里的 source 一直写成干净字符串，"
    "真实数据是列表 ⇒ 判据要拿线上真产物核对（本轮 curl 后 `['` 与 `&#x27;` 计数都是 0）。"
    "G1 **290 passed / 5 deselected**（+2：列表渲染成词、纯字符串只出现一次）、部署 RC=0、drift RC=0，"
    "图 `g112_refs.png`。旧一轮 09:4x，🆕 **产物封面换成综述自己的标题**")

G1_OLD = "G1 pytest=288 passed"
G1_NEW = "G1 pytest=290 passed"

BUILD_OLD = "线上 build：**轮 127 已部署**（`28b1f88`；"
BUILD_NEW = ("线上 build：**轮 128 已部署**（`6e43d85`；sync_cloud RC=0、探活 200、项目数 754→754、drift RC=0。"
             "再往前一次是轮 127 的 `28b1f88`；")

LOG_ENTRY = """
## 轮 128（交付物：字段形状要以线上真数据为准）
- 维度：正确性（呈现层）。改动：`companion/artifact.py` 新增 `_text()`，参考文献的 年/期刊/来源 三格统一走它；
  列表用 `·` 连接，纯字符串原样，其余去空白。
- 依据：**线上真产物的 HTML**，不是本地夹具 —— `curl` 回来的 ref-1 是
  `… — 2026｜Tsinghua Science and Technology｜['crossref']`。根因在 `literature/engine.py:129`
  把来源存成列表 `[source]`，而渲染层用 `str()` ⇒ Python repr 漏进交付物。
- 度量：修后同一端点 `['` 计数 **0**、`&#x27;` 计数 **0**，ref-1 读作 `… ｜crossref`；截图 `g112_refs.png` 已亲眼看。
  本地侧顺带量到：117 条论文记录里 101 条 `source` 为空、16 条是 `["crossref"]` ⇒
  这个泄漏只在"带来源"的那批上发作，而线上产物恰好全是这一批。
- 验证：G1 290 passed / 5 deselected（+2 条：列表→词、字符串只出现一次，且都断言不出现 `['` 与 `&#x27;`）；
  部署 RC=0 → drift RC=0 → 线上 curl 复测。
- 已知限制：没去改 `engine.py` 的存储形状（列表是它的既有约定，别处按列表读）；
  这次只保证**呈现层不再漏 repr**。要统一存储形状得单独一轮并配数据迁移。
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
