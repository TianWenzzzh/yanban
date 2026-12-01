"""B3 元数据、分类、全文检索与近似查重：离线红→绿合同。"""
from __future__ import annotations

import json

import pymupdf
import pytest

import companion.db as db
from companion.literature.discovery import (
    classify_paper,
    enrich_metadata,
    find_near_duplicates,
    search_fulltext,
)
from companion.memory import paper_memory
from companion.paper import downloader


NOW = "2026-11-25T08:00:00+00:00"


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "discovery.db")
    monkeypatch.setattr(db, "_CONN", None)
    monkeypatch.setattr(downloader, "PDF_DIR", tmp_path / "pdf")
    yield "project"
    if db._CONN is not None:
        db._CONN.close()


def _write_pdf(project_id, paper_id, *pages):
    path = downloader.PDF_DIR / project_id / f"{paper_id}.pdf"
    path.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open() as doc:
        for text in pages:
            page = doc.new_page()
            page.insert_text((70, 70), text)
        doc.save(path)
    return path


def _token_pdf_text(first, last):
    # 真实 PDF 的单行长度有限；按 12 个 token 换行，避免页面外文本被 PyMuPDF 丢弃。
    return "\n".join(" ".join(f"w{i:03d}" for i in range(start, min(start + 12, last)))
                     for start in range(first, last, 12))


def _insert_raw(project_id, *papers):
    conn = db.get_conn()
    for paper in papers:
        conn.execute(
            "INSERT INTO papers (id, project_id, paper_json, status, created_at) "
            "VALUES (?,?,?,?,?)",
            (paper["id"], project_id, json.dumps(paper), "recommended", NOW),
        )
    conn.commit()


async def test_metadata_uses_three_doi_endpoints_and_traces_each_value(store):
    paper = {"id": "a", "title": "Original", "doi": "https://doi.org/10.1234/Example"}
    original = json.loads(json.dumps(paper))
    calls = []

    async def fetch(url, **kwargs):
        calls.append((url, kwargs))
        if "openalex" in url:
            return {"cited_by_count": 17}
        if "crossref" in url:
            return {"container-title": ["Journal of Tests"], "ISSN": ["1234-5679", "9876-5432"]}
        return {"oa_status": "green", "best_oa_location": {"url_for_pdf": "https://example.test/a.pdf"}}

    result = await enrich_metadata(paper, fetch=fetch, now=NOW)

    assert paper == original
    assert result is not paper
    assert result["title"] == "Original"
    assert [url for url, _ in calls] == [
        "https://api.openalex.org/works/https://doi.org/10.1234/Example",
        "https://api.crossref.org/works/10.1234/Example",
        "https://api.unpaywall.org/v2/10.1234/Example",
    ]
    assert calls[2][1]["params"] == {"email": "team@yanban.local"}
    assert result["metrics"]["citation_count"] == {
        "value": 17, "source": "openalex", "retrieved_at": NOW, "status": "ok",
    }
    assert result["metrics"]["journal_title"]["value"] == "Journal of Tests"
    assert result["metrics"]["journal_title"]["source"] == "crossref"
    assert result["metrics"]["journal_issn"]["value"] == "1234-5679"
    assert result["metrics"]["oa_status"]["value"] == "green"
    assert result["metrics"]["best_oa_location"]["source"] == "unpaywall"


async def test_metadata_fetches_three_sources_concurrently(store):
    import asyncio

    active = 0
    peak = 0

    async def fetch(url, **kwargs):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0.02)
        active -= 1
        return {"cited_by_count": 0} if "openalex" in url else {}

    await enrich_metadata({"id": "a", "doi": "10.1234/a"}, fetch=fetch, now=NOW)
    assert peak == 3


async def test_metadata_source_failure_is_unknown_not_zero_and_keeps_other_sources(store):
    async def fetch(url, **kwargs):
        if "openalex" in url:
            return {"cited_by_count": 0}
        if "crossref" in url:
            raise RuntimeError("offline")
        return ["not", "an", "object"]

    result = await enrich_metadata(
        {"id": "a", "title": "Keep me", "doi": "10.1234/a"}, fetch=fetch, now=NOW,
    )

    assert result["metrics"]["citation_count"]["value"] == 0
    assert result["metrics"]["citation_count"]["status"] == "ok"
    for field in ("journal_title", "journal_issn"):
        metric = result["metrics"][field]
        assert metric["value"] is None
        assert metric["status"] == "unknown"
        assert metric["retrieved_at"] == NOW
    for field in ("oa_status", "best_oa_location"):
        assert result["metrics"][field]["value"] is None
        assert result["metrics"][field]["status"] == "unknown"


