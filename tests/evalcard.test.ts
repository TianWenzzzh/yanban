import { describe, expect, it } from 'vitest'
import { buildEvalCard, isRetractedOrUpdated } from '../functions/core/evalcard'
import type { Paper } from '../functions/core/paper'

const bare: Paper = {
  key: 'doi:10.1/x', id: '10.1/x', title: 'A study', abstract: 'We did a thing.',
  authors: [], year: 2024, doi: '10.1/x', url: 'https://example.org', source: 'sample',
  status: 'unread', exclusionReason: '',
}

describe('evaluation card', () => {
  it('shows unknown rather than invented values for a bare paper', () => {
    const card = buildEvalCard(bare)
    const unknown = card.filter(d => d.value === '未知')
    expect(unknown.length).toBeGreaterThanOrEqual(6)
    expect(card.every(d => d.value !== '' && d.value !== '0')).toBe(true)
    const journal = card.find(d => d.key === 'journal-metrics')
    expect(journal?.value).toBe('未知')
    expect(journal?.note).toContain('中科院')
    expect(journal?.note).toContain('30.74')
  })

  it('labels provenance and confidence per dimension', () => {
    const rich: Paper = {
      ...bare, source: 'openalex', citedBy: 42, fwci: 1.83, percentile: 0.91,
      venue: 'Nature Machine Intelligence', issn: '2522-5839', type: 'article', oa: true,
      citesByYear: [{ year: 2024, count: 10 }, { year: 2025, count: 32 }],
      designs: ['randomized controlled trial'],
    }
    const card = buildEvalCard(rich)
    const fwci = card.find(d => d.key === 'fwci')
    expect(fwci?.value).toContain('1.83')
    expect(fwci?.provenance).toBe('openalex')
    expect(fwci?.confidence).toBe('official')
    expect(fwci?.note).toContain('夜更')
    const cited = card.find(d => d.key === 'cited-by')
    expect(cited?.value).toContain('OpenAlex')
    const design = card.find(d => d.key === 'design')
    expect(design?.value).toContain('randomized')
  })

  it('marks unverified retraction status distinctly from clean', () => {
    const card = buildEvalCard(bare)
    const retr = card.find(d => d.key === 'retraction')
    expect(retr?.value).toContain('未验证')
    expect(retr?.confidence).toBe('unverified')
    const clean = buildEvalCard({ ...bare, retracted: false })
    expect(clean.find(d => d.key === 'retraction')?.value).toContain('未撤稿')
  })

  it('takes the conservative grade when source design and span grade disagree', () => {
    const card = buildEvalCard({ ...bare, designs: ['randomized controlled trial'] }, 'low')
    const design = card.find(d => d.key === 'design')
    expect(design?.value).toContain('low')
    expect(design?.note).toContain('双源')
  })

  it('gates comparison on retraction OR retraction notice', () => {
    expect(isRetractedOrUpdated(bare)).toBe(false)
    expect(isRetractedOrUpdated({ ...bare, retracted: true })).toBe(true)
    expect(isRetractedOrUpdated({ ...bare, retractionNotice: '10.1/notice' })).toBe(true)
  })
})