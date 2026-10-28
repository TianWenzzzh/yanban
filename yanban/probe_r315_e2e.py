"""端到端验收：leader → partner 一次真实调用到底多久（轮 315）。

**这是验收，不是刷量**：3 次单发（冷启动 / 同主题命中缓存 / 换主题），
量墙钟并对照 `acps_sdk` 那颗**写死的 30 秒**——超过 30 秒，对方视角就是失败。

用法：
  1) 起服务：`uvicorn literature_partner:app --port 8031`
  2) 跑探针：`python probe_r315_e2e.py [endpoint] [查询]`
     默认 endpoint = http://localhost:8031/rpc

退出码 0 = 三次都在 30 秒内且拿到产物。
"""

from __future__ import annotations

import asyncio
import sys
import time
import uuid

from acps_sdk.aip import AipRpcClient, TaskState, TextDataItem

LEADER_AIC = "1.2.156.3088.1.1.LDR001.LDR001.1.0002"      # SDK 示例身份，本地验收用
ENDPOINT = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8031/rpc"
BASE_QUERY = sys.argv[2] if len(sys.argv) > 2 else "检索多智能体协作的文献 3 篇"
CALLER_TIMEOUT = 30.0                                       # aip_rpc_client.py 写死的那颗
N = 3


def _text_of(task) -> str:
    parts = []
    for product in task.products or []:
        for item in product.dataItems or []:
            if isinstance(item, TextDataItem):
                parts.append(item.text)
    return "\n".join(parts)


async def one_round(query: str) -> tuple[float, str, int]:
    """一发 start → 轮询到 AwaitingCompletion，量墙钟。"""
    session_id, task_id = f"verify-{uuid.uuid4()}", f"verify-{uuid.uuid4()}"
    client = AipRpcClient(partner_url=ENDPOINT, leader_id=LEADER_AIC,
                          identity_binding_enabled=False)
    t0 = time.monotonic()
    try:
        task = await client.start_task(session_id=session_id, task_id=task_id, user_input=query)
        while task.status.state in (TaskState.Accepted, TaskState.Working):
            if time.monotonic() - t0 > CALLER_TIMEOUT:
                raise TimeoutError("超过调用方那颗 30 秒")
            await asyncio.sleep(0.2)
            task = await client.get_task(task_id=task_id, session_id=session_id)
        return time.monotonic() - t0, str(task.status.state), len(_text_of(task))
    finally:
        await client.close()


async def main() -> int:
    queries = [(BASE_QUERY, "冷启动"), (BASE_QUERY, "同主题（应命中缓存）"),
               ("检索 federated learning 的文献 2 篇", "换主题")]
    rows = []
    for i, (q, tag) in enumerate(queries[:N], 1):
        try:
            dt, state, n_chars = await one_round(q)
        except Exception as exc:  # noqa: BLE001
            rows.append((i, tag, None, f"{type(exc).__name__}: {str(exc)[:40]}", 0))
            print(f"[{i}] {tag}: 失败 {type(exc).__name__}: {str(exc)[:60]}")
            continue
        rows.append((i, tag, dt, state, n_chars))
        print(f"[{i}] {tag}: {dt * 1000:7.0f}ms  状态={state}  产物={n_chars}字")

    print("\n" + "=" * 62)
    ok = True
    for i, tag, dt, state, n_chars in rows:
        if dt is None:
            ok = False
            continue
        within = dt < CALLER_TIMEOUT
        ok = ok and within and n_chars > 0
        print(f"{i}. {tag:<16} {dt * 1000:7.0f}ms   {'<30s ✓' if within else '≥30s ✗'}   产物 {n_chars} 字")
    print("=" * 62)
    print("判定：" + ("全链路在调用方 30 秒之内，且有产物。" if ok else "仍有调用超过 30 秒或没有产物。"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