async def test_metadata_unknown_does_not_erase_existing_citation_count(store):
    async def fetch(url, **kwargs):
        if "openalex" in url:
            raise RuntimeError("offline")
        return {}

    result = await enrich_metadata(
        {"id": "a", "doi": "10.1234/a", "citation_count": 12, "source": ["semantic_scholar"]},
        fetch=fetch,
        now=NOW,
    )
    assert result["citation_count"] == 12
    assert result["metrics"]["citation_count"]["value"] == 12
    assert result["metrics"]["citation_count"]["source"] == "existing"
    assert result["metrics"]["citation_count"]["origin_sources"] == ["semantic_scholar"]


async def test_metadata_refresh_keeps_each_previous_metric_when_its_source_is_offline(store):
    previous = {
        "citation_count": {"value": 12, "source": "openalex", "retrieved_at": "2026-11-20T00:00:00+00:00", "status": "ok"},
        "journal_title": {"value": "Previous Journal", "source": "crossref", "retrieved_at": "2026-11-20T00:00:00+00:00", "status": "ok"},
        "journal_issn": {"value": "1234-5679", "source": "crossref", "retrieved_at": "2026-11-20T00:00:00+00:00", "status": "ok"},
        "oa_status": {"value": "green", "source": "unpaywall", "retrieved_at": "2026-11-20T00:00:00+00:00", "status": "ok"},
        "best_oa_location": {"value": {"url_for_pdf": "https://example.test/a.pdf"}, "source": "unpaywall", "retrieved_at": "2026-11-20T00:00:00+00:00", "status": "ok"},
    }

    async def offline(*args, **kwargs):
        raise RuntimeError("offline")

    result = await enrich_metadata(
        {"id": "a", "doi": "10.1234/a", "metrics": previous}, fetch=offline, now=NOW,
    )
    for field, metric in previous.items():
        assert result["metrics"][field] == metric


async def test_user_metrics_fill_unavailable_authority_fields_without_claiming_authority(store):
    async def forbidden(*args, **kwargs):
        raise AssertionError("无 DOI 不得访问元数据源")

    result = await enrich_metadata(
        {"id": "a", "title": "Preprint", "user_metrics": {
            "cas_partition": "1区", "jcr": "Q1", "impact_factor": "9.9",
        }},
        fetch=forbidden,
        now=NOW,
    )
    for field, value in (("cas_partition", "1区"), ("jcr", "Q1"), ("impact_factor", "9.9")):
        assert result["metrics"][field] == {
            "value": value, "source": "user", "retrieved_at": NOW,
            "status": "ok", "authority": "non_authoritative",
        }


async def test_metadata_malformed_source_fields_are_unknown_not_coerced(store):
    async def fetch(url, **kwargs):
        if "openalex" in url:
            return {"cited_by_count": "17"}
        if "crossref" in url:
            return {"container-title": "Not a list", "ISSN": {"bad": "shape"}}
        return {"oa_status": ["green"], "best_oa_location": "not a location"}

    result = await enrich_metadata({"id": "a", "doi": "10.1234/a"}, fetch=fetch, now=NOW)

    for field in ("citation_count", "journal_title", "journal_issn", "oa_status", "best_oa_location"):
        assert result["metrics"][field]["value"] is None
        assert result["metrics"][field]["status"] == "unknown"


async def test_metadata_without_doi_never_fetches_and_never_invents_authority_metrics(store):
    async def forbidden(*args, **kwargs):
        raise AssertionError("无 DOI 不得访问元数据源")

    result = await enrich_metadata({"id": "a", "title": "Preprint"}, fetch=forbidden, now=NOW)

    assert result["metrics"]["citation_count"]["status"] == "unknown"
    assert result["metrics"]["citation_count"]["value"] is None
    for field in ("cas_partition", "jcr", "impact_factor"):
        assert result["metrics"][field] == {
            "value": None, "source": "unavailable", "retrieved_at": NOW, "status": "unknown",
        }


