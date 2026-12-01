from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from agentarts import proxy, tools


SAMPLE_PAPER = {
    "id": "p1",
    "title": "Deep Learning for Image Classification",
    "authors": ["A. Researcher"],
    "year": 2024,
    "venue": "DemoConf",
    "doi": "10.1000/demo",
    "url": "https://example.org/p1",
    "abstract": "Deep learning methods improve image classification accuracy on benchmark datasets.",
    "citation_count": 12,
    "open_access": True,
    "scores": {"final": 0.9},
}


@pytest.mark.asyncio
async def test_search_literature_returns_structured_payload(monkeypatch):
    async def fake_search(query: str, limit: int, year_from: int | None):
        return [SAMPLE_PAPER, {**SAMPLE_PAPER, "id": "p2", "title": "Second Paper"}]

    monkeypatch.setattr(tools, "_search_providers", fake_search)
    result = await tools.search_literature("graph neural networks", limit=1)

    assert result["query"] == "graph neural networks"
    assert result["count"] == 1
    assert result["papers"][0]["title"] == "Deep Learning for Image Classification"
    assert result["papers"][0]["doi"] == "10.1000/demo"


@pytest.mark.asyncio
async def test_search_literature_rejects_empty_query():
    with pytest.raises(ValueError):
        await tools.search_literature("  ")


def test_ground_claims_finds_evidence():
    result = tools.ground_claims(
        "Deep learning improves image classification accuracy [1].",
        [SAMPLE_PAPER],
    )

    assert result["cited_sentences"] == 1
    assert result["grounded"] == 1
    assert result["true_gap"] == 0
    assert result["coverage"] == 1.0
    assert result["rows"][0]["status"] == "grounded"


def test_ground_claims_marks_unrelated_as_gap():
    paper = {
        **SAMPLE_PAPER,
        "title": "Soil Moisture Estimation",
        "abstract": "This study estimates soil moisture from satellite observations.",
    }
    result = tools.ground_claims(
        "Deep learning improves image classification accuracy [1].",
        [paper],
    )

    assert result["cited_sentences"] == 1
    assert result["grounded"] == 0
    assert result["true_gap"] == 1
    assert result["coverage"] == 0.0
    assert result["ungrounded_samples"]


def test_ground_claims_empty_papers_is_honest():
    result = tools.ground_claims("A claim [1].", [])
    assert result["coverage"] is None
    assert result["note"]


def test_proxy_health_unconfigured(monkeypatch):
    monkeypatch.setattr(proxy, "PREFIX", "/agentarts")
    monkeypatch.setenv("AGENTARTS_API_URL", "")
    monkeypatch.setenv("AGENTARTS_API_KEY", "")
    client = TestClient(proxy.app)

    response = client.get("/agentarts/health")
    assert response.status_code == 200
    assert response.json()["configured"] is False


def test_proxy_invoke_unconfigured_returns_503(monkeypatch):
    monkeypatch.setenv("AGENTARTS_API_URL", "")
    monkeypatch.setenv("AGENTARTS_API_KEY", "")
    client = TestClient(proxy.app)

    response = client.post("/agentarts/invoke", json={"message": "hello"})
    assert response.status_code == 503
    assert "未配置" in response.json()["detail"]


def test_proxy_forwards_json_and_injects_key(monkeypatch):
    import httpx

    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers.get("authorization")
        seen["body"] = request.content.decode("utf-8")
        return httpx.Response(200, json={"ok": True})

    class FakeClient:
        def __init__(self, *, timeout):
            self.timeout = timeout

        def build_request(self, method, url, content, headers):
            return httpx.Request(method, url, content=content, headers=headers)

        async def send(self, _request, stream=True):
            return handler(_request)

        async def aclose(self):
            return None

    monkeypatch.setenv("AGENTARTS_API_URL", "https://agentarts.example/v1/run")
    monkeypatch.setenv("AGENTARTS_API_KEY", "test-key")
    monkeypatch.setattr(proxy.httpx, "AsyncClient", FakeClient)
    client = TestClient(proxy.app)

    response = client.post("/agentarts/invoke", json={"message": "hello"})
    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert seen["auth"] == "Bearer test-key"
    assert '"message":"hello"' in seen["body"]


def test_proxy_passes_through_sse(monkeypatch):
    import httpx

    class FakeResponse:
        status_code = 200
        headers = {"content-type": "text/event-stream"}

        async def aiter_raw(self):
            yield b"data: hello\n\n"

        async def aread(self):
            return b"data: hello\n\n"

        async def aclose(self):
            return None

    def handler(_request: httpx.Request) -> FakeResponse:
        return FakeResponse()

    class FakeClient:
        def __init__(self, *, timeout):
            self.timeout = timeout

        def build_request(self, method, url, content, headers):
            return httpx.Request(method, url, content=content, headers=headers)

        async def send(self, _request, stream=True):
            return handler(_request)

        async def aclose(self):
            return None

    monkeypatch.setenv("AGENTARTS_API_URL", "https://agentarts.example/v1/run")
    monkeypatch.setenv("AGENTARTS_API_KEY", "test-key")
    monkeypatch.setattr(proxy.httpx, "AsyncClient", FakeClient)
    client = TestClient(proxy.app)

    response = client.post("/agentarts/invoke", json={"message": "hello"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.text == "data: hello\n\n"


@pytest.mark.asyncio
async def test_mcp_server_exposes_both_tools():
    pytest.importorskip("mcp.server.mcpserver")
    from agentarts import mcp_server

    server = mcp_server.create_server()
    tool_names = {tool.name for tool in await server.list_tools()}
    assert {"search_literature", "ground_claims"} <= tool_names
