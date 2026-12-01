import { describe, expect, it } from 'vitest'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import EvidenceDrawer from '../src/components/EvidenceDrawer'
import { parseOpenAlex, parseCrossref } from '../functions/providers/parsers'
import {
  chineseNumeralTokens, percentTokens, negativeTokens, versionTokens, extendedGuardHas,
} from '../functions/core/attribution'
import { evidenceStrength } from '../functions/core/evidence-strength'

const openAlex = (extra: Record<string, unknown>) => ({
  results: [{
    id: 'https://openalex.org/W1', title: 'A study', display_name: 'A study',
    publication_year: 2024, authorships: [], abstract_inverted_index: { We: [0], report: [1] },
    primary_location: { landing_page_url: 'https://example.org/1' }, ...extra,
  }],
})

describe('T15 B1 retraction flag', () => {
  it('reads is_retracted=true from OpenAlex', () => {
    expect(parseOpenAlex(openAlex({ is_retracted: true }))[0].retracted).toBe(true)
  })

  it('leaves retracted undefined when OpenAlex says false or omits it', () => {
    expect(parseOpenAlex(openAlex({ is_retracted: false }))[0].retracted).toBeUndefined()
    expect(parseOpenAlex(openAlex({}))[0].retracted).toBeUndefined()
  })

  it('Crossref has no retraction field, so it stays unverified (undefined), never false-as-verified', () => {
    const payload = { message: { items: [{ DOI: '10.1/x', title: ['T'], author: [], issued: { 'date-parts': [[2024]] }, URL: 'https://example.org/x', type: 'journal-article' }] } }
    expect(parseCrossref(payload)[0].retracted).toBeUndefined()
  })
})

