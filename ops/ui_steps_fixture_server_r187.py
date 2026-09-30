# -*- coding: utf-8 -*-
"""轮 187 B7 取证夹具服务：只把**检索与 LLM**换成桩，闸门、状态机、SSE 步骤事件全部照原样跑。

为什么这一份不复用 r185/r186 那两份夹具：B7 要判的是"勾掉检索之后到底有没有外呼"，
所以桩必须**自己记账**并把计数从一个只读端点暴露出来（/_probe/calls）——
拿"看起来没结果"当"没调用"是这次验收最怕的自欺。

桩法（都在本进程内，不改产品代码）：
 · engine.search_for_intent → 记一次数 + 回两篇固定论文（真走 save_many 入库，右栏要有东西）。
 · mentor.chat_stream / mentor.chat → 固定回复，但**每片之间睡 220ms**：
   进度条只在 busy 期间渲染，不拖这个窗口就抓不到"skipped"那一行（仪器问题，不是产品问题）。
 · 闸门一条没关：回复里那句 [1] 的引法照原样过 renumber/strip_unverified——
   勾掉检索那一轮没有论文池，引用必须被闸门摘掉，这正是要在图上亲眼看到的东西。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_steps_fixture_server_r187.py 8171
"""
from __future__ import annotations

import asyncio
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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r187steps-"))

import companion.db as db_module                      # noqa: E402
import companion.knowledge as knowledge               # noqa: E402
from companion.paper import downloader                 # noqa: E402
from companion.literature import engine                # noqa: E402
from companion.conversation import mentor              # noqa: E402

db_module.DB_PATH = TMP / "steps.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

STUB = {"calls": 0, "queries": []}

PAPERS = [
    {"id": "stub-a", "title": "Baseline models for solar output prediction",
     "abstract": "Statistical and machine-learning baselines compared over two years.",
     "year": 2025, "citation_count": 12, "open_access": True},
    {"id": "stub-b", "title": "Site-level photovoltaic forecasting with limited data",
     "abstract": "A small-data protocol for 96 monitored sites.",
     "year": 2024, "citation_count": 7, "open_access": False},
]


def stub_search(intent, limit=8):
    STUB["calls"] += 1
    STUB["queries"].append(engine._query_from_intent(intent))
    return [dict(p) for p in PAPERS]


engine.search_for_intent = stub_search

REPLY = (
    "你要找光伏功率预测里还没人做的点，先把「别人报过的基准」和「你手上能跑的对比」对齐。"
    "1. 先用近 2 年的气象与功率数据跑通一条持续学习基线 [1]。"
    "2. 小数据场景下的站点级做法可以借过来 [2]。"
    "3. 把这两条的误差口径写成一页对照表，缺哪一格就是下一步。"
    "这样一轮下来你就知道哪一段还没人做。")


async def fake_stream(*args, **kwargs):
    for i in range(0, len(REPLY), 30):
        await asyncio.sleep(0.22)
        yield REPLY[i:i + 30]


async def fake_chat(*args, **kwargs):
    await asyncio.sleep(0.2)
    return REPLY


mentor.chat_stream = fake_stream
mentor.chat = fake_chat

import fastapi                                          # noqa: E402
import uvicorn                                          # noqa: E402
import leader                                           # noqa: E402

probe = fastapi.APIRouter()


@probe.get("/_probe/calls")
def _calls() -> dict:
    return {"calls": STUB["calls"], "queries": STUB["queries"][-3:]}


# 🔴 必须插到路由表最前面：leader.py 在末尾把 webui/dist 挂成了 StaticFiles("/")，
# 后注册的普通路由会被那个 mount 吃掉，实测首跑 `/_probe/calls` 返回 {"detail":"Not Found"}。
n0 = len(leader.app.router.routes)
leader.app.include_router(probe)
for route in list(leader.app.router.routes[n0:]):
    leader.app.router.routes.remove(route)
    leader.app.router.routes.insert(0, route)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8171
    print(f"[r187-steps] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} 端口 {port}"
          f"（检索/LLM 是桩并记账，闸门、状态机、SSE 步骤全部照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
