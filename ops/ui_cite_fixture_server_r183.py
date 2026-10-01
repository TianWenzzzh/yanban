# -*- coding: utf-8 -*-
"""轮 183 B2 取证夹具服务：本地起一个**只把 LLM 通道换成桩**的 leader，用来目视验收"点角标→看到支撑句"。

为什么不能只靠源码断言：三态文案里最要紧的一条是"true_gap 那一格不许看起来像有依据"，
这是排版与措辞会不会骗人的问题，只有眼睛能判（本项目红线：渲染产物必须亲眼看图）。

桩法（都在本进程内，不改产品代码）：
 · 检索：engine.search_for_intent 返回两篇固定论文（A 有那段原文、B 没有）；
 · LLM 通道：mentor.chat / mentor.chat_stream 换成一段固定回复——**闸门照原样跑**。
   第一版这里换的是 mentor.ask_stream，结果 repair() 绕过桩重采样，
   前台拿到的是 [MOCK-LLM] 原文、正文里一个角标都没有（CDP 亲眼看出来的一件事）。
   换到最里层的通道，正文就经过真实管线：clean → violations → repair → renumber → strip_*。
 · 回复文本是量出来的（输出/_scratch/probe_fixture_reply_r183.py）：
   violations 全 False，且尾部确定性清洗后角标都还在；轮 202 换了第 3 句的形状，让交付里
   **留下一颗挂错编号的角标**（三态各有一张 live 截图，判据 C10）。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_cite_fixture_server_r183.py [端口]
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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r183cite-"))

import companion.db as db_module                       # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

db_module.DB_PATH = TMP / "cite.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

A = {"id": "cite-a", "title": "Contrastive URL classification",
     "abstract": "We contrast normal and abnormal subgraphs and report state-of-the-art "
                 "recall on four public graph anomaly benchmarks with unified protocols."}
B = {"id": "cite-b", "title": "A survey of agent evaluation",
     "abstract": "This survey reviews 120 papers on multi-agent LLM systems and the "
                 "evaluation protocols they use to compare baselines."}

def stub_search(intent, limit=8):
    """两篇固定论文，但 id 必须跟着项目走：papers.id 是主键，跨项目复用同一 id 会撞 PK，
    第二个项目就一篇都存不进去（轮 183 B1 已经踩过一次，这次第二次跑 CDP 时 /cite/context 报 404 才暴露）。"""
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"cite-a-{suffix}"}, {**B, "id": f"cite-b-{suffix}"}]


engine.search_for_intent = stub_search

# 三句各带一个角标（分句按 。！？ 切，所以每句都得自带句号）：
#  第 2 句引对了（grounded）。
#  第 3 句**同时**挂 [1][2]，而那句话只有 A 说过：`renumber_citations` 的改指目标不许是本句
#  已经引过的那篇（evidence.py:474（used 集合）与 :481（alt 不许指回 used） 的 `used` 挡），于是 [2] 无处可去、原样交付 ⇒
#  点它就是后端意义上的 misnumbered。轮 183 那句注释（"三颗角标全是 [1]，misnumbered 拿不到
#  live 截图"）把"单颗错角标会被改指"错写成了"这一态不可达"，轮 202 用纯函数探针推翻了它
#  （读数 输出/_logs/r202_probe_misnumbered.log：changed=0、交付 [1][2]、点 [2] 判 misnumbered）。
#  第 5 句整池都没有（true_gap）。其余句子是给 no_quantity 闸门凑的"三条带数量的建议"。
#  🔴 引用句里必须留英文词面：LLM_MOCK 下 evidence.english_gloss 直接返回 {}，
#     纯中文句子对英文摘要永不接地（轮 154 同一条结论），grounded 那一格就渲不出来。
REPLY = (
    "你说光伏功率预测想找一个还没人做的点，那就先把「别人报过的基准」和「你手上能跑的对比」对齐。"
    "1. 先用近 2 年的气象与功率数据跑通一条基线，按天切分，训练 3 天看误差。"
    "2. 这篇在四个 public graph anomaly benchmarks 上 report 了 SOTA recall [1]。"
    "3. 这两篇都用到 public graph anomaly benchmarks 这组数据 [1][2]。"
    "4. 把光伏功率预测的公开基准列成表，标出 2 个数据源的时间跨度。"
    "5. 厨房配方要 xylophone quokka marmalade trombone [1]。"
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
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8164
    print(f"[r183-cite] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"端口 {port}（只换 LLM 通道，闸门与清洗全部照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