async def test_user_metrics_are_non_authoritative_and_cannot_replace_retrieved_values(store):
    async def fetch(url, **kwargs):
        if "openalex" in url:
            return {"cited_by_count": 8}
        if "crossref" in url:
            raise RuntimeError("offline")
        return {"oa_status": "closed", "best_oa_location": None}

    result = await enrich_metadata(
        {"id": "a", "doi": "10.1234/a", "user_metrics": {
            "citation_count": 99,
            "journal_title": {"value": "My journal", "source": "user"},
            "oa_status": 100,
        }},
        fetch=fetch,
        now=NOW,
    )

    assert result["metrics"]["citation_count"]["value"] == 8
    assert result["metrics"]["citation_count"]["source"] == "openalex"
    journal = result["metrics"]["journal_title"]
    assert (journal["value"], journal["status"]) == ("My journal", "ok")
    assert journal["source"] == "user"
    assert journal["authority"] == "non_authoritative"
    assert result["metrics"]["oa_status"]["value"] == "closed"
    assert result["metrics"]["oa_status"]["source"] == "unpaywall"


@pytest.mark.parametrize(("title", "abstract", "label"), [
    ("Deep learning for language models", "", "人工智能"),
    ("A clinical trial of treatment", "", "医学"),
    ("Gene expression in plants", "", "生物"),
    ("Robotic control system design", "", "工程"),
    ("A proof of the theorem", "", "数学"),
    ("Public policy and social behaviour", "", "社会科学"),
    ("Database index optimization", "", "计算机科学"),
])
def test_mock_classification_uses_controlled_keywords(title, abstract, label, monkeypatch):
    import llm

    monkeypatch.setattr(llm, "LLM_MOCK", True)
    result = classify_paper({"title": title, "abstract": abstract})

    assert result["field"] == "discipline"
    assert result["label"] == label
    assert result["source"] == "keyword"
    assert result["status"] == "classified"
    assert 0 < result["confidence"] <= 1


def test_unknown_classification_is_explicit_and_use_llm_false_never_calls_model(monkeypatch):
    import llm

    monkeypatch.setattr(llm, "LLM_MOCK", False)

    async def forbidden(*args, **kwargs):
        raise AssertionError("use_llm=False 不得调用模型")

    monkeypatch.setattr(llm, "chat_json", forbidden)
    result = classify_paper({"title": "Untitled notes"}, use_llm=False)
    assert result == {
        "field": "discipline", "label": "其他", "confidence": 0.0,
        "source": "keyword", "status": "unknown",
    }


def test_llm_classification_accepts_only_a_controlled_label_and_adds_no_facts(monkeypatch):
    import llm

    monkeypatch.setattr(llm, "LLM_MOCK", False)
    prompts = []

    async def fake_chat_json(prompt, **kwargs):
        prompts.append(prompt)
        return {"label": "医学", "confidence": 0.91, "invented_fact": "must not escape"}

    monkeypatch.setattr(llm, "chat_json", fake_chat_json)
    result = classify_paper({"title": "Treatment study", "abstract": "A randomised trial."})

    assert result == {
        "field": "discipline", "label": "医学", "confidence": 0.91,
        "source": "llm", "status": "classified",
    }
    assert "Treatment study" in prompts[0]
    assert "A randomised trial." in prompts[0]


@pytest.mark.parametrize("response", [RuntimeError("offline"), {"label": "化学", "confidence": 1}])
def test_llm_failure_or_invalid_label_falls_back_to_keywords(response, monkeypatch):
    import llm

    monkeypatch.setattr(llm, "LLM_MOCK", False)

    async def fake_chat_json(prompt, **kwargs):
        if isinstance(response, Exception):
            raise response
        return response

    monkeypatch.setattr(llm, "chat_json", fake_chat_json)
    result = classify_paper({"title": "Deep learning model", "abstract": "neural network"})
    assert result["label"] == "人工智能"
    assert result["source"] == "keyword_fallback"
    assert result["status"] == "classified"


def test_fulltext_searches_metadata_terms_and_annotation_notes(store):
    project_id = store
    paper_memory.save_many(project_id, [{
        "id": "a", "title": "TitleNeedle", "abstract": "AbstractNeedle",
        "terms": ["TermNeedle"], "keywords": ["KeywordNeedle"],
    }])
    conn = db.get_conn()
    conn.execute(
        "INSERT INTO reader_annotations "
        "(project_id, filename, block_id, sentence_idx, kind, note, anchor_sha, created_at, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (project_id, "a.pdf", "block", 0, "view", "FirstNoteNeedle", "sha", NOW, NOW),
    )
    conn.execute(
        "INSERT INTO reader_annotations "
        "(project_id, filename, block_id, sentence_idx, kind, note, anchor_sha, created_at, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?,?)",
        (project_id, "a.pdf", "other-block", 0, "method", "SecondNoteNeedle", "sha2", NOW, NOW),
    )
    conn.commit()

    expected = {
        "titleneedle": ("title", "TitleNeedle"),
        "abstractneedle": ("abstract", "AbstractNeedle"),
        "termneedle": ("terms", "TermNeedle"),
        "keywordneedle": ("terms", "KeywordNeedle"),
        "firstnoteneedle": ("annotation", "FirstNoteNeedle"),
        "secondnoteneedle": ("annotation", "SecondNoteNeedle"),
    }
    for query, (evidence_type, snippet) in expected.items():
        [result] = search_fulltext(project_id, query)
        assert result["paper_id"] == "a"
        assert result["evidence_type"] == evidence_type
        assert snippet.casefold() in result["snippet"].casefold()
        assert result["page"] is None and result["section"] is None


