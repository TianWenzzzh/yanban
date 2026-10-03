# -*- coding: utf-8 -*-
"""轮 249 呈现面夹具服务：让删除链**当场造出两型残迹**，再用浏览器量哪一型读者看得见。

为什么还要一支夹具服务（轮 248 已经量完机制，那格不在这里）：
 · 轮 248 〔实测〕删越界角标必留残迹，出厂两型——A「空白+句读」与 B「连续空白」，型别由标记两侧字节决定；
 · 但那是**字节层**。§4 的呈现轴要的是"读者一眼读得对"，而 `grep -rn "white-space" webui/src` 零命中
   只说明没显式声明、按 CSS 默认应当折叠连续空白——那是**推断**。本轮把它换成屏上读数：
   A 型折叠后仍是「词 + 一个空格 + 句号」（看得见），B 型折叠后两格并成一格（看不见）。
   两型的可见性差一栏，未决 34 的处置①「认它合格」到底还剩几格代价，取决于这个差。

桩法沿用轮 247（`ui_table_narrow_server_r247.py`）：只桩 `engine.search_for_intent` 与 `mentor.chat`/`chat_stream`，
**闸门链、清洗、Markdown 渲染全部照跑**；`db_module.DB_PATH` 指临时目录 ⇒ 不碰被跟踪的 `data/yanban.db`；
零真检索、零模型调用（LLM_MOCK=1）。🔴 `mentor.chat` 必须是**协程**（`mentor.py:1142`/`:1167` 走 `run_async(chat(...))`）。

两篇真桩论文 ⇒ 编号 1、2 在范围内（正对照，会被渲成可点锚），3、4 越界（必被删、当场留残迹）。
回复里三种形态各占一句，且都带哨兵 `R249VISIBLE`（清洗链看不见拉丁字母词面，删不掉它）：
  正对照「这篇综述 reviews papers [1]。」  A 型「…SOTA recall [3]。」  B 型「这篇 [4] 给了协议，…」

用法（起之前先按端口确认它空着；用完按监听 PID 停，别用 `kill $!`）：
  PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_residue_visible_server_r249.py 8207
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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r249vis-"))

import companion.db as db_module                        # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

db_module.DB_PATH = TMP / "visible.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

A = {"id": "vis-a", "title": "A survey of agent evaluation",
     "abstract": "This survey reviews papers on multi-agent LLM systems and the evaluation "
                 "protocols they use to compare baselines.",
     "citation_count": 8, "year": 2021, "open_access": True}
B = {"id": "vis-b", "title": "Spectral outlier scoring",
     "abstract": "We propose spectral outlier scoring that flags anomalous nodes without "
                 "labels and validate it on three public datasets.",
     "citation_count": 45, "year": 2024, "open_access": False}

SENTINEL = "R249VISIBLE"

# 🔴 三句各管一型，编号 1 在范围内（必须留着并渲成可点锚）、3/4 越界（必被删并当场留残迹）。
#    A 型：标记前留白、后跟句号；B 型：标记两侧都留白 ⇒ 出货后是「这篇  给了」。
REPLY = (
    f"{SENTINEL} 这轮给三格对照，用来量删掉越界角标之后屏上留下什么。"
    "这篇综述 reviews papers [1]。这是范围内角标，必须原样留着并且能点。"
    "这篇 report 了 SOTA recall [3]。这是 A 型，标记前面留白、后面跟句号。"
    "这篇 [4] 给了可复现协议，值得先看。这是 B 型，标记两侧都留白。"
    f"要改口径随时说，先把 {SENTINEL} 这一屏用掉。")


def stub_search(intent, limit=8):
    """两篇固定论文，id 跟项目走（papers.id 是主键，跨项目复用同一 id 会撞 PK）。"""
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"vis-a-{suffix}"}, {**B, "id": f"vis-b-{suffix}"}]


engine.search_for_intent = stub_search

from companion.conversation import mentor               # noqa: E402


async def fake_stream(*args, **kwargs):
    for i in range(0, len(REPLY), 40):
        yield REPLY[i:i + 40]


async def fake_chat(*args, **kwargs):
    return REPLY


mentor.chat_stream = fake_stream
mentor.chat = fake_chat

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8207
    print(f"[r249-visible] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} 端口 {port}"
          f"（只桩检索与 LLM 通道，闸门/清洗/渲染全照跑；出货正文里 A/B 两型残迹由产品自己造）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