describe('T15 B2 extended boundary guards', () => {
  it('extracts Chinese numerals, percents, negatives and versions', () => {
    expect(chineseNumeralTokens('提升了百分之十五')).toEqual(['百分之十五'])
    expect(percentTokens('accuracy 91% and 12 percent')).toEqual(['91%', '12 percent'])
    expect(negativeTokens('drop of -5.2 points')).toEqual(['-5.2'])
    expect(negativeTokens('papers (2023-2026) and drop of -5.2 points')).toEqual(['-5.2'])
    expect(versionTokens('using v1.2 and version 2.0')).toEqual(['v1.2', '2.0'])
  })

  it('does not treat ordinary Chinese words as numeric claims', () => {
    expect(chineseNumeralTokens('一种进一步统一的方法')).toEqual([])
    expect(chineseNumeralTokens('进一步提升百分之十五')).toEqual(['百分之十五'])
  })

  it('requires version context instead of classifying percentages or bare decimals as versions', () => {
    expect(versionTokens('accuracy 61.3% and 91 percent, mean 2.0')).toEqual([])
    expect(versionTokens('version 61.3% and version 91 percent')).toEqual([])
    expect(versionTokens('版本 2.0')).toEqual(['2.0'])
    expect(versionTokens('using V1.2 and version 3.1')).toEqual(['V1.2', '3.1'])
  })

  it('recognizes Unicode minus as the same signed value', () => {
    expect(negativeTokens('changes by −5.2 points')).toEqual(['−5.2'])
    expect(extendedGuardHas('changes by −5.2 points', '-5.2', 'negative')).toBe(true)
  })

  it('Chinese numeral must appear verbatim in the span', () => {
    expect(extendedGuardHas('提升了百分之十五', '百分之十五', 'chinese')).toBe(true)
    expect(extendedGuardHas('提升了百分之五', '百分之十五', 'chinese')).toBe(false)
  })

  it('percent forms are equivalent across % / percent / 百分之', () => {
    expect(extendedGuardHas('accuracy 91 percent', '91%', 'percent')).toBe(true)
    expect(extendedGuardHas('accuracy 91%', '91 percent', 'percent')).toBe(true)
    expect(extendedGuardHas('accuracy 92%', '91%', 'percent')).toBe(false)
  })

  it('negative sign is part of the value: 5 does not satisfy -5', () => {
    expect(extendedGuardHas('a drop of -5 points', '-5', 'negative')).toBe(true)
    expect(extendedGuardHas('a drop of 5 points', '-5', 'negative')).toBe(false)
    expect(extendedGuardHas('a drop of -55 points', '-5', 'negative')).toBe(false)
  })

  it('version token v1.2 is not satisfied by a bare 1.2', () => {
    expect(extendedGuardHas('we use v1.2', 'v1.2', 'version')).toBe(true)
    expect(extendedGuardHas('we use 1.2', 'v1.2', 'version')).toBe(false)
    expect(extendedGuardHas('we use v1.20', 'v1.2', 'version')).toBe(false)
  })

  it('version matching keeps searching after an invalid case-normalized candidate', () => {
    expect(extendedGuardHas('V1.20 is unsupported; V1.2 is used', 'v1.2', 'version')).toBe(true)
    expect(extendedGuardHas('V1.20 is unsupported', 'v1.2', 'version')).toBe(false)
  })

  it('negative control: dropping the sign/version discipline would let the wrong span pass', () => {
    expect(extendedGuardHas('a drop of 5 points', '-5', 'negative')).toBe(false)
    expect(extendedGuardHas('we use 1.2', 'v1.2', 'version')).toBe(false)
  })

  it('surfaces extended boundary tokens in the production evidence drawer', () => {
    const evidence = '提升了百分之十五，accuracy 91 percent，drop -5.2 points，version v1.2'
    const html = renderToStaticMarkup(createElement(EvidenceDrawer, {
      paper: {
        key: 'sample:1', id: '1', title: 'Boundary study', abstract: evidence, authors: ['A. B.'],
        year: 2024, doi: null, url: 'https://example.org/1', source: 'sample',
        status: 'unread', exclusionReason: '',
      },
      columnLabel: '方法',
      cell: { value: '提升了百分之十五，准确率 91%，变化 -5.2，版本 v1.2', evidence },
      onClose() {},
    }))
    expect(html).toContain('扩展边界核对')
    expect(html).toContain('data-kind="chinese"')
    expect(html).toContain('data-kind="percent"')
    expect(html).toContain('data-kind="negative"')
    expect(html).toContain('data-kind="version"')
    expect(html).toMatch(/data-kind="chinese"[^>]*>[\s\S]*?百分之十五/)
    expect(html).toMatch(/data-kind="percent"[^>]*>[\s\S]*?91%/)
    expect(html).toMatch(/data-kind="negative"[^>]*>[\s\S]*?-5\.2/)
    expect(html).toMatch(/data-kind="version"[^>]*>[\s\S]*?v1\.2/)
    expect(html).toContain('仅供核对，不改变矩阵判定')
  })

  it('labels abstract-only and missing extended tokens distinctly in the production drawer', () => {
    const html = renderToStaticMarkup(createElement(EvidenceDrawer, {
      paper: {
        key: 'sample:1', id: '1', title: 'Boundary states', abstract: 'accuracy 91 percent; version v1.2', authors: ['A. B.'],
        year: 2024, doi: null, url: 'https://example.org/1', source: 'sample',
        status: 'unread', exclusionReason: '',
      },
      columnLabel: '指标',
      cell: { value: '91%，-5，v1.2', evidence: 'version v1.2' },
      onClose() {},
    }))
    expect(html).toMatch(/<li(?=[^>]*data-state="abstract-only")(?=[^>]*data-kind="percent")[^>]*><span[^>]*>91%<\/span><span[^>]*>[^<]*仅摘要他句<\/span><\/li>/)
    expect(html).toMatch(/<li(?=[^>]*data-state="missing")(?=[^>]*data-kind="negative")[^>]*><span[^>]*>-5<\/span><span[^>]*>[^<]*原文未出现<\/span><\/li>/)
    expect(html).toMatch(/<li(?=[^>]*data-state="span")(?=[^>]*data-kind="version")[^>]*><span[^>]*>v1\.2<\/span><span[^>]*>[^<]*在所引原文内<\/span><\/li>/)
  })
})

describe('T15 B3 evidence strength grading', () => {
  it('grades randomized controlled trial as high', () => {
    expect(evidenceStrength('a randomized controlled trial of 400 adults').grade).toBe('high')
    expect(evidenceStrength('an RCT across three sites').grade).toBe('high')
  })

  it('grades cohort / controlled trial as moderate', () => {
    expect(evidenceStrength('a prospective cohort of nurses').grade).toBe('moderate')
    expect(evidenceStrength('a controlled trial without randomization').grade).toBe('moderate')
  })

  it('grades case report and pilot as low', () => {
    expect(evidenceStrength('a case report of one patient').grade).toBe('low')
    expect(evidenceStrength('a pilot feasibility study').grade).toBe('low')
  })

  it('flags preprint as unreviewed', () => {
    expect(evidenceStrength('a preprint posted last month').grade).toBe('unreviewed')
  })

  it('falls back to unstated when no design word is present (never invents a grade)', () => {
    const result = evidenceStrength('we observe higher accuracy on the benchmark')
    expect(result.grade).toBe('unstated')
    expect(result.label).toContain('未声明设计')
  })

  it('negative control: a bare benchmark sentence must not be graded high', () => {
    expect(evidenceStrength('we observe higher accuracy on the benchmark').grade).not.toBe('high')
  })
})