"""Phase C 文献引擎测试：去重 / 排序 / 推荐理由 / Provider 降级。全部离线。"""
from __future__ import annotations

import sys
import pathlib

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from companion.intent.model import ResearchIntent
from companion.literature import engine
from companion.literature.engine import _dedup, _attach_reasons, _normalize
from companion.literature.providers.base import PaperProvider


def _paper(title, doi="", year=2025, citations=10, source="crossref"):
    return _normalize({"title": title, "doi": doi, "year": year, "citations": citations,
                       "authors": ["A"], "venue": "IEEE Access"}, source)


def test_dedup_same_doi_once():
    a = _paper("Fishing Website Detection", doi="10.1000/x")
    b = _paper("Fishing Website Detection", doi="10.1000/x")  # 同 DOI 重复
    c = _paper("A Different Paper", doi="10.1000/y")
    out = _dedup([a, b, c])
    assert len(out) == 2


def test_dedup_same_title_no_doi():
    a = _paper("Visual Phishing Detection with CLIP")
    b = _paper("Visual Phishing Detection with CLIP")  # 无 DOI，标题相同
    out = _dedup([a, b])
    assert len(out) == 1


@pytest.mark.parametrize("alias", [
    " HTTPS://DX.DOI.ORG/10.1234/CLIP%281%29?ref=x#abstract ",
    " DOI: 10.1234/CLIP(1) ",
])
def test_dedup_normalizes_doi_aliases_and_keeps_fuller_abstract(alias):
    first = _paper("Visual Phishing Detection with CLIP", doi="10.1234/clip(1)")
    richer = _paper("An updated title for the same work", doi=alias, source="openalex")
    richer["abstract"] = "We evaluate vision encoders on three phishing datasets."
    lookalike = _paper("A different phishing paper", doi="https://doi.org.example/10.1234/clip(1)")

    out = _dedup([first, richer, lookalike])

    assert len(out) == 2
    assert out[0]["abstract"] == richer["abstract"]
    assert "openalex" in out[0]["source"]
    assert out[1]["id"] == lookalike["id"]


def test_dedup_arxiv_aliases_across_versions_even_when_title_changes():
    first = _paper("Phishing Detection", doi="arXiv:2401.01234v1", source="arxiv")
    second = _paper("A New Title", doi="10.48550/ARXIV.2401.01234", source="openalex")
    third = _paper("An Even Newer Title", doi="https://arxiv.org/abs/2401.01234v3", source="arxiv")
    other = _paper("A different preprint", doi="arXiv:2401.01235v1", source="arxiv")

    assert len(_dedup([first, second, third, other])) == 2


def test_dedup_unambiguous_title_keeps_publisher_doi_and_preprint_abstract():
    preprint = _paper("Visual Phishing Detection: An Evaluation", doi="arXiv:2401.01234", source="arxiv")
    preprint["abstract"] = "A full account of the experimental design and results."
    published = _paper("Visual phishing detection — an evaluation", doi="10.1234/clip")

    out = _dedup([preprint, published])

    assert [(p["doi"], p["abstract"]) for p in out] == [("10.1234/clip", preprint["abstract"])]
    assert set(out[0]["source"]) == {"crossref", "arxiv"}


def test_dedup_keeps_conflicting_real_dois_with_same_title():
    title = "An Introduction to Visual Phishing Detection"
    preprint = _paper(title, doi="10.48550/arXiv.2401.01234", source="openalex")
    a = _paper(title, doi="10.1234/a")
    b = _paper(title, doi="10.1234/b")
    assert {p["doi"] for p in _dedup([preprint, a, b])} >= {"10.1234/a", "10.1234/b"}


def test_dedup_does_not_merge_titles_sharing_only_a_prefix():
    prefix = "A comprehensive evaluation of approaches to detecting sophisticated phishing websites with "
    assert len(_dedup([_paper(prefix + "CLIP"), _paper(prefix + "OCR")])) == 2


@pytest.fixture
def offline_corpus(monkeypatch):
    from companion.memory import paper_memory

    corpus = {}

    async def search(self, query, limit=10):
        return corpus.get((query, self.name), [])

    monkeypatch.setattr(PaperProvider, "safe_search", search)
    monkeypatch.setattr(paper_memory, "list_papers", lambda *args, **kwargs: [])
    return corpus


def test_search_year_from_is_inclusive_without_year_minus_one(offline_corpus):
    intent = ResearchIntent(project_id="p", topic="phishing", paper_preferences={"year_from": 2024})
    offline_corpus["phishing", "crossref"] = [
        {"title": "Phishing in the prior year", "year": 2023},
        {"title": "Phishing at the boundary", "year": "2024"},
        {"title": "Phishing after the boundary", "year": 2025},
        {"title": "Phishing with unknown date"},
    ]
    intent.extra["year_window_empty"] = True

    assert {p["year"] for p in engine.search_for_intent(intent)} == {2024, 2025}
    assert intent.extra["year_window_empty"] is False


def test_search_empty_year_window_never_falls_back_and_resets(offline_corpus):
    intent = ResearchIntent(project_id="p", topic="phishing", paper_preferences={"year_from": 2024})
    offline_corpus["phishing", "crossref"] = [
        {"title": "Phishing baseline", "year": 2018},
        {"title": "Phishing with unknown date"},
    ]

    assert engine.search_for_intent(intent) == []
    assert intent.extra["year_window_empty"] is True
    intent.paper_preferences.year_from = None
    assert {p["year"] for p in engine.search_for_intent(intent)} == {2018, None}
    assert intent.extra["year_window_empty"] is False


