import { describe, expect, it } from 'vitest'
import { translateQuery } from '../functions/core/lexicon'
import { bm25Rank, rankBilingual, relevanceScore, tokens } from '../functions/core/rank'
import { searchAll } from '../functions/providers/search'

const CN_QUERY = '比较推理型与工具调用型agent的方法差异'

describe('CJK query understanding', () => {
  it('maps domain terms to an English route and reports unmapped CJK', () => {
    const plan = translateQuery(CN_QUERY)
    expect(plan.english).toContain('reasoning')
    expect(plan.english).toContain('tool calling')
    expect(plan.english).toContain('agent')
    expect(plan.mapped.some(([cn]) => cn === '推理')).toBe(true)
    expect(plan.mapped.some(([cn]) => cn === '工具调用')).toBe(true)
    expect(Array.isArray(plan.unmapped)).toBe(true)
  })

  it('leaves pure English queries untouched (regression guard)', () => {
    const plan = translateQuery('reasoning agents and tool use')
    expect(plan.english).toBe('')
    expect(plan.mapped).toEqual([])
  })

  it('tokenizes CJK runs into bigrams so lexical scoring can see them', () => {
    const t = tokens('推理型智能体')
    expect(t).toContain('推理')
    expect(t).toContain('智能')
    expect(t).not.toContain('推理型智能体')
  })

  it('ranks a topically relevant Chinese paper above an unrelated one', () => {
    const relevant = { title: '推理型智能体与工具调用智能体的方法比较', abstract: '本文比较推理型与工具调用型智能体的方法差异。', authors: [], year: 2024 }
    const junk = { title: '复合材料成型方法比较与优化选择', abstract: '讨论复合材料成型工艺。', authors: [], year: 2026 }
    const ranked = bm25Rank([junk, relevant], CN_QUERY)
    expect(ranked[0].title).toBe(relevant.title)
    expect(relevanceScore(relevant, CN_QUERY)).toBeGreaterThan(relevanceScore(junk, CN_QUERY))
  })

  it('bilingual rerank puts English domain hits above CJK-bigram noise', () => {
    const plan = translateQuery(CN_QUERY)
    const english = { title: 'SFT or RL for Tool-Calling Agents? A Controlled Study', abstract: 'We compare reasoning and tool calling agents across datasets.', authors: [], year: 2026 }
    const junk = { title: '煤质热值检测方法的比较与选择', abstract: '讨论煤质热值检测方法的比较与选择差异。', authors: [], year: 2026 }
    const ranked = rankBilingual([junk, english], plan, CN_QUERY)
    expect(ranked[0].title).toBe(english.title)
  })

  it('routes the English plan to OpenAlex instead of the raw Chinese sentence', async () => {
    const urls: string[] = []
    const fetchImpl = (async (input: RequestInfo | URL) => {
      urls.push(String(input))
      return new Response(JSON.stringify({ results: [] }), { status: 200 })
    }) as typeof fetch
    await searchAll(CN_QUERY, { fetch: fetchImpl })
    const openalex = urls.filter(u => u.includes('api.openalex.org'))
    expect(openalex.length).toBeGreaterThan(0)
    expect(openalex.some(u => decodeURIComponent(u).includes('reasoning'))).toBe(true)
    expect(openalex.every(u => !decodeURIComponent(u).includes('比较推理型'))).toBe(true)
  })
})