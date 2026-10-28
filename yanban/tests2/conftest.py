"""tests2 的离线口径：任何想真连外网的检索都在 httpx 层被掐掉，并由 Provider 降级成空。

轮 40 起澄清轮也会检索，于是好几个原本不碰网络的用例（比如只测综述缓存的那条）
开始真连 Crossref——整套件从 45s 涨到 68s，而且结果依赖外网。
所以把"不许出门"变成结构性保证，而不是靠每个用例自觉打桩。
需要检索结果的用例自己 patch：`safe_search`（见 test_phase_ef_flow.py）
或 `engine.search_for_intent`（见 test_phase_a_cognition.py）。
"""
import httpx
import pytest


class OfflineRequest(RuntimeError):
    """测试里出现了真连外网的请求。"""


@pytest.fixture(autouse=True)
def _forbid_real_network(monkeypatch):
    async def _send(self, request, *args, **kwargs):
        raise OfflineRequest(f"tests2 禁止真连外网：{request.method} {request.url}；"
                             "需要检索结果请 patch safe_search / search_for_intent")

    monkeypatch.setattr(httpx.AsyncClient, "send", _send)


@pytest.fixture(autouse=True)
def _reset_sources_state():
    """检索缓存与 arXiv 熔断都是**进程级**状态：B1 与 B2 用同一个主题/篇数，
    上一轮写进去的缓存会让下一轮不再抛异常。每个用例前后都清干净——
    用例顺序不该成为测试正确性的一部分。"""
    import sources

    sources._search_cache.clear()
    sources._arxiv_down_until = 0.0
    yield
    sources._search_cache.clear()
    sources._arxiv_down_until = 0.0
