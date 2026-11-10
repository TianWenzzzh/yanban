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
