# -*- coding: utf-8 -*-
"""轮 245 呈现面夹具服务：本地起一个只把 LLM 通道换成桩的 leader，用来量「四形态引用记号在屏上各自长成什么」。

为什么现在要量它：未决 32 写着合并形态 `[1, 2, 3]`「气泡里点不动」，那句话的证据是**读源码 pattern**
（`Companion.tsx:81` 的 linkifyCitations 只认 `\\[(\\d{1,2})\\]`）——它是〔推断〕不是〔实测〕，而 §0.8 规定
渲染给人看的东西必须亲眼看。§0.10 另一半：可点判据用 DOM 里产品自己渲出的 `<a href="#paper-n">`，
不与闸门那把 `_CITE_TRACE`、也不与我那把括号尺同源。

桩法照 `ui_cite_fixture_server_r183.py`（都在本进程内，不改产品代码、不碰被跟踪的 data/yanban.db）：
 · 检索：engine.search_for_intent 返回**三篇**固定论文（编号全在范围内 ⇒ 本轮唯一的变量是**形态**，不是范围）；
 · LLM：mentor.chat / mentor.chat_stream 换成下面这段固定回复——**闸门与清洗链照原样跑**。
   正文经真实管线：clean → violations → repair → renumber → strip_* ⇒ 交付版还剩哪几种形态就是量出来的。
 · 每句自带句号（分句按 。！？ 切），引用句留英文词面（LLM_MOCK 下 english_gloss 返回 {}，纯中文永不接地）。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_mark_forms_server_r245.py [端口]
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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r245marks-"))

import companion.db as db_module                        # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

db_module.DB_PATH = TMP / "marks.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

A = {"id": "mark-a", "title": "Contrastive URL classification",
     "abstract": "We contrast normal and abnormal subgraphs and report state-of-the-art "
                 "recall on four public graph anomaly benchmarks with unified protocols."}
B = {"id": "mark-b", "title": "A survey of agent evaluation",
     "abstract": "This survey reviews 120 papers on multi-agent LLM systems and the "
                 "evaluation protocols they use to compare baselines."}
C = {"id": "mark-c", "title": "Spectral outlier scoring",
     "abstract": "We propose spectral outlier scoring that flags anomalous nodes without "
                 "labels and validate it on three public datasets."}


def stub_search(intent, limit=8):
    """三篇固定论文，id 跟着项目走：papers.id 是主键，跨项目复用同一 id 会撞 PK（轮 183 踩过）。"""
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"mark-a-{suffix}"}, {**B, "id": f"mark-b-{suffix}"},
            {**C, "id": f"mark-c-{suffix}"}]


engine.search_for_intent = stub_search

# 五种形态各占一句，全部指向**范围内**的编号（3 篇论文），所以"没变成链接"只能由形态解释：
#  M1 单号 [1]        —— 正对照：现役 linkify 认它，屏上应是 `<a href="#paper-1">`
#  M2 合并 [1, 2, 3]  —— 未决 32 那一型：程序四处都不认，屏上长成什么样是本轮要看的
#  M3 全角 【2】      —— 闸门痕迹尺认得（_CITE_TRACE 有【…】分支），链接器认不认？
#  M4 《篇名》        —— 轮 244 量到主格里 37/46 行靠它；它在屏上是纯文本还是入口？
#  M5 无标记纯文本    —— 负对照：这一句不许出现任何可点元素（否则"可点"判据恒真）
REPLY = (
    "你说光伏功率预测想找一个还没人做的点，那就先把「别人报过的基准」和「你手上能跑的对比」对齐。"
    "1. 先用近 2 年的气象与功率数据跑通一条基线，按天切分，训练 3 天看误差。"
    "2. 这篇在四个 public graph anomaly benchmarks 上 report 了 SOTA recall [1]。"
    "3. 这三篇都用到 public graph anomaly benchmarks、multi-agent LLM systems 与 "
    "spectral outlier scoring 这组设定 [1, 2, 3]。"
    "4. 这篇综述 reviews 120 papers，并把基准统一到 4 个数据集【2】。"
    "5. 《Contrastive URL classification》给的对比口径可以直接搬到你的日志对比里。"
    "6. 把光伏功率预测的公开基准列成表，标出 2 个数据源的时间跨度，不用等别人先发。"
    "这样一轮下来你就知道哪一段还没人做。")

from companion.conversation import mentor               # noqa: E402


async def fake_stream(*args, **kwargs):
    for i in range(0, len(REPLY), 40):
        yield REPLY[i:i + 40]


mentor.chat_stream = fake_stream
mentor.chat = lambda *args, **kwargs: REPLY

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8197
    print(f"[r245-marks] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"端口 {port}（只换 LLM 通道，闸门与清洗全部照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
