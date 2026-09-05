"""研伴量化基准（bench）：跑 N 条预设科研任务，输出量化指标表。

指标：任务成功率（编排 completed 且 ≥1 子任务 Completed）、分解子任务数、
各 Partner 调用次数与平均时延、端到端时延、报告长度、跨智能体 RPC 总次数。
结果写入 bench-results-20260905.md（比赛"应用成效"素材）。
"""

import asyncio
import statistics
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent))

LEADER = "http://localhost:8041"

TASKS = [
    "调研大模型多智能体协作的研究现状，给我摘要与方向建议",
    "检索 knowledge graph embedding 文献 3篇，并整理综述框架",
    "对比 RAG 与微调在医疗问答的准确率，有 1000 条标注数据，请设计实验方案",
    "分析这批实验结果的相关性：```csv\naccuracy,latency\n0.81,320\n0.85,410\n0.79,300\n0.88,450\n0.83,380\n```",
    "写一段相关工作：要点1 MCP统一工具接入；要点2 A2A智能体任务委派；要点3 二者互补需桥接",
    "评审这段结论：多智能体系统通过标准化协议实现协作，在两个数据集上实验显示准确率提升5%",
    "调研 MCP 与 A2A 协议互操作的研究现状，给我摘要和方向建议",
    "检索 federated learning 医疗影像 文献 2篇",
    "设计一个验证多智能体协作提升科研效率的实验，并评审这段写作：协作系统让效率提升30%",
    "分析 ```csv\nloss,epoch\n2.1,1\n1.6,2\n1.2,3\n0.9,4\n0.7,5\n``` 的收敛趋势",
]


async def run_one(client: httpx.AsyncClient, query: str) -> dict:
    t0 = time.monotonic()
    r = (await client.post(f"{LEADER}/task", json={"query": query}, timeout=20)).json()
    task_id = r["task_id"]
    for _ in range(120):
        await asyncio.sleep(3)
        d = (await client.get(f"{LEADER}/task/{task_id}", timeout=20)).json()
        if d["status"] != "running":
            break
    elapsed = time.monotonic() - t0
    subs = d.get("subresults", [])
    ok_subs = [s for s in subs if "Completed" in s["state"]]
    return {
        "query": query[:38],
        "status": d["status"],
        "success": d["status"] == "completed" and len(ok_subs) >= 1,
        "plan_count": len(d.get("plan", [])),
        "subs": [(s["partner"], s["state"].replace("TaskState.", ""), s["duration_ms"]) for s in subs],
        "rpc_total": sum(s["rpc_calls"] for s in subs),
        "report_len": len(d.get("final_report", "")),
        "elapsed_s": round(elapsed, 1),
    }


async def main() -> None:
    lines = ["# 研伴系统 量化基准结果（2026-09-05 夜间实测）\n"]
    all_subs: dict[str, list[float]] = {}
    rpc_total = 0
    ok = 0
    for i, q in enumerate(TASKS, 1):
        async with httpx.AsyncClient() as client:
            try:
                r = await run_one(client, q)
            except Exception as exc:  # noqa: BLE001
                r = {"query": q[:38], "status": "exception", "success": False, "plan_count": 0,
                     "subs": [], "rpc_total": 0, "report_len": 0, "elapsed_s": 0.0, "error": str(exc)[:80]}
        ok += r["success"]
        rpc_total += r["rpc_total"]
        for p, st, ms in r["subs"]:
            all_subs.setdefault(p, []).append(ms)
        print(f"[{i}/{len(TASKS)}] success={r['success']} plan={r['plan_count']} subs={r['subs']} {r['elapsed_s']}s")
        lines.append(
            f"{i}. {r['query']}… → **{'✅' if r['success'] else '❌'}** 状态={r['status']} "
            f"分解={r['plan_count']} 子任务={r['subs']} 端到端={r['elapsed_s']}s 报告={r['report_len']}字"
        )

    n = len(TASKS)
    lines.append("\n## 汇总指标\n")
    lines.append(f"| 指标 | 数值 |")
    lines.append(f"|---|---|")
    lines.append(f"| 任务总数 | {n} |")
    lines.append(f"| 任务成功率 | {ok}/{n} = {ok/n:.0%} |")
    lines.append(f"| 跨智能体 RPC 总次数 | {rpc_total} |")
    for p, ms in sorted(all_subs.items()):
        lines.append(f"| {p} 调用 {len(ms)} 次 | 平均 {statistics.mean(ms):.0f}ms / 中位 {statistics.median(ms):.0f}ms |")
    Path("bench-results-20260905.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[-8:]))
    print("\nsaved -> bench-results-20260905.md")


if __name__ == "__main__":
    asyncio.run(main())