def test_fulltext_searches_project_library_terms(store):
    project_id = store
    paper_memory.save_many(project_id, [{"id": "a", "title": "Paper", "abstract": ""}])
    conn = db.get_conn()
    conn.execute(
        "INSERT INTO library_terms (project_id,term,translation,definition,source,paper_id,created_at,updated_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (project_id, "GraphRAG", "图检索增强", "LibraryTermNeedle", "user", "a", NOW, NOW),
    )
    conn.commit()

    [result] = search_fulltext(project_id, "librarytermneedle")
    assert result["paper_id"] == "a"
    assert result["evidence_type"] == "terms"
    assert "LibraryTermNeedle" in result["snippet"]


def test_fulltext_parses_real_pdf_with_casefold_page_section_and_snippet(store):
    project_id = store
    paper_memory.save_many(project_id, [{"id": "pdf", "title": "Cached paper", "abstract": ""}])
    _write_pdf(
        project_id, "pdf",
        "Abstract\nWe introduce the method.\n1. Introduction\nBackground only.",
        "Method\nA UNIQUE ZebraSignal appears here with surrounding evidence.",
    )

    [result] = search_fulltext(project_id, "zebrasignal")

    assert result == {
        "paper_id": "pdf", "title": "Cached paper",
        "snippet": "A UNIQUE ZebraSignal appears here with surrounding evidence.",
        "page": 2, "section": "method", "evidence_type": "fulltext",
    }


def test_fulltext_skips_corrupt_pdf_and_performs_no_database_writes(store):
    project_id = store
    paper_memory.save_many(project_id, [
        {"id": "bad", "title": "Broken cache", "abstract": ""},
        {"id": "good", "title": "Good cache", "abstract": ""},
    ])
    bad = downloader.PDF_DIR / project_id / "bad.pdf"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"%PDF-1.7\nthis is truncated and cannot be parsed")
    _write_pdf(project_id, "good", "Method\nReliableNeedle is present.")
    before = db.get_conn().total_changes

    results = search_fulltext(project_id, "reliableneedle")

    assert [row["paper_id"] for row in results] == ["good"]
    assert db.get_conn().total_changes == before


def test_fulltext_rejects_blank_query_and_limits_results_and_scanned_papers(store):
    project_id = store
    paper_memory.save_many(project_id, [
        {"id": "b", "title": "Needle B", "abstract": ""},
        {"id": "a", "title": "Needle A", "abstract": ""},
    ])
    with pytest.raises(ValueError):
        search_fulltext(project_id, "  ")
    with pytest.raises(ValueError):
        search_fulltext(project_id, "needle", limit=0)

    assert [r["paper_id"] for r in search_fulltext(project_id, "needle", max_papers=1)] == ["a"]
    assert [r["paper_id"] for r in search_fulltext(project_id, "needle", limit=1)] == ["a"]
    assert [r["paper_id"] for r in search_fulltext(project_id, "needle")] == ["a", "b"]


def test_fulltext_and_duplicates_do_not_silently_skip_papers_after_200(store):
    project_id = store
    _insert_raw(project_id, *[
        {"id": f"p{index:03d}", "title": f"Paper {index}", "abstract": ""}
        for index in range(201)
    ])
    conn = db.get_conn()
    conn.execute("UPDATE papers SET paper_json=? WHERE project_id=? AND id='p200'",
                 (json.dumps({"id": "p200", "title": "LastNeedle", "abstract": ""}), project_id))
    conn.execute("UPDATE papers SET paper_json=? WHERE project_id=? AND id='p199'",
                 (json.dumps({"id": "p199", "title": "LastNeedle", "abstract": ""}), project_id))
    conn.commit()

    assert [row["paper_id"] for row in search_fulltext(project_id, "lastneedle")] == ["p199", "p200"]
    assert find_near_duplicates(project_id) == [
        {"a_paper_id": "p199", "b_paper_id": "p200", "score": 1.0, "basis": "title"},
    ]


