"""P1-C：独立于 Leader 的确定性 Watchdog（只观察，不自动重试、不改配置）。

读同一个 `data/yanban.db` 的编排账本，发现：
  - running 任务长时间没有更新；
  - running stage 超过预算；
  - 同一 stage 连续失败达到上限；
  - 调用方传入的 Partner 连续健康失败计数 >= 3。

命中后写 `watchdog_incidents`，默认只报告。真正的自动重试/重启需要人拍板，
本模块刻意不碰 Leader 的写路径、不重启共享容器、不改提示词。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from orchestrator_store import OrchestratorStore


def _dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def scan(store: OrchestratorStore, *, now: datetime | str | None = None,
         task_timeout_s: int = 600, stage_timeout_s: int = 300,
         max_attempts: int = 3,
         partner_health: dict[str, int] | None = None) -> list[dict[str, Any]]:
    """只读扫描，返回 incident 列表；不写库。"""
    if now is None:
        now_dt = datetime.now(timezone.utc)
    elif isinstance(now, str):
        now_dt = _dt(now) or datetime.now(timezone.utc)
    else:
        now_dt = now if now.tzinfo else now.replace(tzinfo=timezone.utc)

    incidents: list[dict[str, Any]] = []
    for task in store.list_tasks(status="running", limit=200):
        updated = _dt(task.get("updated_at"))
        if updated and (now_dt - updated).total_seconds() > task_timeout_s:
            incidents.append({
                "task_id": task["id"], "stage_key": "", "kind": "task_stalled",
                "detail": {"age_s": int((now_dt - updated).total_seconds()),
                           "updated_at": task.get("updated_at")},
            })

    for task in store.list_tasks(limit=200):
        for stage in store.get_stages(task["id"]):
            if stage.get("state") == "running":
                started = _dt(stage.get("started_at"))
                if started and (now_dt - started).total_seconds() > stage_timeout_s:
                    incidents.append({
                        "task_id": task["id"], "stage_key": stage["stage_key"],
                        "kind": "stage_stalled",
                        "detail": {"age_s": int((now_dt - started).total_seconds()),
                                   "started_at": stage.get("started_at")},
                    })
            if stage.get("state") in ("failed", "timeout") and int(stage.get("attempts") or 0) >= max_attempts:
                incidents.append({
                    "task_id": task["id"], "stage_key": stage["stage_key"],
                    "kind": "stage_repeated_failure",
                    "detail": {"attempts": int(stage.get("attempts") or 0),
                               "error": stage.get("error") or ""},
                })

    for name, failures in (partner_health or {}).items():
        if int(failures) >= 3:
            incidents.append({
                "task_id": "", "stage_key": name, "kind": "partner_health",
                "detail": {"failures": int(failures)},
            })
    return incidents


def run_once(store: OrchestratorStore, *, now: datetime | str | None = None,
             task_timeout_s: int = 600, stage_timeout_s: int = 300,
             max_attempts: int = 3,
             partner_health: dict[str, int] | None = None) -> list[dict[str, Any]]:
    """扫描并落 `watchdog_incidents`；返回本轮 incident（重复命中只更新 last_seen）。"""
    incidents = scan(store, now=now, task_timeout_s=task_timeout_s,
                     stage_timeout_s=stage_timeout_s, max_attempts=max_attempts,
                     partner_health=partner_health)
    for item in incidents:
        store.record_incident(item["task_id"], item["stage_key"], item["kind"], item["detail"])
    return incidents


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="研伴确定性 Watchdog（只观察）")
    parser.add_argument("--db", default="", help="账本 SQLite 路径；空 = data/yanban.db")
    parser.add_argument("--task-timeout", type=int, default=600)
    parser.add_argument("--stage-timeout", type=int, default=300)
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--partner-health-json", default="",
                        help='例如 \'{"literature": 3}\'；计数由调用方跨轮维护')
    args = parser.parse_args(argv)

    health = None
    if args.partner_health_json:
        try:
            health = {str(k): int(v) for k, v in json.loads(args.partner_health_json).items()}
        except (ValueError, TypeError, AttributeError) as exc:
            print(f"partner-health-json 解析失败：{exc}", file=sys.stderr)
            return 2

    store = OrchestratorStore(Path(args.db) if args.db else None)
    try:
        incidents = run_once(store, task_timeout_s=args.task_timeout,
                             stage_timeout_s=args.stage_timeout,
                             max_attempts=args.max_attempts, partner_health=health)
        payload = {
            "incidents": incidents,
            "open": store.list_incidents(status="open"),
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 1 if incidents else 0
    finally:
        store.close()


if __name__ == "__main__":
    raise SystemExit(main())
