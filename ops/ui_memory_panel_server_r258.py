# -*- coding: utf-8 -*-
"""轮 258 呈现面夹具服务：把「记忆面板」在现役构建上跑起来，让屏上那两行逐字相同的记录被眼睛看过一次。

为什么要出图（§0.8 是硬要求）：轮 258 第一腿（`输出/scripts/probe_r258_panel_surface.py`，PANEL_RC=0）
只读到「源码＋接口复算」——它证明渲染段没有折叠/切片/重排、证明两行的**可见字段**逐字相同，
但那不是目视。未决 41 的呈现代价要写成"学生在面板上拿到两行除顺序外完全不可区分的记录"，
就必须有一张人眼看过的图。

桩法（比轮 247 更少一半假）：
  · 只桩 `engine.search_for_intent`（真检索会烧配额，§0.5：这一腿零配额）；
  · **不桩 `mentor.chat`/`chat_stream`**——`LLM_MOCK=1` 是产品自带的离线通道
    （`companion/plugins.py:30`、`companion/conversation/mentor.py:476/:1185`、`companion/intent/extractor.py:206`），
    轮 247 那次额外桩了 chat 是因为要摆一张指定形状的表格；这一腿不需要指定回复内容，少桩一处是一处；
  · 闸门链、清洗、Markdown 渲染、API 全部照跑。
  · `db_module.DB_PATH` 指临时目录 ⇒ 被跟踪的 `data/yanban.db` 一个字节都不碰（跑完用
    `git -C code/yanban status --porcelain data/yanban.db` 为空来收口）。

屏上那两行从哪来（这是本夹具的**设计**，不是碰运气）：走学生自己的那条 UI 通道——面板里的输入框
＋「记住」按钮，把**同一句**笔记点两次（`POST /memory/{pid}/note`，`router.py:470-481`，`text.strip()[:200]`
没有去重）。两次同分钟 ⇒ `list_memories` 的两行 `text`/`tag`/`source`/分钟串全同。另点第三句**不同**的
当同屏正对照（轮 247 J2 那条纪律：正对照与读数不同形 ⇒ 尺子没分辨力 ⇒ 读数作废）。
🔴 没有 SQL、没有直接写库、没有伪造 `created_at`。

判据不在这个文件里（本文件只出货），在 `ui_verify_r258_memory_panel.mjs` 文件头，跑前写死。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_memory_panel_server_r258.py [端口]
"""
from __future__ import annotations

import mimetypes
import os
import pathlib
import sys
import tempfile

os.environ.setdefault("LLM_MOCK", "1")

mimetypes.init()
for _ext, _mt in ((".js", "application/javascript"), (".mjs", "application/javascript"),
                  (".css", "text/css"), (".svg", "image/svg+xml"), (".json", "application/json"),
                  (".woff2", "font/woff2"), (".png", "image/png")):
    mimetypes.add_type(_mt, _ext)

REPO = r"E:\AIC智能体迁移包\code\yanban"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r258mem-"))

import companion.db as db_module                        # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

db_module.DB_PATH = TMP / "memory.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

A = {"id": "mem-a", "title": "Graph neural networks for anomaly detection",
     "abstract": "This paper surveys graph based anomaly detection on public benchmarks and "
                 "reports recall under unified evaluation protocols.",
     "citation_count": 120, "year": 2023, "open_access": True}
B = {"id": "mem-b", "title": "A survey of agent evaluation",
     "abstract": "This survey reviews 120 papers on multi-agent LLM systems and the "
                 "evaluation protocols they use to compare baselines.",
     "citation_count": 8, "year": 2021, "open_access": True}


def stub_search(intent, limit=8):
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"mem-a-{suffix}"}, {**B, "id": f"mem-b-{suffix}"}]


engine.search_for_intent = stub_search

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8198
    print(f"[r258-memory] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} 端口 {port}"
          f"（只桩检索一处，LLM 走产品自带 LLM_MOCK 通道，闸门/清洗/渲染/接口全照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
