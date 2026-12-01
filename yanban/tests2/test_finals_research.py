from fastapi.testclient import TestClient
import pytest

import companion.db as db
from companion.conversation import dialogue_manager
from companion.memory import paper_memory


@pytest.fixture
def research(tmp_path, monkeypatch):
    from companion.literature import matrix
    from leader import app

    monkeypatch.setattr(db, 'DB_PATH', tmp_path / 'research.db')
    monkeypatch.setattr(matrix, 'MATRIX_DIR', tmp_path / 'matrix')
    monkeypatch.setattr(db, '_CONN', None)
    project_id = dialogue_manager.create_project(name='候选研究')
    papers = [
        {'id': 'first', 'title': 'Shared plans for research tasks', 'doi': '10.1000/first',
         'abstract': 'Our common plan coordinates distributed tasks.'},
        {'id': 'second', 'title': 'Collaborative scheduling across agents',
         'abstract': 'The agent scheduler compares team allocations.'},
        {'id': 'third', 'title': 'Independent planning agents',
         'abstract': 'We evaluate local scheduling constraints.'},
    ]
    paper_memory.save_many(project_id, papers)
    yield TestClient(app), project_id, papers
    if db._CONN is not None:
        db._CONN.close()


def test_matrix_compares_only_explicitly_selected_eligible_papers(research):
    client, project_id, _ = research
    endpoint = f'/companion/literature/{project_id}/matrix'
    response = client.post(endpoint, json={'paper_ids': ['second', 'first']})
    assert response.status_code == 200
    assert {row['id'] for row in response.json()['rows']} == {'second', 'first'}


@pytest.mark.parametrize('chosen', [['first', 'first'], ['first', 'missing'], ['first'], ['first', 'third']])
def test_matrix_rejects_duplicates_missing_and_excluded_choices(research, chosen):
    client, project_id, papers = research
    paper_memory.record_feedback(project_id, papers[2], 'rejected', '不符合课题')
    response = client.post(f'/companion/literature/{project_id}/matrix', json={'paper_ids': chosen})
    assert response.status_code in (400, 422)


def test_citation_checks_the_identified_paper_even_when_order_changes(research):
    client, project_id, papers = research
    response = client.post('/companion/cite/context', json={
        'project_id': project_id,
        'paper_id': 'second',
        'paper_index': 1,
        'claim': 'The agent scheduler compares team allocations',
    })
    assert response.status_code == 200
    assert response.json()['paper']['title'] == papers[1]['title']
    assert response.json()['status'] == 'grounded'


def test_citation_does_not_fall_back_after_an_explicit_id_miss(research):
    client, project_id, _ = research
    response = client.post('/companion/cite/context', json={
        'project_id': project_id, 'paper_id': 'unknown', 'paper_index': 1, 'claim': 'common plan',
    })
    assert response.status_code == 404


def test_retrieved_existing_paper_keeps_its_id_and_feedback(research):
    _, project_id, papers = research
    paper_memory.record_feedback(project_id, papers[0], 'rejected', '不符合课题')
    duplicate = dict(papers[0], id='new-id', doi='https://doi.org/10.1000/FIRST')
    assert paper_memory.save_many(project_id, [duplicate]) == 0
    assert duplicate['id'] == 'first'
    assert duplicate['status'] == 'rejected'
    assert duplicate['user_feedback'] == '不符合课题'


@pytest.mark.parametrize('alias_key', [
    {'doi': '10.48550/arXiv.2308.08155v2'},
    {'url': 'https://arxiv.org/pdf/2308.08155v2.pdf'},
])
def test_arxiv_alias_preserves_paper_id_and_exclusion(research, alias_key):
    _, project_id, _ = research
    first = {'id': 'arxiv-first', 'title': 'Preparing research plans', 'doi': 'arXiv:2308.08155v1'}
    alias = {'id': 'arxiv-alias', 'title': 'Updated research planning title', **alias_key}
    paper_memory.save_many(project_id, [first])
    paper_memory.record_feedback(project_id, first, 'rejected', '题目偏离')
    assert paper_memory.save_many(project_id, [alias]) == 0
    assert (alias['id'], alias['status'], alias['user_feedback']) == ('arxiv-first', 'rejected', '题目偏离')


def test_new_arxiv_alias_is_ranked_using_existing_feedback(research):
    from companion.intent.model import ResearchIntent
    from companion.literature import engine

    _, project_id, _ = research
    first = {'id': 'saved-preprint', 'title': 'First title', 'doi': 'arXiv:2308.08155v1'}
    paper_memory.save_many(project_id, [first])
    paper_memory.record_feedback(project_id, first, 'rejected', '题目偏离')
    alias = {'id': 'fresh-preprint', 'title': 'Revised title', 'url': 'https://arxiv.org/abs/2308.08155v2', 'scores': {}}
    engine._attach_reasons([alias], ResearchIntent(project_id=project_id), engine._intent_feedback(project_id))
    assert alias['scores']['final'] == 0.05


def test_published_alias_keeps_preprint_identity_and_rejection(research):
    from companion.literature import engine

    _, project_id, _ = research
    title = 'Visual phishing detection: an evaluation'
    saved = {'id': 'preprint', 'title': title, 'doi': 'arXiv:2401.01234v1', 'abstract': 'Original methods.'}
    paper_memory.save_many(project_id, [saved])
    paper_memory.record_feedback(project_id, saved, 'rejected', '已读过')
    [merged] = engine._dedup([
        dict(saved, id='arrival', abstract='Longer full abstract.'),
        {'id': 'published', 'title': title, 'doi': '10.1234/publisher'},
    ])
    assert paper_memory.save_many(project_id, [merged]) == 0
    assert merged['id'] == 'preprint'
    next_round = {'id': 'renamed', 'title': 'A revised title',
                  'url': 'https://arxiv.org/abs/2401.01234v2'}
    assert paper_memory.save_many(project_id, [next_round]) == 0
    assert (next_round['id'], next_round['status'], next_round['user_feedback']) == (
        'preprint', 'rejected', '已读过')


