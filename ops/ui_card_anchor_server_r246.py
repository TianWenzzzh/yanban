# -*- coding: utf-8 -*-
"""轮 246 呈现面夹具服务：四篇**被引数刻意反序**的桩论文，用来量「读者能不能把屏上的编号认回某一篇」。

为什么现在要量它（读码得到的形状，本轮要换成实测）：
 · `Companion.tsx:633` 先把 papers 打上**原始下标** `i`，`:634-640` 再按 yearFrom/oaOnly/citMin 过滤并排序，
   `:1303` 出卡时用 `id={paper-${i + 1}}`，`:649` 的 `paperNo` 也用同一个原始 `i`
   ⇒ 编号与"屏幕上的显示顺序"是**解耦**的两件事。
 · 那么两格要分开量：①卡面上有没有一颗**读者看得见**的编号（没有 ⇒ 排序视图里 `[2]` 无法认回是哪张卡）；
   ②把「被引 ≥10/≥50」一提，某篇被筛掉之后，正文里那颗 `#paper-n` 角标会不会指到一个**已经不存在的卡**。
   第②格是闸门完全看不见的（筛选是前端状态），也是 §4 step 2 说的"仪器看得见、闸门看不见"那一型。

桩法沿用轮 245（`ui_mark_forms_server_r245.py`）：只换 `engine.search_for_intent` 与 `mentor.chat`/`chat_stream`，
**闸门链、清洗、Markdown 渲染全部照跑**；`db_module.DB_PATH` 指到临时目录 ⇒ 不碰被跟踪的 `data/yanban.db`，
零真检索、零模型调用（LLM_MOCK=1）。

四篇的被引数（`citation_count`）故意与相关度顺序相反，好让"按被引排序"真的会重排：
  [1] Contrastive URL classification      120 次被引
  [2] A survey of agent evaluation          8
  [3] Spectral outlier scoring             45
  [4] Frozen lake power forecasting baselines 3   ← 本轮的"会被筛掉那一篇"（标题含 sentinel "Frozen"）

回复里 [4] 单独成一句且带英文词面（LLM_MOCK 下纯中文永不接地，英文词面才可能出 grounded 面板），
另留一句无任何标记的负对照。🔴 交付版最后还剩哪几颗角标是**量**出来的，不由本文件假定。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_card_anchor_server_r246.py [端口]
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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r246card-"))

import companion.db as db_module                        # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

db_module.DB_PATH = TMP / "card.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

A = {"id": "card-a", "title": "Contrastive URL classification",
     "abstract": "We contrast normal and abnormal subgraphs and report state-of-the-art "
                 "recall on four public graph anomaly benchmarks with unified protocols.",
     "citation_count": 120, "year": 2023, "open_access": True}
B = {"id": "card-b", "title": "A survey of agent evaluation",
     "abstract": "This survey reviews 120 papers on multi-agent LLM systems and the "
                 "evaluation protocols they use to compare baselines.",
     "citation_count": 8, "year": 2021, "open_access": True}
C = {"id": "card-c", "title": "Spectral outlier scoring",
     "abstract": "We propose spectral outlier scoring that flags anomalous nodes without "
                 "labels and validate it on three public datasets.",
     "citation_count": 45, "year": 2024, "open_access": False}
# sentinel 词 "Frozen" 只出现在这一篇的标题里，仪器靠它认出"会被筛掉的那张卡"当前排到第几号。
D = {"id": "card-d", "title": "Frozen lake power forecasting baselines",
     "abstract": "We list frozen lake and power forecasting baselines and give three "
                 "reproducible protocols with the raw splits used in each table.",
     "citation_count": 3, "year": 2020, "open_access": False}


def stub_search(intent, limit=8):
    """四篇固定论文，id 跟项目走：papers.id 是主键，跨项目复用同一 id 会撞 PK（轮 183 踩过）。"""
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"card-a-{suffix}"}, {**B, "id": f"card-b-{suffix}"},
            {**C, "id": f"card-c-{suffix}"}, {**D, "id": f"card-d-{suffix}"}]


engine.search_for_intent = stub_search

# 每篇都至少有一颗**单号**形态的角标（这样"筛掉某篇之后还剩几颗锚点指向不存在的卡"才可数），
# 另各留一句合并形态与无标记负对照。编号全在 1..4 范围内 ⇒ "点了没反应"只能由卡不存在解释，不能由越界解释。
REPLY = (
    "你说光伏功率预测想找一个还没人做的点，那就先把「别人报过的基准」和「你手上能跑的对比」对齐。"
    "1. 先用近 2 年的气象与功率数据跑通一条基线，按天切分，训练 3 天看误差。"
    "2. 这篇在四个 public graph anomaly benchmarks 上 report 了 SOTA recall [1]。"
    "3. 这篇综述 reviews 120 papers，并把基准统一到 4 个数据集 [2]。"
    "4. 这篇给 spectral outlier scoring，无标签也能挑出异常节点 [3]。"
    "5. 这篇把 frozen lake 与 power forecasting baselines 并列，给出 3 个可复现协议 [4]。"
    "6. 这三篇都用到 public graph anomaly benchmarks、multi-agent LLM systems 与 "
    "spectral outlier scoring 这组设定 [1, 2, 3]。"
    "7. 把光伏功率预测的公开基准列成表，标出 2 个数据源的时间跨度，不用等别人先发。"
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
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8198
    print(f"[r246-card] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"端口 {port}（只换检索与 LLM 通道，闸门/清洗/渲染全部照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
