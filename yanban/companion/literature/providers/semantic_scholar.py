"""Semantic Scholar Provider：无 Key 可低频使用；429 时自动降级（调用方 safe_search）。"""
from __future__ import annotations

import httpx

from .base import PaperProvider, _client


class SemanticScholarProvider(PaperProvider):
    name = "semantic_scholar"
    BASE = "https://api.semanticscholar.org/graph/v1/paper/search"

    async def search(self, query: str, limit: int = 10) -> list[dict]:
        params = {
            "query": query,
            "limit": min(limit, 20),
            "fields": "title,authors,year,venue,externalIds,citationCount,abstract,isOpenAccess",
        }
        async with _client(timeout=20.0) as client:
            r = await client.get(self.BASE, params=params)
            r.raise_for_status()
        out = []
        for it in r.json().get("data", [])[:limit]:
            out.append({
                "title": (it.get("title") or "").strip(),
                "authors": [a.get("name", "") for a in (it.get("authors") or [])][:3],
                "year": it.get("year"),
                "venue": it.get("venue") or "",
                "doi": (it.get("externalIds") or {}).get("DOI", ""),
                "citations": it.get("citationCount", 0),
                "abstract": (it.get("abstract") or "")[:600],
                "open_access": bool(it.get("isOpenAccess")),
            })
        return out
