# -*- coding: utf-8 -*-
"""轮 278 呈现面夹具服务：把**多列** markdown 表格（3/4/5 列）在现役构建上渲到屏上，量轮 277 那记
`table-layout:fixed` 修法在没样本的形状上会不会引入新红。

为什么量它（这不是新课题，是轮 277 那记修法自己的下游风险）：本轮全部证据（K1–K4、6em 取值）来自
**一张两列表**，而 `.report-prose table{table-layout:fixed;width:100%}` 是 `.report-prose` 下的
**全域作用域**——列越多，每列从 `100%` 里分到的宽度越少，未决 50 第一格登记的正是这件事没有样本。

派生来源（唯一锚点逐字取，不另造一份）：桩法、检索桩、`mentor.chat/chat_stream` 两处桩的形状、
临时库与 `LLM_MOCK=1`、四篇论文的 `citation_count` 反序（让正文那颗 `[1]` 当锚点正对照），
全部照 `输出/scripts/ui_table_narrow_server_r247.py`；**只把 REPLY 里的表格从一张换成四张**
（2 列对照 + 3/4/5 列），并在 5 列那张塞一格长不可断串（`https://arxiv.org/abs/2401.01234`）
以顺带量未决 50 第三格「长词会不会撑破定宽单元格」。
🔴 每张表必须**独占行块**（前后各留空行）——轮 247 首跑就是栽在这里，表格被当普通段落渲，
`querySelectorAll("table")` = 0，仪器判 T1 不过、RC=2。

判据不在本文件里（本文件只出货），在 `输出/scripts/ui_r278_multicol_table_shape.mjs` 文件头，跑前写死。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_multicol_table_server_r278.py [端口]
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

os.environ.setdefault("LLM_MOCK", "1")

import mimetypes

mimetypes.init()
for _ext, _mt in ((".js", "application/javascript"), (".mjs", "application/javascript"),
                  (".css", "text/css"), (".svg", "image/svg+xml"), (".json", "application/json"),
                  (".woff2", "font/woff2"), (".png", "image/png")):
    mimetypes.add_type(_mt, _ext)

REPO = r"E:\AIC智能体迁移包\code\yanban"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r278multicol-"))

import companion.db as db_module                        # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

db_module.DB_PATH = TMP / "multicol.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

A = {"id": "mc-a", "title": "Contrastive URL classification",
     "abstract": "We contrast normal and abnormal subgraphs and report state-of-the-art "
                 "recall on four public graph anomaly benchmarks with unified protocols.",
     "citation_count": 120, "year": 2023, "open_access": True}
B = {"id": "mc-b", "title": "A survey of agent evaluation",
     "abstract": "This survey reviews 120 papers on multi-agent LLM systems and the "
                 "evaluation protocols they use to compare baselines.",
     "citation_count": 8, "year": 2021, "open_access": True}


def stub_search(intent, limit=8):
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"mc-a-{suffix}"}, {**B, "id": f"mc-b-{suffix}"}]


engine.search_for_intent = stub_search

SEP = "\n\n"
# 2 列：与轮 277 基线同形的**对照表**（它的两档读数是量出来的：390 未修 2 枚压碎、修后 0 枚；
# 1280 未修 0 枚）⇒ 这台尺子的牙就用这一张来验，别拿没样本的多列表当对照。
T2 = ("| 形状 | 内容 |" + "\n"
      "| --- | --- |" + "\n"
      "| 一句话 | 图神经网络在异常检测里最常用的公开数据集是 KDD Cup 99。 |")
T3 = ("| 维度 | 方法 | 结论 |" + "\n"
      "| --- | --- | --- |" + "\n"
      "| 召回率 | DGCN | 0.92 |")
T4 = ("| 维度 | 方法 | 指标 | 年份 |" + "\n"
      "| --- | --- | --- | --- |" + "\n"
      "| 召回率 | DGCN | 0.92 | 2023 |")
T5 = ("| 维度 | 方法 | 指标 | 年份 | 出处 |" + "\n"
      "| --- | --- | --- | --- | --- |" + "\n"
      "| 召回率 | DGCN | 0.92 | 2023 | https://arxiv.org/abs/2401.01234 |")

REPLY = (
    "你要一句话，那就给一句话，不展开。" + SEP + T2 + SEP + T3 + SEP + T4 + SEP + T5 + SEP +
    "这篇在四个 public graph anomaly benchmarks 上 report 了 SOTA recall [1]。"
    "要改口径随时说，先把这一句用掉。")

from companion.conversation import mentor               # noqa: E402


async def fake_stream(*args, **kwargs):
    for i in range(0, len(REPLY), 40):
        yield REPLY[i:i + 40]


async def fake_chat(*args, **kwargs):
    # 🔴 照轮 247：`mentor.chat` 的两处调用点都写成 `run_async(chat(...))` ⇒ 桩必须返回协程。
    return REPLY


mentor.chat_stream = fake_stream
mentor.chat = fake_chat

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8278
    print(f"[r278-multicol] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"端口 {port}（只换检索与 LLM 通道，闸门/清洗/渲染全部照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
