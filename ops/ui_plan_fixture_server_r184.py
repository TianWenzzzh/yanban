# -*- coding: utf-8 -*-
"""轮 184 B3 取证夹具服务：本地起一个**只把检索与 LLM 换成桩**的 leader，用来目视验收「检索意图卡」。

为什么不能只靠源码断言：这一条要判的是"卡上那串检索式读起来像不像后端给的、改完之后看得出没改"，
以及 390 窄屏下这张卡会不会把输入框挤没——都是眼睛的活（本项目红线：渲染产物必须亲眼看图）。

桩法（都在本进程内，不改产品代码）：
 · engine.search_for_intent → 两篇固定论文 + **睡 0.42s**：让产品自己记下的 `search_ms` 是个非零数，
   前台那格才不会是"看着像常量的 0"。🔴 这个 ms 只证明"显示的是后端读数"，**不是**真检索时延；
   真时延读数在 输出/scripts/probe_search_ms_r184.py（走真供给）。
 · mentor.chat / mentor.chat_stream → 固定回复，闸门照原样跑（同轮 183 的教训：换 ask_stream 会被
   repair() 绕过桩，前台拿到 [MOCK-LLM] 原文）。
 · 论文 id 跟着 project_id 走：papers.id 是主键，跨项目复用会撞 PK（轮 183 真踩过）。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_plan_fixture_server_r184.py 8167
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile
import time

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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r184plan-"))

import companion.db as db_module                       # noqa: E402
import companion.knowledge as knowledge                 # noqa: E402
from companion.paper import downloader                  # noqa: E402
from companion.literature import engine                 # noqa: E402

db_module.DB_PATH = TMP / "plan.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

# 三篇的 year / 被引 / OA 是**故意错开**的：轮 185 的 CDP 判据要靠它们验"筛选真的在筛"
# （年份 ≥2025 剩 2 篇、再叠加"只要 OA"剩 1 篇）。少了这一层，行数的期望值只能从 DOM 自己数，那是循环论证。
A = {"id": "plan-a", "title": "Photovoltaic power forecasting: a review",
     "abstract": "This review summarizes 96 papers on day-ahead photovoltaic power forecasting "
                 "and the meteorological inputs they use.",
     "year": 2026, "citation_count": 40, "open_access": False}
B = {"id": "plan-b", "title": "Baseline models for solar output prediction",
     "abstract": "We compare 3 statistical baselines for solar output prediction over 2 years "
                 "of measured data.",
     "year": 2025, "citation_count": 12, "open_access": True}
C = {"id": "plan-c", "title": "Old grid studies for solar farms",
     "abstract": "An early survey of grid-connected PV plants with limited meteorological coverage.",
     "year": 2019, "citation_count": 7, "open_access": False}


def stub_search(intent, limit=8):
    """三篇固定论文 + 0.42s 的假延迟；id 跟着项目走，避免跨项目撞主键。"""
    time.sleep(0.42)
    suffix = (getattr(intent, "project_id", "") or "x")[-8:]
    return [{**A, "id": f"plan-a-{suffix}"}, {**B, "id": f"plan-b-{suffix}"},
            {**C, "id": f"plan-c-{suffix}"}]


engine.search_for_intent = stub_search

REPLY = (
    "你要找光伏功率预测里还没人做的点，那就先把「别人报过的基准」和「你手上能跑的对比」对齐。"
    "1. 先用近 2 年的气象与功率数据跑通一条基线，按天切分，训练 3 天看误差。"
    "2. 这篇 review 汇总了 96 篇 day-ahead photovoltaic power forecasting 的工作 [1]。"
    "3. 那篇比了 3 个 statistical baselines over 2 years 的测量数据 [2]。"
    "4. 把光伏功率预测的公开基准列成表，标出 2 个数据源的时间跨度。"
    "这样一轮下来你就知道哪一段还没人做。")

from companion.conversation import mentor               # noqa: E402


async def fake_stream(*args, **kwargs):
    for i in range(0, len(REPLY), 40):
        yield REPLY[i:i + 40]


async def fake_chat(*args, **kwargs):
    """🔴 必须是 async：mentor.ask 走 run_async(chat(...))，同步 lambda 会让 asyncio.run 拿到字符串，
    抛 TypeError 后前端流式失败 → 退回非流式 → 两处一起 500，前台只剩一句"网络异常"（本轮 CDP 首跑就撞上了）。"""
    return REPLY


mentor.chat_stream = fake_stream
mentor.chat = fake_chat

import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8167
    print(f"[r184-plan] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} "
          f"端口 {port}（检索与 LLM 都是桩，闸门与状态机全部照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
