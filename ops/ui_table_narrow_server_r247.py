# -*- coding: utf-8 -*-
"""轮 247 呈现面夹具服务：把「一句话」形状回成 **markdown 小表格** 的那一轮渲到屏上，量窄屏会不会把它压碎。

为什么量它（读数来源是**旧截图**，本轮要在现役构建上复现）：轮 240 那批 n=8 的 16 张图本轮才逐张看完，
其中两格（`r240s3/s4`）交付气泡是「形状 | 内容」两行小表格——1280 档首列已折成「一句 / 话」，
390 档表头「形状」被压成「形 / 状」一字一行。未决 24 已拍板"表格算满足一句话"，那是**内容**那一格；
**布局**这一格没人量过，也没有任何闸门看得见（闸门只看文本）。

判据不在本文件里（本文件只出货），在 `ui_verify_r247_table_narrow.mjs` 文件头，跑前写死。

桩法照轮 245/246：只换 `engine.search_for_intent` 与 `mentor.chat`/`chat_stream`，
**闸门链、清洗、Markdown 渲染全照跑**；`db_module.DB_PATH` 指临时目录 ⇒ 不碰被跟踪的 `data/yanban.db`，
零真检索、零模型调用（LLM_MOCK=1）。四篇论文的 `citation_count` 仍与相关度反序，好让正文那颗 `[1]`
当"锚点还活着"的正对照。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_table_narrow_server_r247.py [端口]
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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r247table-"))

import companion.db as db_module                        # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

db_module.DB_PATH = TMP / "table.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

A = {"id": "tbl-a", "title": "Contrastive URL classification",
     "abstract": "We contrast normal and abnormal subgraphs and report state-of-the-art "
                 "recall on four public graph anomaly benchmarks with unified protocols.",
     "citation_count": 120, "year": 2023, "open_access": True}
B = {"id": "tbl-b", "title": "A survey of agent evaluation",
     "abstract": "This survey reviews 120 papers on multi-agent LLM systems and the "
                 "evaluation protocols they use to compare baselines.",
     "citation_count": 8, "year": 2021, "open_access": True}


def stub_search(intent, limit=8):
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"tbl-a-{suffix}"}, {**B, "id": f"tbl-b-{suffix}"}]


engine.search_for_intent = stub_search

# 表格照轮 240 真出货的形状写（表头「形状 | 内容」＋一行两列）；正文另带一颗单号角标当锚点正对照。
# 🔴 表格必须**独占行块**（前后各留一个空行）：首跑我把表格直接拼在中文句子后面，产品按 markdown
# 规矩把它当普通段落渲（屏上是字面 `| 形状 | 内容 |`，`document.querySelectorAll("table")` = 0），
# 仪器当场判 T1 不过、RC=2，没有替我把"没表格"读成产品缺陷。
TABLE = (
    "\n\n| 形状 | 内容 |\n"
    "| --- | --- |\n"
    "| 一句话 | 图神经网络在异常检测里最常用的公开数据集是 KDD Cup 99。 |\n\n")

REPLY = (
    "你要一句话，那就给一句话，不展开。" + TABLE +
    "这篇在四个 public graph anomaly benchmarks 上 report 了 SOTA recall [1]。"
    "要改口径随时说，先把这一句用掉。")

from companion.conversation import mentor               # noqa: E402


async def fake_stream(*args, **kwargs):
    for i in range(0, len(REPLY), 40):
        yield REPLY[i:i + 40]


async def fake_chat(*args, **kwargs):
    # 🔴 `mentor.chat` 的两处调用点都写成 `run_async(chat(...))`（`mentor.py:1142`、`:1167`）
    # ⇒ 桩必须返回**协程**，返回字符串会让 `asyncio.run` 抛 TypeError、端点 500、屏上只剩
    #   「网络异常，研伴没能连上服务。」。轮 245/246 那两支夹具把 `chat` 写成同步 lambda 一直没炸，
    #   只是因为界面走的是流式那条 ⇒ 那半截桩其实从没被调用过。
    return REPLY


mentor.chat_stream = fake_stream
mentor.chat = fake_chat

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8199
    print(f"[r247-table] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"端口 {port}（只换检索与 LLM 通道，闸门/清洗/渲染全部照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
