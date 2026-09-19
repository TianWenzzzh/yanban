"""PaperProvider 抽象基类（2.0 任务书 §9）：缺 Key/失败自动降级。"""
from __future__ import annotations

import abc
import logging

import httpx

log = logging.getLogger("yanban.companion.providers")

UA = {"User-Agent": "yanban-companion/2.0 (research assistant; contact: team@yanban.local)"}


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
