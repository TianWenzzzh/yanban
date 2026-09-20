"""PaperProvider 抽象基类（2.0 任务书 §9）：缺 Key/失败自动降级。"""
from __future__ import annotations

import abc
import asyncio
import logging
import time

import httpx

log = logging.getLogger("yanban.companion.providers")

UA = {"User-Agent": "yanban-companion/2.0 (research assistant; contact: team@yanban.local)"}

RETRY_STATUS = (429, 500, 502, 503, 504)
BREAKER_STATUS = RETRY_STATUS + (406, 403)
COOLDOWN = 120.0
_DOWN_UNTIL: dict[str, float] = {}


class ProviderUnavailable(RuntimeError):
    """源明确不可用（限流/拒绝），值得熔断一段时间，别每次检索都白等它。"""

    def __init__(self, name: str, detail: str):
        super().__init__(detail)
        self.name = name


def breaker_open(name: str) -> bool:
    return time.monotonic() < _DOWN_UNTIL.get(name, 0.0)


def trip(name: str, seconds: float = COOLDOWN) -> None:
    _DOWN_UNTIL[name] = time.monotonic() + seconds


def reset_breakers() -> None:
    _DOWN_UNTIL.clear()


class PaperProvider(abc.ABC):
    name: str = "base"

    @abc.abstractmethod
    async def search(self, query: str, limit: int = 10) -> list[dict]:
        """返回原始条目列表：title/authors/year/venue/doi/citations/abstract/url/open_access。"""

    async def safe_search(self, query: str, limit: int = 10) -> list[dict]:
        """降级封装：任何异常只记日志并返回空列表（用户无感知）。

        实测背景：arXiv 对本项目出口 IP 恒 406、Semantic Scholar 恒 429，
        不熔断的话每次检索都要为这两个必然失败的源等完超时与退避（含检索轮首字 10.2s）。
        """
        if breaker_open(self.name):
            log.info("provider %s 熔断中，本轮跳过", self.name)
            return []
        try:
            return await self.search(query, limit)
        except ProviderUnavailable as exc:
            trip(self.name)
            log.warning("provider %s 不可用，熔断 %.0fs：%s", self.name, COOLDOWN, exc)
            return []
        except Exception as exc:  # noqa: BLE001
            log.warning("provider %s failed: %s", self.name, exc)
            return []


def _client(timeout: float = 30.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=timeout, headers=UA)


async def get_json(url: str, *, params: dict | None = None, timeout: float = 30.0,
                   retries: int = 2, name: str = "") -> dict:
    """带 UA 的 GET + JSON 解析；429/5xx 与网络抖动指数退避重试。

    OpenAlex / Semantic Scholar 对无 Key 的共享出口 IP 限流很凶，一次 429 就放弃等于白丢两个源。
    明确的状态码失败抛 ProviderUnavailable 触发熔断；其余异常交 safe_search 降级。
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
            if r.status_code not in RETRY_STATUS:
                break
            if r.status_code in BREAKER_STATUS and attempt == retries:
                break
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last = str(exc)
            if attempt == retries:
                raise
        await asyncio.sleep(1.5 * (2 ** attempt))
    if r is not None and r.status_code in BREAKER_STATUS:
        raise ProviderUnavailable(name or url, f"{url} 不可用：HTTP {r.status_code}")
    raise RuntimeError(f"{url} 不可用：{last}")
