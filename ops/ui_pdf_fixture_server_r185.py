# -*- coding: utf-8 -*-
"""轮 185 B5 取证夹具服务：本地起一个**只把检索、下载与 LLM 换成桩**的 leader，用来目视验收「引用→第几页」。

为什么还要再造一份夹具：B5 要判的是"点角标之后，那一格有没有真的写出第几页 · 哪一节，
以及找不到时有没有明说找不到"——这三件事都必须在一篇**真有缓存 PDF** 的论文上看。
r184 那份夹具没有 PDF（库内 PDF 恒 0），拿它验 B5 只能验到"没定位到页"那一支。

桩法（都在本进程内，不改产品代码）：
 · engine.search_for_intent → 一篇固定论文 + **顺手把三页 PDF 写进本项目缓存目录**（pdf_file 指过去）；
   PDF 的正文是逐字可核对的：第 3 页 Experiments 里那句就是回复要引的那句。
 · downloader.download_pdf → 直接回那个本地路径：抽屉里的 iframe 因此不需要联网下载
   （🔴 取证服务不许去碰真实出版方，那是花配额与留痕两件事）。
   这条桩能生效是因为路由里是 `from ... import download_pdf` **写在函数体内**，每次调用重新取模块属性。
 · mentor.chat / mentor.chat_stream → 固定回复，闸门照原样跑（轮 183 的教训：换 ask_stream 会被 repair() 绕过）。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_pdf_fixture_server_r185.py 8169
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
                  (".woff2", "font/woff2"), (".png", "image/png"), (".pdf", "application/pdf")):
    mimetypes.add_type(_mt, _ext)

REPO = r"E:\AIC智能体迁移包\code\yanban"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r185pdf-"))

import pymupdf                                        # noqa: E402
import companion.db as db_module                       # noqa: E402
import companion.knowledge as knowledge                # noqa: E402
from companion.paper import downloader                 # noqa: E402
from companion.literature import engine                # noqa: E402

db_module.DB_PATH = TMP / "pdf.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

# 回复要引的那两句，一句在 PDF 第 3 页正文里（该报页码），一句只在摘要里（该报"没定位到页"）
PDF_SENTENCE = "We compare three baselines over two years of measured data on 96 sites."
ABSTRACT = ("This paper evaluates statistical and machine-learning baselines "
            "for photovoltaic power prediction.")
FILENAME = "paper.pdf"


def write_pdf(pid: str) -> pathlib.Path:
    """三页：第 1 页 Introduction、第 2 页无新标题（仍属 Introduction）、第 3 页 Experiments。"""
    path = downloader.PDF_DIR / pid / FILENAME
    path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    p1 = doc.new_page()
    p1.insert_text((72, 90), "Introduction", fontsize=14)
    p1.insert_text((72, 130), "Photovoltaic power prediction remains hard because inputs vary.")
    p2 = doc.new_page()
    p2.insert_text((72, 130), "Prior work mostly reports one site over a single season only.")
    p3 = doc.new_page()
    p3.insert_text((72, 90), "Experiments", fontsize=14)
    p3.insert_text((72, 130), PDF_SENTENCE)
    doc.save(str(path))
    doc.close()
    return path


def stub_search(intent, limit=8):
    pid = (getattr(intent, "project_id", "") or "")
    if not pid:
        return []
    write_pdf(pid)
    return [{"id": f"pdf-{pid[-8:]}", "title": "Baseline models for solar output prediction",
             "abstract": ABSTRACT, "year": 2025, "citation_count": 12, "open_access": True,
             "pdf_file": FILENAME}]


engine.search_for_intent = stub_search


async def fake_download_pdf(paper, project_id):
    """抽屉要 iframe：直接给本地那份，绝不联网。"""
    path = downloader.PDF_DIR / project_id / FILENAME
    return path if path.exists() else None


downloader.download_pdf = fake_download_pdf

REPLY = (
    "你要找光伏功率预测里还没人做的点，那就先把「别人报过的基准」和「你手上能跑的对比」对齐。"
    "1. 先用近 2 年的气象与功率数据跑通一条基线，按天切分，训练 3 天看误差。"
    f"2. 那篇比了 3 个 {PDF_SENTENCE.removeprefix('We compare ')} [1]。"
    f"3. 这篇的摘要说它评估了 statistical and machine-learning baselines [1]。"
    "4. 把光伏功率预测的公开基准列成表，标出 2 个数据源的时间跨度。"
    "这样一轮下来你就知道哪一段还没人做。")

from companion.conversation import mentor              # noqa: E402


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
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8169
    print(f"[r185-pdf] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"PDF_DIR={downloader.PDF_DIR} 端口 {port}"
          f"（检索/下载/LLM 都是桩，闸门与状态机全部照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
