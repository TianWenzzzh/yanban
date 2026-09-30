# -*- coding: utf-8 -*-
"""轮 190 U14 回收站视图的取证夹具服务：只把**检索与 LLM**换成桩，闸门、状态机、paper_memory 状态机照原样跑。

为什么这一份要独立存在（不复用 r187 那份）：B7 关心"有没有外呼"，这里关心**写进去的状态能不能被读回来**。
所以检索桩一次给三篇（年份/被引/OA 错开），并且库是真的：`save_many` 落 DB，
`feedback` 走 `paper_memory.set_status`，`GET /companion/paper/{pid}?status=rejected` 走产品自己的路由。
桩只负责"喂料"，回收站的读数全部来自产品代码——否则这张图只是在给我自己的桩拍照。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_trash_fixture_server_r190.py 8173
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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r190trash-"))

import companion.db as db_module                      # noqa: E402
import companion.knowledge as knowledge               # noqa: E402
from companion.paper import downloader                # noqa: E402
from companion.literature import engine               # noqa: E402
from companion.conversation import mentor             # noqa: E402

db_module.DB_PATH = TMP / "trash.db"
db_module._CONN = None
knowledge.KB_ROOT = TMP / "kb"
downloader.PDF_DIR = TMP / "pdf"

PAPERS = [
    {"id": "stub-1", "title": "Baseline models for solar output prediction",
     "abstract": "Statistical and machine-learning baselines compared over two years.",
     "year": 2025, "citation_count": 12, "open_access": True},
    {"id": "stub-2", "title": "Site-level photovoltaic forecasting with limited data",
     "abstract": "A small-data protocol for 96 monitored sites.",
     "year": 2024, "citation_count": 7, "open_access": False},
    {"id": "stub-3", "title": "Uncertainty quantification for day-ahead PV forecasts",
     "abstract": "Conformal intervals on day-ahead photovoltaic predictions.",
     "year": 2023, "citation_count": 3, "open_access": False},
]

STUB = {"calls": 0}


def stub_search(intent, limit=8):
    STUB["calls"] += 1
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
        await asyncio.sleep(0.05)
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


@probe.get("/_probe/state")
def _state() -> dict:
    return {"search_calls": STUB["calls"], "db": str(db_module.DB_PATH)}


# 🔴 插到路由表最前面：leader.py 在末尾把 webui/dist 挂成 StaticFiles("/")，
# 后注册的普通路由会被那个 mount 吃掉（r187 实测首跑返回 {"detail":"Not Found"}）。
n0 = len(leader.app.router.routes)
leader.app.include_router(probe)
for route in list(leader.app.router.routes[n0:]):
    leader.app.router.routes.remove(route)
    leader.app.router.routes.insert(0, route)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8173
    print(f"[r190-trash] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} 端口 {port}"
          f"（检索/LLM 是桩，闸门与 paper_memory 状态机照跑）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