def test_fulltext_enforces_pdf_byte_and_extracted_text_caps(store, monkeypatch):
    from companion.literature import discovery

    project_id = store
    paper_memory.save_many(project_id, [{"id": "large", "title": "Large", "abstract": ""}])
    path = _write_pdf(project_id, "large", "Method\nBeyondByteCap and BeyondTextCap.")
    monkeypatch.setattr(discovery, "MAX_PDF_BYTES", 8)
    assert search_fulltext(project_id, "beyondbytecap") == []
    monkeypatch.setattr(discovery, "MAX_PDF_BYTES", 50 * 1024 * 1024)
    monkeypatch.setattr(discovery, "MAX_TEXT_CHARS", 12)
    assert search_fulltext(project_id, "beyondtextcap") == []
    assert path.stat().st_size > 8


def test_duplicate_identity_reuses_doi_and_arxiv_aliases(store):
    project_id = store
    _insert_raw(
        project_id,
        {"id": "b", "title": "Published", "doi": "https://doi.org/10.1234/A"},
        {"id": "a", "title": "Preprint", "doi": "arXiv:2401.01234v1"},
        {"id": "c", "title": "Version two", "url": "https://arxiv.org/abs/2401.01234v2",
         "arxiv_aliases": ["2401.01234"]},
        {"id": "d", "title": "DOI alias", "doi": "10.1234/a"},
    )

    assert find_near_duplicates(project_id) == [
        {"a_paper_id": "a", "b_paper_id": "c", "score": 1.0, "basis": "identity"},
        {"a_paper_id": "b", "b_paper_id": "d", "score": 1.0, "basis": "identity"},
    ]


def test_same_normalized_title_matches_only_without_stable_identity(store):
    project_id = store
    paper_memory.save_many(project_id, [
        {"id": "a", "title": "  A   Study! "},
        {"id": "b", "title": "a study"},
        {"id": "doi-a", "title": "Shared title", "doi": "10.1234/a"},
        {"id": "doi-b", "title": "Shared title", "doi": "10.1234/b"},
    ])

    assert find_near_duplicates(project_id) == [
        {"a_paper_id": "a", "b_paper_id": "b", "score": 1.0, "basis": "title"},
    ]


def test_fulltext_jaccard_threshold_is_inclusive_and_conflicting_doi_never_matches(store):
    project_id = store
    _insert_raw(
        project_id,
        {"id": "a", "title": "First", "abstract": " ".join(f"w{i:03d}" for i in range(95))},
        {"id": "b", "title": "Second", "abstract": " ".join(f"w{i:03d}" for i in range(9, 104))},
        {"id": "doi-a", "title": "Conflicting A", "doi": "10.1234/a"},
        {"id": "doi-b", "title": "Conflicting B", "doi": "10.1234/b"},
    )
    # 91 个 5-shingle，交集 82、并集 100 => Jaccard 恰为 0.82。
    _write_pdf(project_id, "a", _token_pdf_text(0, 95))
    _write_pdf(project_id, "b", _token_pdf_text(9, 104))
    _write_pdf(project_id, "doi-a", "identical body tokens zero one two three four five six")
    _write_pdf(project_id, "doi-b", "identical body tokens zero one two three four five six")

    pairs = find_near_duplicates(project_id, threshold=0.82)
    assert pairs == [{"a_paper_id": "a", "b_paper_id": "b", "score": pytest.approx(0.82), "basis": "fulltext"}]
    assert find_near_duplicates(project_id, threshold=0.820001) == []
    assert find_near_duplicates(project_id, threshold=1.0) == []


def test_duplicate_results_are_deterministically_sorted_and_read_only(store):
    project_id = store
    _insert_raw(
        project_id,
        {"id": "c", "title": "Same Title"},
        {"id": "a", "title": "same title"},
        {"id": "b", "title": "SAME   TITLE"},
    )
    before = db.get_conn().total_changes
    expected = [
        {"a_paper_id": "a", "b_paper_id": "b", "score": 1.0, "basis": "title"},
        {"a_paper_id": "a", "b_paper_id": "c", "score": 1.0, "basis": "title"},
        {"a_paper_id": "b", "b_paper_id": "c", "score": 1.0, "basis": "title"},
    ]
    assert find_near_duplicates(project_id) == expected
    assert find_near_duplicates(project_id) == expected
    assert db.get_conn().total_changes == before


@pytest.mark.parametrize("threshold", [-0.01, 1.01])
def test_duplicate_rejects_invalid_threshold(store, threshold):
    with pytest.raises(ValueError):
        find_near_duplicates(store, threshold=threshold)
