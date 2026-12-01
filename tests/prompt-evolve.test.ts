import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import {
  assertNoGoldsetLeakage, goldsetProtectedTokens, selectEvolveWinner,
  type EvolveResult, type EvolveVariant,
} from '../functions/core/prompt-evolve'

const GOLDSET = [
  {
    query: 'reasoning agents and tool use',
    papers: [
      { id: 'g1', title: 'ReAct', abstract: 'We interleave reasoning and acting; the success rate rises by 15 points on HotpotQA.' },
      { id: 'g2', title: 'Reflexion', abstract: 'Agents store verbal reflections and retry; the pass rate reaches 91 percent.' },
    ],
  },
]

const cleanVariants: EvolveVariant[] = [
  { id: 'base', extra: 'answer 用摘要中出现的原词组织，避免改述。' },
  { id: 'cite-first', extra: '先逐字摘录 evidence，再基于 evidence 写 answer。' },
]

function result(id: string, macroPrecision: number, fillRate: number): EvolveResult {
  return { id, filled: Math.round(fillRate * 8), total: 8, fillRate, macroPrecision }
}

describe('T14 G7 offline RSI-lite: winner selection never trades honesty for fill', () => {
  it('scores variant evidence against the abstract only, never the title', () => {
    const source = readFileSync(new URL('../dev/prompt-evolve.mjs', import.meta.url), 'utf8')
    expect(source).toContain('cellAttribution(cell, paper.abstract)')
    expect(source).not.toContain('${paper.title}\\n${paper.abstract}')
  })

  it('keeps base when every higher-fill variant lowers macroPrecision', () => {
    const results = [result('base', 1.0, 0.5), result('greedy', 0.6, 0.9)]
    expect(selectEvolveWinner(results).id).toBe('base')
  })

  it('among honesty-preserving variants picks the highest fill rate', () => {
    const results = [result('base', 1.0, 0.5), result('cite-first', 1.0, 0.75), result('short', 1.0, 0.6)]
    expect(selectEvolveWinner(results).id).toBe('cite-first')
  })

  it('negative control: a variant that lowers macroPrecision can never win even at fill=1', () => {
    const results = [result('base', 0.9, 0.4), result('leaky-greedy', 0.89, 1.0)]
    expect(selectEvolveWinner(results).id).toBe('base')
  })
})

describe('T14 G7 leakage guard: the eval set must not leak into the prompt', () => {
  it('derives protected tokens from titles, numeric claims and benchmark names', () => {
    const tokens = goldsetProtectedTokens(GOLDSET)
    expect(tokens).toContain('ReAct')
    expect(tokens).toContain('Reflexion')
    expect(tokens.some(t => /15\s*points/i.test(t))).toBe(true)
    expect(tokens.some(t => /91\s*percent/i.test(t))).toBe(true)
    expect(tokens).toContain('HotpotQA')
  })

  it('accepts clean variants', () => {
    expect(() => assertNoGoldsetLeakage(cleanVariants, GOLDSET)).not.toThrow()
  })

  it('negative control: a planted title leak makes the guard throw', () => {
    const leaked: EvolveVariant[] = [...cleanVariants, { id: 'leak', extra: '对于 ReAct 这篇，直接给出其结论。' }]
    expect(() => assertNoGoldsetLeakage(leaked, GOLDSET)).toThrow(/leak/i)
  })

  it('negative control: a planted numeric-claim leak makes the guard throw', () => {
    const leaked: EvolveVariant[] = [...cleanVariants, { id: 'leak-num', extra: 'success rate rises by 15 points 是已知答案。' }]
    expect(() => assertNoGoldsetLeakage(leaked, GOLDSET)).toThrow(/leak/i)
  })

  it('negative control: a planted benchmark-name leak makes the guard throw', () => {
    const leaked: EvolveVariant[] = [...cleanVariants, { id: 'leak-bench', extra: '在 HotpotQA 上表现如何？' }]
    expect(() => assertNoGoldsetLeakage(leaked, GOLDSET)).toThrow(/leak/i)
  })
})