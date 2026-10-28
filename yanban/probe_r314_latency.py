"""探针：`multi_source_search` 的真实单次延迟（真打网络，不打桩）。

用途：回答"一次调用到底几秒"。分两段看——
  · `cold`：进程内第一次（DNS + TLS 全付）
  · `warm`：后续（连接池可复用）

判读口径：报 P50 / P95，不报平均——平均会被第一次的冷启动拉偏。

用法：`python probe_r314_latency.py [次数]`
"""

from __future__ import annotations

import asyncio
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import sources  # noqa: E402

TOPIC = "multi agent collaboration survey"     # 英文主题 ⇒ 不触发英译，量到的全是检索
N = int(sys.argv[1]) if len(sys.argv) > 1 else 5


def _pct(xs: list[float], p: float) -> float:
    if not xs:
        return 0.0
    ordered = sorted(xs)
    idx = min(len(ordered) - 1, int(round((p / 100.0) * (len(ordered) - 1))))
    return ordered[idx]


async def main() -> list[float]:
    times: list[float] = []
    for i in range(N):
        t0 = time.monotonic()
        out = await sources.multi_source_search(TOPIC, limit=3, budget_s=sources.__dict__.get("SEARCH_BUDGET_S", 15.0))
        dt = time.monotonic() - t0
        times.append(dt)
        tag = "cold" if i == 0 else "warm"
        print(f"[{i + 1}/{N}] {tag}  {dt * 1000:7.0f}ms   应答 {len(out)} 字")
    print()
    print(f"P50={_pct(times, 50) * 1000:.0f}ms  P95={_pct(times, 95) * 1000:.0f}ms  "
          f"min={min(times) * 1000:.0f}ms  max={max(times) * 1000:.0f}ms")
    warm = times[1:] or times
    print(f"warm 平均={statistics.mean(warm) * 1000:.0f}ms（{len(warm)} 次）")
    return times


if __name__ == "__main__":
    ts = asyncio.run(main())
    sys.exit(0 if _pct(ts, 50) < 1.0 else 1)