def test_identified_papers_never_adopt_an_unidentified_title_match(research):
    from companion.literature import engine

    _, project_id, _ = research
    old = {'id': 'unknown-old', 'title': 'Shared title', 'year': 2020}
    paper_memory.save_many(project_id, [old])
    papers = [
        {'id': 'first-doi', 'title': 'Shared title', 'doi': '10.1234/first', 'scores': {}},
        {'id': 'second-doi', 'title': 'Shared title', 'doi': '10.1234/second', 'scores': {}},
    ]
    assert paper_memory.save_many(project_id, papers) == 2
    assert {paper['id'] for paper in papers} == {'first-doi', 'second-doi'}
    assert len(paper_memory.list_papers(project_id)) == 6
    from companion.intent.model import ResearchIntent
    engine._attach_reasons(papers, ResearchIntent(project_id=project_id),
                           {'rejected': {'sharedtitle'}})
    assert [paper['scores']['final'] for paper in papers] == [0.4, 0.4]


def test_cross_round_title_match_rejects_conflicting_doi(research):
    _, project_id, _ = research
    saved = {'id': 'work-a', 'title': 'Shared title', 'doi': '10.1234/a', 'arxiv_aliases': ['2401.01234']}
    paper_memory.save_many(project_id, [saved])
    paper_memory.record_feedback(project_id, saved, 'rejected', '不符合')
    incoming = {'id': 'work-b', 'title': 'Shared title', 'doi': '10.1234/b', 'scores': {}}
    assert paper_memory.save_many(project_id, [incoming]) == 1
    assert incoming['id'] == 'work-b'
    stored = {p['id']: p for p in paper_memory.list_papers(project_id)}
    assert stored['work-a']['doi'] == '10.1234/a' and stored['work-a']['status'] == 'rejected'
    assert stored['work-b']['status'] == 'recommended'


def test_cross_round_title_match_rejects_conflicting_arxiv(research):
    _, project_id, _ = research
    saved = {'id': 'prep-a', 'title': 'Shared title', 'doi': 'arXiv:2401.01234v1'}
    paper_memory.save_many(project_id, [saved])
    paper_memory.record_feedback(project_id, saved, 'rejected', '不符合')
    incoming = {'id': 'prep-b', 'title': 'Shared title', 'doi': 'arXiv:2401.09999v1', 'scores': {}}
    assert paper_memory.save_many(project_id, [incoming]) == 1
    assert incoming['id'] == 'prep-b'


def test_feedback_cannot_write_another_projects_paper(research):
    _, project_a, _ = research
    project_b = dialogue_manager.create_project(name='另一项目')
    foreign = {'id': 'b-paper', 'title': 'Shared title', 'doi': '10.1234/b'}
    paper_memory.save_many(project_b, [foreign])
    # 用 B 项目的论文 id 向 A 项目报反馈：不得改写 B 的那条
    paper_memory.record_feedback(project_a, {'id': 'b-paper', 'title': 'Shared title'}, 'rejected', '跨项目')
    b_rows = {p['id']: p for p in paper_memory.list_papers(project_b)}
    assert b_rows['b-paper']['status'] == 'recommended'
    assert b_rows['b-paper']['user_feedback'] == ''
    a_ids = {p['id'] for p in paper_memory.list_papers(project_a)}
    assert 'b-paper' not in a_ids


def test_alternative_citation_includes_the_supporting_paper_id(research):
    client, project_id, _ = research
    response = client.post('/companion/cite/context', json={
        'project_id': project_id, 'paper_id': 'first',
        'claim': 'The agent scheduler compares team allocations',
    })
    assert response.status_code == 200
    assert response.json()['status'] == 'misnumbered'
    assert response.json()['supporter']['paper_id'] == 'second'


def test_project_snapshot_reopens_the_latest_turn_in_chronological_order(research):
    client, project_id, _ = research
    for number in range(202):
        dialogue_manager.add_message(project_id, 'user', f'question {number}')
    result = client.get(f'/companion/project/{project_id}').json()
    assert len(result['messages']) == 200
    assert result['messages'][0]['content'] == 'question 2'
    assert result['messages'][-1]['content'] == 'question 201'


@pytest.mark.parametrize('replace_at_same_path', [False, True])
def test_pdf_evidence_uses_current_contiguous_passages(tmp_path, monkeypatch, replace_at_same_path):
    import pymupdf
    from companion.literature import matrix
    from companion.paper import downloader

    path = tmp_path / 'paper.pdf'

    def write_pdf(first_line):
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text((70, 70), f'Method\n{first_line}\nResults\nWe report the results.\nMethod\nA later method is discussed.')
            doc.save(path)

    monkeypatch.setattr(downloader, 'pdf_path_for', lambda *args: path)
    monkeypatch.setattr(matrix, 'MATRIX_DIR', tmp_path / 'matrix')
    paper = {'id': 'paper', 'title': 'A history of research methods'}
    write_pdf('The study begins here.')
    source = matrix.collect_sources('project', [paper])['paper']
    assert any('The study begins here.' in part for _, part in source.excerpts)
    if not replace_at_same_path:
        stitched = 'The study begins here.\nA later method is discussed.'
        assert all(stitched not in part for _, part in source.excerpts)
        return

    write_pdf('A new question was posed.')
    source = matrix.collect_sources('project', [paper])['paper']
    assert all('The study begins here.' not in part for _, part in source.excerpts)
    assert any('A new question was posed.' in part for _, part in source.excerpts)