def test_search_keeps_in_window_copy_when_duplicate_has_older_metadata(offline_corpus):
    intent = ResearchIntent(project_id="p", topic="phishing", paper_preferences={"year_from": 2024})
    offline_corpus["phishing", "crossref"] = [
        {"title": "Phishing study", "doi": "10.1234/clip", "year": 2021, "abstract": "Longer old copy."},
    ]
    offline_corpus["phishing", "openalex"] = [
        {"title": "Phishing study", "doi": "10.1234/clip", "year": 2024},
    ]
    assert [p["year"] for p in engine.search_for_intent(intent)] == [2024]


def test_search_subquery_keeps_aliases_and_counts_only_new_papers(offline_corpus):
    intent = ResearchIntent(project_id="p", topic="phishing")
    offline_corpus["phishing", "crossref"] = [
        {"title": "Phishing study", "doi": "10.1234/clip", "year": 2024},
    ]
    offline_corpus["phishing", "arxiv"] = [
        {"title": "Phishing study", "doi": "arXiv:2401.01234v1", "year": 2024},
    ]
    offline_corpus["phishing survey", "openalex"] = [
        {"title": "Phishing study under a new title", "doi": "10.48550/arXiv.2401.01234v2", "year": 2024,
         "abstract": "A longer abstract found during the supplement."},
        {"title": "Phishing survey", "doi": "10.1234/survey", "year": 2024},
    ]

    out = engine.search_for_intent(intent)

    assert len(out) == 2
    first = next(p for p in out if p["doi"] == "10.1234/clip")
    assert first["abstract"] == "A longer abstract found during the supplement."
    added = intent.extra["subquery"]
    assert (added["before"], added["after"], added["added"]) == (1, 2, 1)
    assert added["added_ids"] == [next(p["id"] for p in out if p["title"] == "Phishing survey")]


def test_ranking_prefers_recent_cited_oa():
    intent = ResearchIntent(project_id="p")
    intent.apply_update({"paper_preferences.year_from": 2024})
    papers = [
        _paper("Old paper on phishing", year=2015, citations=200),
        _paper("Recent OA phishing survey", year=2025, citations=12, source="openalex"),
        _paper("Mid paper", year=2024, citations=30),
    ]
    for p in papers:
        p["open_access"] = p["title"].startswith("Recent")
    _attach_reasons(papers, intent)
    papers.sort(key=lambda p: -p["scores"].get("final", 0))
    assert papers[0]["title"].startswith("Recent OA")
    assert papers[0]["recommendation_reason"], "每篇必须有推荐理由"


def test_reasons_not_generic():
    p = _paper("Phishing Website Detection Using Visual Analysis", year=2025)
    intent = ResearchIntent(project_id="p")
    intent.apply_update({"topic": "钓鱼网站检测"})
    _attach_reasons([p], intent)
    assert p["recommendation_reason"]
    assert all("高度相关" not in r for r in p["recommendation_reason"]), "禁止废话式理由"


@pytest.mark.asyncio
async def test_concurrent_search_diagnostics_belong_to_their_own_request(monkeypatch):
    import asyncio
    from companion.literature.providers import base
    from companion.memory import paper_memory

    failed = asyncio.Event()
    resume = asyncio.Event()

    async def search(provider, query, limit):
        if "first" in query:
            if provider.name == "crossref":
                failed.set()
                raise RuntimeError("offline fixture")
            await resume.wait()
        return [{"title": f"{query} research paper", "year": 2025}]

    base.reset_breakers()
    monkeypatch.setattr(paper_memory, "list_papers", lambda *args, **kwargs: [])
    from companion.literature.providers.crossref_arxiv import ArxivProvider, CrossrefProvider
    from companion.literature.providers.openalex import OpenAlexProvider
    from companion.literature.providers.semantic_scholar import SemanticScholarProvider
    for provider in (ArxivProvider, CrossrefProvider, OpenAlexProvider, SemanticScholarProvider):
        monkeypatch.setattr(provider, "search", search)
    first = ResearchIntent(project_id="first", topic="first")
    second = ResearchIntent(project_id="second", topic="second")
    task = asyncio.create_task(engine.search_for_intent_async(first))
    try:
        await asyncio.wait_for(failed.wait(), timeout=2)
        assert await engine.search_for_intent_async(second)
        assert "provider_outage" not in second.extra
    finally:
        resume.set()
        await task
        base.reset_breakers()
    assert first.extra["provider_outage"] == "crossref"
    assert "search_error" not in first.extra


def test_provider_fallback_silent(monkeypatch):
    class BadProvider(PaperProvider):
        name = "bad"

        async def search(self, query, limit=10):
            raise RuntimeError("API down")

    class GoodProvider(PaperProvider):
        name = "good"

        async def search(self, query, limit=10):
            return [{"title": "Good Paper", "year": 2025}]

    import asyncio

    async def run():
        return await asyncio.gather(BadProvider().safe_search("q"), GoodProvider().safe_search("q"))

    bad, good = asyncio.run(run())
    assert bad == []      # 坏 Provider 静默降级（用户无感知）
    assert good and good[0]["title"] == "Good Paper"
