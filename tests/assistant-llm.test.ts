import { describe, expect, test } from 'vitest'
import { runAssistantLlm } from '../src/lib/assistant-llm.ts'
import type { ByoConfig } from '../src/lib/byo-api.ts'
import type { ComparisonMatrix } from '../functions/core/matrix.ts'
import type { Paper } from '../functions/core/paper.ts'

const paper = (id: string, title: string, abstract: string): Paper => ({
  key: `doi:10.x/${id}`, id, title, abstract, authors: [], year: 2024,
  doi: `10.x/${id}`, url: `https://doi.org/10.x/${id}`, source: 'crossref',
  status: 'unread', exclusionReason: '',
})
const p1 = paper('p1', 'Paper one', 'We use Method A on 1000 samples. The limitation is small sample size.')
const p2 = paper('p2', 'Paper two', 'Method B is evaluated on two datasets.')

const matrix: ComparisonMatrix = {
  columns: [{ key: 'method', label: '方法' }, { key: 'limitation', label: '局限' }],
  rows: [
    { id: 'p1', title: 'Paper one', cells: { method: { value: 'Method A', evidence: 'We use Method A' }, limitation: { value: 'small sample size', evidence: 'The limitation is small sample size' } } },
    { id: 'p2', title: 'Paper two', cells: { method: { value: 'Method B', evidence: 'Method B is evaluated' }, limitation: { value: '未知', evidence: '' } } },
  ],
  filled: 3, total: 4, unknown: 1,
}
const input = { topic: 'reasoning agents', papers: [p1, p2], matrix }
const config: ByoConfig = { provider: 'bailian', model: 'glm-5.2-fast-preview', apiKey: 'test-key' }

const llmResponse = (obj: unknown) => new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify(obj) } }] }), { status: 200, headers: { 'content-type': 'application/json' } })

describe('assistant LLM orchestration validates every model claim through the cores', () => {
  test('without a BYO key it falls back to the deterministic offline draft', async () => {
    const result = await runAssistantLlm(input, null)
    expect(result.mode).toBe('offline')
    expect(result.directions.length).toBeGreaterThan(0)
    expect(result.notices.join(' ')).toMatch(/离线/)
  })

  test('a valid model payload yields validated directions, ordered knowledge and a topic graph', async () => {
    const fetchImpl = async () => llmResponse({
      directions: [{ id: 'd1', title: '扩大样本', gap: '小样本', support: [{ paperId: 'p1', span: 'The limitation is small sample size' }] }],
      knowledge: [{ id: 'b', domain: '实验设计', prereq: ['a'] }, { id: 'a', domain: '统计基础', prereq: [] }],
      topics: [{ from: 'p1', to: 'p2', kind: '递进' }],
    })
    const result = await runAssistantLlm(input, config, fetchImpl as typeof fetch)
    expect(result.mode).toBe('byo')
    expect(result.directions[0].status).toBe('evidence')
    expect(result.knowledge.map(k => k.id)).toEqual(['a', 'b'])
    expect(result.topics).toHaveLength(1)
  })

  test('a model direction with a fabricated span is demoted to speculation', async () => {
    const fetchImpl = async () => llmResponse({
      directions: [{ id: 'd1', title: 'x', gap: 'y', support: [{ paperId: 'p1', span: 'not in any abstract' }] }],
      knowledge: [], topics: [],
    })
    const result = await runAssistantLlm(input, config, fetchImpl as typeof fetch)
    expect(result.directions[0].status).toBe('speculation')
    expect(result.directions[0].support).toEqual([])
  })

  test('a cyclic knowledge graph is rejected gracefully with a notice, not a crash', async () => {
    const fetchImpl = async () => llmResponse({
      directions: [], knowledge: [{ id: 'a', domain: 'A', prereq: ['b'] }, { id: 'b', domain: 'B', prereq: ['a'] }], topics: [],
    })
    const result = await runAssistantLlm(input, config, fetchImpl as typeof fetch)
    expect(result.knowledge).toEqual([])
    expect(result.notices.join(' ')).toMatch(/环|cycle/i)
  })

  test('malformed model JSON degrades to the offline draft with a notice', async () => {
    const fetchImpl = async () => new Response(JSON.stringify({ choices: [{ message: { content: 'not json' } }] }), { status: 200 })
    const result = await runAssistantLlm(input, config, fetchImpl as typeof fetch)
    expect(result.notices.length).toBeGreaterThan(0)
    expect(result.directions.length).toBeGreaterThan(0)
  })

  test('null survey/directions entries are rejected as malformed, not thrown', async () => {
    const fetchImpl = async () => llmResponse({ survey: [null], directions: [null], knowledge: [], topics: [] })
    const result = await runAssistantLlm(input, config, fetchImpl as typeof fetch)
    expect(result.survey).toEqual([])
    expect(result.directions).toEqual([])
    expect(result.notices.join(' ')).toMatch(/综述.*畸形|研究方向.*畸形/)
  })

  test('null knowledge/topics arrays get a missing-shape notice, not silence', async () => {
    const fetchImpl = async () => llmResponse({ survey: [], directions: [], knowledge: null, topics: null })
    const result = await runAssistantLlm(input, config, fetchImpl as typeof fetch)
    expect(result.knowledge).toEqual([])
    expect(result.topics).toEqual([])
    expect(result.notices.join(' ')).toMatch(/知识路径.*不是数组/)
    expect(result.notices.join(' ')).toMatch(/课题递进图.*不是数组/)
  })

  test('null knowledge/topics entries are malformed shape, not misreported as cycles', async () => {
    const fetchImpl = async () => llmResponse({ survey: [], directions: [], knowledge: [null], topics: [null] })
    const result = await runAssistantLlm(input, config, fetchImpl as typeof fetch)
    expect(result.knowledge).toEqual([])
    expect(result.topics).toEqual([])
    expect(result.notices.join(' ')).toMatch(/知识路径.*畸形/)
    expect(result.notices.join(' ')).toMatch(/课题递进图.*畸形/)
    expect(result.notices.join(' ')).not.toMatch(/环/)
  })

  test('legal empty arrays produce no malformed notices', async () => {
    const fetchImpl = async () => llmResponse({ survey: [], directions: [], knowledge: [], topics: [] })
    const result = await runAssistantLlm(input, config, fetchImpl as typeof fetch)
    expect(result.mode).toBe('byo')
    expect(result.notices).toEqual([])
  })
})