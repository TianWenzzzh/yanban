import { describe, expect, it } from 'vitest'
import { mergePapers, paperKey, type Paper } from '../functions/core/paper'

const base: Paper = {
  key: '', id: 'p1', title: 'ReAct: Synergizing Reasoning and Acting', abstract: '',
  authors: [], year: 2022, doi: null, url: 'https://arxiv.org/abs/2210.03629',
  source: 'arxiv', status: 'unread', exclusionReason: '',
}

describe('paper identity', () => {
  it('normalizes DOI URLs', () => {
    expect(paperKey({ ...base, doi: 'https://doi.org/10.1000/ABC' })).toBe('doi:10.1000/abc')
  })
  it('normalizes Unicode titles without DOI', () => {
    expect(paperKey({ ...base, title: ' 研伴：课题，跟踪！ ' })).toBe('title:研伴课题跟踪')
  })
  it('does not create a key for an empty DOI and empty title', () => {
    expect(paperKey({ ...base, doi: ' ', title: ' ' })).toBe('')
  })
  it('keeps the record with an abstract', () => {
    const full = { ...base, abstract: 'We present ReAct.' }
    expect(mergePapers([base, full])[0].abstract).toBe('We present ReAct.')
  })
})

describe('cross-source work merge (P7)', () => {
  const preprint: Paper = {
    ...base, id: '2210.03629', title: 'ReAct: Synergizing Reasoning and Acting',
    year: 2022, doi: null, url: 'https://arxiv.org/abs/2210.03629', source: 'arxiv',
  }
  const formal: Paper = {
    ...base, id: '10.1016/j.artint.2023.104009', key: '',
    title: 'ReAct: Synergizing Reasoning and Acting', abstract: 'Journal version abstract.',
    year: 2023, doi: '10.1016/j.artint.2023.104009',
    url: 'https://doi.org/10.1016/j.artint.2023.104009', source: 'crossref',
  }

  it('merges preprint and formal version by normalized title, preferring the formal DOI', () => {
    const merged = mergePapers([preprint, formal])
    expect(merged).toHaveLength(1)
    expect(merged[0].preferred_doi).toBe('10.1016/j.artint.2023.104009')
  })

  it('guardrail: same title with year gap >= 2 never merges', () => {
    const distant = { ...formal, year: 2025, doi: '10.1000/other', id: '10.1000/other' }
    const merged = mergePapers([preprint, distant])
    expect(merged).toHaveLength(2)
    expect(merged.map(p => p.preferred_doi)).not.toContain('10.1016/j.artint.2023.104009')
  })

  it('keeps a reported retraction when another source carries a longer abstract', () => {
    const reported = { ...preprint, retracted: true }
    expect(mergePapers([reported, formal])[0].retracted).toBe(true)
    expect(mergePapers([formal, reported])[0].retracted).toBe(true)
  })

  it('merges when a year is unknown (gap cannot be established)', () => {
    const undated = { ...formal, year: null }
    expect(mergePapers([preprint, undated])).toHaveLength(1)
  })

  it('does not merge same-title same-year records with conflicting formal DOIs', () => {
    const alice: Paper = { ...formal, id: '10.1/a', key: '', year: 2024, doi: '10.1/a', authors: ['Alice'], source: 'crossref' }
    const bob: Paper = { ...formal, id: '10.1/b', key: '', year: 2024, doi: '10.1/b', authors: ['Bob'], source: 'openalex' }
    expect(mergePapers([alice, bob])).toHaveLength(2)
  })

  it('still merges an arXiv preprint DOI with its formal version', () => {
    const arxivDoi: Paper = { ...preprint, doi: '10.48550/arXiv.2210.03629', year: 2022 }
    const formalSameYear: Paper = { ...formal, year: 2022 }
    const merged = mergePapers([arxivDoi, formalSameYear])
    expect(merged).toHaveLength(1)
    expect(merged[0].preferred_doi).toBe('10.1016/j.artint.2023.104009')
  })
})
