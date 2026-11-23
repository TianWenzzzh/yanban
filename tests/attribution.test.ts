import { describe, expect, it } from 'vitest'

import { cellAttribution, macroPrecision, tokensOf } from '../functions/core/attribution'
import { validateCell, UNKNOWN } from '../functions/core/matrix'

describe('R9 deterministic span-level attribution (ALCE precision adapted, paper-qa boundaries)', () => {
  it('splits numeric, latin and quantifier tokens', () => {
    expect(tokensOf('提升 61.3% 与 BFCL V4，所有指标')).toEqual(expect.arrayContaining(['61.3', 'BFCL', 'V4', '所有']))
  })
  it('reports three states per token and macro precision over filled cells', () => {
    const a = cellAttribution({ value: '61.3% success on ToolTalk', evidence: 'reaches 61.3% task success' }, 'reaches 61.3% task success on ToolTalk pilot')
    expect(a.perToken.find(t => t.token === '61.3')?.state).toBe('span')
    expect(a.perToken.find(t => t.token === 'ToolTalk')?.state).toBe('abstract-only')
    expect(a.pSpan).toBeCloseTo(1 / 2, 5)
    expect(a.rAbs).toBeCloseTo(1, 5)
    const b = cellAttribution({ value: '91 percent', evidence: 'pass rate improves' }, 'pass rate improves by 91 percent')
    expect(b.perToken.find(t => t.token === '91')?.state).toBe('abstract-only')
    expect(macroPrecision([a, b])).toBeCloseTo((1 / 2 + 0) / 2, 5)
  })
  it('numeric boundary guard rejects substring false positives', () => {
    const a = cellAttribution({ value: '12 tasks', evidence: '123 tasks were run' }, '123 tasks were run')
    expect(a.perToken.find(t => t.token === '12')?.state).toBe('missing')
  })
  it('treats a sentence-final period as punctuation, not a decimal point', () => {
    const a = cellAttribution({ value: 'Game of 24', evidence: 'the reported success rate rises by 15 points on Game of 24.' }, 'the reported success rate rises by 15 points on Game of 24.')
    expect(a.perToken.find(t => t.token === '24')?.state).toBe('span')
    const b = cellAttribution({ value: '12 tasks', evidence: '12.3 tasks were run' }, '12.3 tasks were run')
    expect(b.perToken.find(t => t.token === '12')?.state).toBe('missing')
  })
  it('does not let a thousands separator satisfy a shorter number', () => {
    const a = cellAttribution({ value: '12 tasks', evidence: '12,345 tasks were run' }, '12,345 tasks were run')
    expect(a.perToken.find(t => t.token === '12')?.state).toBe('missing')
  })
  it('matches a thousands-formatted token against its unformatted source', () => {
    const a = cellAttribution({ value: '1,234 tasks', evidence: '1234 tasks were run' }, '1234 tasks were run')
    expect(a.perToken.find(t => t.token === '1,234')?.state).toBe('span')
  })
})

describe('E1/E2 tightened cell gate (numbers and quantifiers must live in the cited span)', () => {
  const abstract = 'In this pilot, MRIF reaches 61.3% task success rate on ToolTalk; some metrics improved.'
  it('rejects a number that only exists elsewhere in the abstract', () => {
    const cell = validateCell({ answer: 'success rate 91 percent', evidence: 'MRIF reaches 61.3% task success rate' }, abstract)
    expect(cell.value).toBe(UNKNOWN)
  })
  it('rejects a quantifier the cited span does not contain', () => {
    const cell = validateCell({ answer: '所有指标提升', evidence: 'some metrics improved' }, abstract)
    expect(cell.value).toBe(UNKNOWN)
  })
  it('keeps a cell whose numbers and quantifiers are inside the span', () => {
    const cell = validateCell({ answer: '61.3% task success', evidence: 'MRIF reaches 61.3% task success rate' }, abstract)
    expect(cell.value).toBe('61.3% task success')
  })
  it('still allows latin names paraphrased from elsewhere in the abstract', () => {
    const cell = validateCell({ answer: 'ToolTalk pilot', evidence: 'MRIF reaches 61.3% task success rate' }, abstract)
    expect(cell.value).toBe('ToolTalk pilot')
  })
  it('boundary guard rejects 12 against 123', () => {
    const cell = validateCell({ answer: '12 tasks', evidence: '123 tasks were run' }, '123 tasks were run')
    expect(cell.value).toBe(UNKNOWN)
  })
})