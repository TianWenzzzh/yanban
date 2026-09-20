"""PaperProvider 抽象基类（2.0 任务书 §9）：缺 Key/失败自动降级。"""
from __future__ import annotations

import abc
import asyncio
import logging

import httpx

log = logging.getLogger("yanban.companion.providers")

UA = {"User-Agent": "yanban-companion/2.0 (research assistant; contact: team@yanban.local)"}

RETRY_STATUS = (429, 500, 502, 503, 504)


class PaperProvider(abc.ABC):
    name: str = "base"

    @abc.abstractmethod
    async def search(self, query: str, limit: int = 10) -> list[dict]:
        """返回原始条目列表：title/authors/year/venue/doi/citations/abstract/url/open_access。"""

    async def safe_search(self, query: str, limit: int = 10) -> list[dict]:
        """降级封装：任何异常只记日志并返回空列表（用户无感知）。"""
        try:
            return await self.search(query, limit)
        except Exception as exc:  # noqa: BLE001
            log.warning("provider %s failed: %s", self.name, exc)
            return []


def _client(timeout: float = 30.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=timeout, headers=UA)


async def get_json(url: str, *, params: dict | None = None, timeout: float = 30.0,
                   retries: int = 2) -> dict:
    """带 UA 的 GET + JSON 解析；429/5xx 与网络抖动指数退避重试。

    OpenAlex / Semantic Scholar 对无 Key 的共享出口 IP 限流很凶，一次 429 就放弃等于白丢两个源。
    最终仍失败则抛异常，交 safe_search 降级。
    """
    last = ""
    r = None
    for attempt in range(retries + 1):
        try:
            async with _client(timeout) as client:
                r = await client.get(url, params=params)
            if r.status_code == 200:
                return r.json()
            last = f"HTTP {r.status_code}"
            if r.status_code not in RETRY_STATUS or attempt == retries:
                break
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last = str(exc)
            if attempt == retries:
                raise
        await asyncio.sleep(1.5 * (2 ** attempt))
    raise RuntimeError(f"{url} 不可用：{last}")
