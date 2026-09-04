"""研伴 Leader API + CLI 入口（端口 8041）。

POST /task        {"query": "..."} → {"task_id": "..."}
GET  /task/{id}   → 编排状态/计划/子任务/最终报告
GET  /health      → Leader 健康
CLI：uv run python leader.py "研究问题"（同步跑完打印报告）
"""

from __future__ import annotations

import asyncio
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from orchestrator import Orchestrator

CONFIG = Path(__file__).parent / "partners.toml"
LEADER_PORT = 8041

orch: Orchestrator | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global orch
    orch = Orchestrator(CONFIG)
    yield


app = FastAPI(title="研伴 Leader", lifespan=lifespan)


class SubmitBody(BaseModel):
    query: str


@app.post("/task")
async def submit_task(body: SubmitBody) -> dict:
    if not body.query.strip():
        raise HTTPException(400, "query 不能为空")
    task_id = await orch.submit(body.query.strip())
    return {"task_id": task_id}


@app.get("/task/{task_id}")
async def get_task(task_id: str) -> dict:
    r = await orch.get(task_id)
    if r is None:
        raise HTTPException(404, "task 不存在")
    return {
        "task_id": r.task_id,
        "status": r.status,
        "query": r.query,
        "plan": r.plan,
        "subresults": [
            {"partner": s.partner, "state": s.state, "duration_ms": s.duration_ms, "rpc_calls": s.rpc_calls, "error": s.error}
            for s in r.subresults
        ],
        "final_report": r.final_report,
        "error": r.error,
        "elapsed_ms": int((r.finished_at or 0) and (r.finished_at - r.started_at) * 1000),
    }


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "leader_aic": orch.leader_aic if orch else None,
        "partners": list(orch._endpoints) if orch else [],
    }


def _cli() -> None:
    if len(sys.argv) < 2:
        print('用法：uv run python leader.py "研究问题"')
        sys.exit(1)

    async def main() -> None:
        o = Orchestrator(CONFIG)
        task_id = await o.submit(sys.argv[1])
        r = await o.get(task_id)
        assert r is not None
        while r.status == "running":
            await asyncio.sleep(2)
        if r.status == "completed":
            print(r.final_report)
            print(f"\n--- 子任务：{[(s.partner, s.state, f'{s.duration_ms}ms') for s in r.subresults]}")
        else:
            print(f"FAILED: {r.error}")
            sys.exit(2)

    asyncio.run(main())


if __name__ == "__main__":
    _cli()
