"""Crossref / arXiv Provider：适配既有 sources.py 能力（中文期刊+被引数 / arXiv API）。"""
from __future__ import annotations

from sources import arxiv_search_raw, crossref_search

from .base import PaperProvider


class CrossrefProvider(PaperProvider):
    name = "crossref"

    async def search(self, query: str, limit: int = 10) -> list[dict]:
        return await crossref_search(query, limit)


class ArxivProvider(PaperProvider):
    name = "arxiv"

    async def search(self, query: str, limit: int = 10) -> list[dict]:
        return await arxiv_search_raw(query, limit)
