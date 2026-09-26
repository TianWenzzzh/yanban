"""PaperProvider 抽象基类（2.0 任务书 §9）：缺 Key/失败自动降级。"""
from __future__ import annotations

import abc
import asyncio
import logging
import re
import time

import httpx

log = logging.getLogger("yanban.companion.providers")

UA = {"User-Agent": "yanban-companion/2.0 (research assistant; contact: team@yanban.local)"}

RETRY_STATUS = (500, 502, 503, 504)   # HTTP 层只替服务端抖动再敲包
THROTTLE_STATUS = (429,)              # 429 的 Retry-After 是日额度级：连敲只会更早被关在门外
PERMANENT_STATUS = (403, 406)
# 403/406 是「这台出口 IP 被这个源拒了」，不是「现在太挤」：实测 arXiv 五组 headers 全 406、空响应体。
# 和 429 共用 120s 平铺冷却 = 每轮检索都白等一次必然失败的往返，所以分档。
BREAKER_STATUS = RETRY_STATUS + THROTTLE_STATUS + PERMANENT_STATUS
COOLDOWN = 120.0
MAX_COOLDOWN = 900.0        # 限流类连击后的冷却上限
LONG_COOLDOWN = 3600.0      # 永久拒绝类：一小时内别再碰它
RESULT_TTL = 6 * 3600.0     # 同一查询的文献结果一天内基本不变，缓存掉重复外呼
_DOWN_UNTIL: dict[str, float] = {}
_STRIKES: dict[str, int] = {}
_CACHE: dict[tuple[str, str, int], tuple[float, list]] = {}
_STATS = {"calls": 0, "cache_hits": 0}
# 本轮有哪些源是「失败」而不是「查无结果」。不记这个，provider 的 429/406 就被 safe_search
# 咽成空列表，产品与探针都分不清「没有相关论文」和「源全挂了」。
_OUTAGE: list[str] = []


def take_outage() -> list[str]:
    """取走并清空本轮失败源名单（引擎在每次检索前后各调一次）。"""
    out = list(_OUTAGE)
    _OUTAGE.clear()
    return out


class ProviderUnavailable(RuntimeError):
    """源明确不可用（限流/拒绝），值得熔断一段时间，别每次检索都白等它。"""

    def __init__(self, name: str, detail: str, permanent: bool = False):
        super().__init__(detail)
        self.name = name
        self.permanent = permanent


def breaker_open(name: str) -> bool:
    return time.monotonic() < _DOWN_UNTIL.get(name, 0.0)


def trip(name: str, seconds: float = COOLDOWN) -> None:
    _DOWN_UNTIL[name] = time.monotonic() + seconds


def trip_for(name: str, exc: ProviderUnavailable) -> float:
    """按失败性质决定冷却多久：永久拒绝一步到位，限流按连击翻倍（封顶 MAX_COOLDOWN）。"""
    if exc.permanent:
        trip(name, LONG_COOLDOWN)
        return LONG_COOLDOWN
    _STRIKES[name] = _STRIKES.get(name, 0) + 1
    seconds = min(COOLDOWN * (2 ** (_STRIKES[name] - 1)), MAX_COOLDOWN)
    trip(name, seconds)
    return seconds


def reset_breakers() -> None:
    """测试/探针用：把熔断、连击与结果缓存一起清干净，别把上一轮的状态带进下一轮测量。"""
    _DOWN_UNTIL.clear()
    _STRIKES.clear()
    _CACHE.clear()
    _OUTAGE.clear()      # 少了这行，上一条测试留下的失败源会污染下一条（全量跑才暴露）
    _STATS.update(calls=0, cache_hits=0)


def provider_stats() -> dict:
    """外呼次数与缓存命中：轮 93 之后「有没有少撞限流」必须是个可出示的数，不是感觉。"""
    return dict(_STATS)


def _norm_key(name: str, query: str, limit: int) -> tuple[str, str, int]:
    return (name, re.sub(r"\s+", " ", (query or "").strip().lower()), limit)


class PaperProvider(abc.ABC):
    name: str = "base"

    @abc.abstractmethod
    async def search(self, query: str, limit: int = 10) -> list[dict]:
        """返回原始条目列表：title/authors/year/venue/doi/citations/abstract/url/open_access。"""

    async def safe_search(self, query: str, limit: int = 10) -> list[dict]:
        """降级封装：任何异常只记日志并返回空列表（用户无感知）。

        实测背景：arXiv 对本项目出口 IP 恒 406、Semantic Scholar 恒 429，
        不熔断的话每次检索都要为这两个必然失败的源等完超时与退避（含检索轮首字 10.2s）。
        缓存的是**外呼**：一个查询多分支/多轮重复出现时只真打一次，撞限流的次数直接下降。
        """
        if breaker_open(self.name):
            log.info("provider %s 熔断中，本轮跳过", self.name)
            return []
        key = _norm_key(self.name, query, limit)
        hit = _CACHE.get(key)
        if hit and hit[0] > time.monotonic():
            _STATS["cache_hits"] += 1
            return list(hit[1])
        try:
            found = await self.search(query, limit)
        except ProviderUnavailable as exc:
            seconds = trip_for(self.name, exc)
            _OUTAGE.append(self.name)
            log.warning("provider %s 不可用，熔断 %.0fs：%s", self.name, seconds, exc)
            return []
        except Exception as exc:  # noqa: BLE001
            _OUTAGE.append(self.name)
            log.warning("provider %s failed: %s", self.name, exc)
            return []
        _STRIKES[self.name] = 0
        _STATS["calls"] += 1
        if found:          # 空结果不缓存：多半是限流或抖动，不是「真没有」
            _CACHE[key] = (time.monotonic() + RESULT_TTL, list(found))
        return found


def _client(timeout: float = 30.0) -> httpx.AsyncClient:
    return httpx.AsyncClient(timeout=timeout, headers=UA)


async def get_json(url: str, *, params: dict | None = None, timeout: float = 30.0,
                   retries: int = 2, name: str = "") -> dict:
    """带 UA 的 GET + JSON 解析；只有 5xx 与网络抖动做指数退避重试。

    429 不在这里重试：无 Key 的共享出口 IP 拿到的 Retry-After 是日额度级的，退避三次
    并不会放行，只会把当天的额度更早烧完（`g166`/`g168` 实测每撞一次限流实发 3 包）。
    「这个源暂时别碰」交给熔断：明确的状态码失败抛 ProviderUnavailable，由 safe_search
    按档冷却；其余异常交 safe_search 降级。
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
            if r.status_code in PERMANENT_STATUS:
                break               # 拒了就别退避重试，重试只会 more 429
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
        raise ProviderUnavailable(name or url, f"{url} 不可用：HTTP {r.status_code}",
                                  permanent=r.status_code in PERMANENT_STATUS)
    raise RuntimeError(f"{url} 不可用：{last}")
