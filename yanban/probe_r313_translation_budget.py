"""探针：`multi_source_search` 的 `budget_s` 到底管不管英译那一段墙钟。

参数 docstring 写的是"整次检索的**墙钟预算**（默认 15 秒）"，但 `_english_query(topic)`
在 `asyncio.wait(tasks, timeout=budget_s)` **之前** await —— 计时器从英译**之后**才开始走。
而英译自己那颗超时是 `chat(..., retries=1, timeout=25.0)`（`llm.py:120` 是
`range(retries + 1)` ⇒ 两次尝试 + 1 秒退避 ⇒ 最坏 51 秒）。

所以真实墙钟 = 英译 + budget_s。本探针用一个 30 秒的假英译把这件事量出来：
改前应 ≈45s（30 + 15），改后应 ≈4s（英译自己的小预算）+ 检索。

用法：`python probe_r313_translation_budget.py`
退出码 0 = 预算确实是墙钟；1 = 参数名不副实（改前）。
"""

from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import sources  # noqa: E402

FAKE_TRANSLATION_S = 30.0
SEARCH_BUDGET_S = 15.0


async def slow_english_query(topic: str) -> str:
    """替身：模拟一次卡住的英译（真实最坏 51s）。"""
    await asyncio.sleep(FAKE_TRANSLATION_S)
    return "multi agent collaboration survey"


async def fast_hits(topic: str, limit: int, *a, **k) -> list[dict]:
    """替身：检索本身秒回，确保量到的都是英译那段。"""
    return [
        {"title": f"multi agent collaboration {i}", "authors": ["A"], "year": "2024",
         "venue": "stub", "doi": f"10.0/stub{i}", "citations": 1, "abstract": "x" * 60}
        for i in range(3)
    ]


async def main() -> float:
    sources._english_query = slow_english_query
    sources._needs_en_translation = lambda _s: True
    sources.crossref_search = fast_hits
    sources.arxiv_search_raw = fast_hits

    t0 = time.monotonic()
    out = await sources.multi_source_search("多智能体协作综述", limit=3, budget_s=SEARCH_BUDGET_S)
    dt = time.monotonic() - t0

    print(f"墙钟={dt:.2f}s   声明的 budget_s={SEARCH_BUDGET_S:.1f}s   超出 {dt - SEARCH_BUDGET_S:+.2f}s")
    print(f"应答首行：{out.splitlines()[0][:60] if out else '(空)'}")
    return dt


if __name__ == "__main__":
    elapsed = asyncio.run(main())
    ok = elapsed < SEARCH_BUDGET_S + 6.0     # 允许 6s 余量：英译小预算 4s + 收尾
    print("判定：" + ("预算＝墙钟（已修）" if ok else "预算只管检索那一段（未修）"))
    sys.exit(0 if ok else 1)
