# -*- coding: utf-8 -*-
"""轮 191 记忆面板逐条出图的取证夹具服务：检索/LLM 是桩，写入与读回全走产品代码。

这一轮要判的东西和 r190 不同：r190 判"状态写得回、读得到"，这里判**界面上那行"出处："是库里来的**。
所以夹具必须提供三件仪器才有的东西：
 · /_probe/events  → 原始行（含 detail_json 原文），node 侧据此独立核对，不看 DOM；
 · /_probe/tamper  → 只改这份**临时库**里某一行的 detail_json，用来证明"改库里那一份，前台跟着变"
                     （不这么测的话，前端把文案写死也能绿——这是本轮最怕的自欺）；
 · /_probe/seed    → 造一条 detail 为空的行（kind=decision），用来亲眼看到"无出处记录"那一态。
                     生产代码目前没有 decision 的写入点（episodic_memory.record 调用点为 0，
                     本地库那 105 条是历史/测试遗留），所以这一行是夹具造的，报告里会照此标注。

用法：PYTHONUTF8=1 code/yanban/.venv/Scripts/python.exe -u 输出/scripts/ui_memory_fixture_server_r191.py 8174
"""
from __future__ import annotations

import asyncio
import json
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

TMP = pathlib.Path(tempfile.mkdtemp(prefix="r191mem-"))

import companion.db as db_module                      # noqa: E402
import companion.knowledge as knowledge               # noqa: E402
from companion.paper import downloader                # noqa: E402
from companion.literature import engine               # noqa: E402
from companion.conversation import mentor             # noqa: E402
from companion.memory import episodic_memory          # noqa: E402

db_module.DB_PATH = TMP / "mem.db"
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


@probe.get("/_probe/events")
def _events(pid: str) -> dict:
    rows = db_module.get_conn().execute(
        "SELECT id, kind, summary, detail_json FROM events WHERE project_id=? ORDER BY id",
        (pid,)).fetchall()
    return {"rows": [{"id": r["id"], "kind": r["kind"], "summary": r["summary"],
                     "detail_json": r["detail_json"]} for r in rows]}


@probe.post("/_probe/tamper")
def _tamper(body: dict) -> dict:
    """只动这份临时库里的 detail_json——改前把原值取回来，测完按字节写回去。"""
    eid = int(body["event_id"])
    field = str(body["field"])
    conn = db_module.get_conn()
    row = conn.execute("SELECT detail_json FROM events WHERE id=?", (eid,)).fetchone()
    if row is None:
        raise fastapi.HTTPException(404, "没有这行")
    before = row["detail_json"]
    d = json.loads(before or "{}")
    old_field = d.get(field)
    d[field] = body["value"]
    after = json.dumps(d, ensure_ascii=False)
    conn.execute("UPDATE events SET detail_json=? WHERE id=?", (after, eid))
    conn.commit()
    return {"before": before, "after": after, "field": field, "old_value": old_field}


@probe.post("/_probe/seed")
def _seed(body: dict) -> dict:
    """造一条 detail 为空的记忆行（生产写入点目前没有这种 kind），只为看到"无出处记录"那一态。"""
    episodic_memory.record(str(body["pid"]), str(body["kind"]), str(body["summary"]))
    return {"ok": True}


# 🔴 必须插到路由表最前面：leader.py 在末尾把 webui/dist 挂成 StaticFiles("/")，
# 后注册的普通路由会被那个 mount 吃掉（r187 实测 `/_probe/calls` 返回 Not Found）。
n0 = len(leader.app.router.routes)
leader.app.include_router(probe)
for route in list(leader.app.router.routes[n0:]):
    leader.app.router.routes.remove(route)
    leader.app.router.routes.insert(0, route)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8174
    print(f"[r191-memory] LLM_MOCK={os.environ['LLM_MOCK']} DB={db_module.DB_PATH} 端口 {port}"
          f"（检索/LLM 是桩；记忆写入与读回、出处派生全部走产品代码）", flush=True)
    uvicorn.run(leader.app, host="127.0.0.1", port=port, log_level="warning")
