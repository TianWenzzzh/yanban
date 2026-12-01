import { describe, expect, it, vi } from 'vitest'
import { createHandler, type CompareInput, type QuotaClaim } from '../functions/handler'
import { UNKNOWN, type ComparisonMatrix } from '../functions/core/matrix'
import { mergeCellPatch, unknownTargets } from '../functions/core/draft-resume'
import type { VerifyTarget } from '../functions/providers/glm'
import { VERIFY_PASS_ENABLED } from '../functions/config'

const REQUEST_ID = '7f2c2375-2e7e-4f0c-a43f-c30f6f3c816f'

function input(): CompareInput {
  return {
    requestId: REQUEST_ID,
    papers: [
      { id: 'p1', title: 'ReAct', abstract: 'We present ReAct.' },
      { id: 'p2', title: 'Reflexion', abstract: 'We present Reflexion.' },
    ],
    columns: [{ key: 'method', label: '方法' }, { key: 'dataset', label: '数据' }],
  } as CompareInput
}

function matrix(fill: Record<string, Partial<Record<string, string>>>): ComparisonMatrix {
  const columns = [{ key: 'method', label: '方法' }, { key: 'dataset', label: '数据' }]
  const rows = ['p1', 'p2'].map(id => ({
    id, title: id,
    cells: Object.fromEntries(columns.map(column => {
      const value = fill[id]?.[column.key]
      return [column.key, value === undefined
        ? { value: UNKNOWN, evidence: '' }
        : { value, evidence: `span ${value}` }]
    })),
  }))
  const total = rows.length * columns.length
  const filled = rows.reduce((sum, row) => sum + Object.values(row.cells).filter(c => c.value !== UNKNOWN).length, 0)
  return { columns, rows, filled, total, unknown: total - filled } as ComparisonMatrix
}

function quotaMock(second: 'claimed' | 'exhausted' | 'unavailable' = 'claimed') {
  const claims: number[] = []
  const releases: number[] = []
  let n = 0
  return {
    claims, releases,
    quota: {
      claim: async (): Promise<QuotaClaim> => {
        n += 1
        claims.push(n)
        if (n === 2 && second !== 'claimed') return { status: second, slot: null }
        return { status: 'claimed', slot: n }
      },
      release: async (_day: string, slot: number) => { releases.push(slot) },
    },
  }
}

function harness(opts: {
  first: ComparisonMatrix
  patch?: ComparisonMatrix
  verifyThrows?: boolean
  second?: 'claimed' | 'exhausted' | 'unavailable'
  enabled?: boolean
}) {
  const q = quotaMock(opts.second)
  const compare = vi.fn(async () => ({ requestId: REQUEST_ID, matrix: opts.first }))
  const verify = vi.fn(async (_input: CompareInput, _targets: VerifyTarget[]) => {
    if (opts.verifyThrows) throw new Error('upstream_timeout')
    return opts.patch ?? matrix({})
  })
  const handler = createHandler({
    compare, verify, quota: q.quota,
    verifyPassEnabled: opts.enabled,
    now: () => new Date('2026-11-14T00:00:00Z'),
  })
  const call = () => handler(new Request('https://site.example/functions/v1/app/compare', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(input()),
  }))
  return { handler, call, compare, verify, ...q }
}

const body = async (response: Response) => await response.json() as { requestId: string; matrix: ComparisonMatrix; verify: string }

describe('T12 G1 generate-verify double call', () => {
  it('pins the production flag on (standing cost authorization) while tests can inject off', () => {
    expect(VERIFY_PASS_ENABLED).toBe(true)
  })

  it('flag off: exactly one model call and one quota claim', async () => {
    const h = harness({ first: matrix({ p1: { method: 'ReAct' } }), enabled: false })
    const result = await body(await h.call())
    expect(h.compare).toHaveBeenCalledTimes(1)
    expect(h.verify).not.toHaveBeenCalled()
    expect(h.claims).toEqual([1])
    expect(result.matrix.filled).toBe(1)
    expect(result.verify).toBe('skipped')
  })

  it('flag on with unknown cells: second call fills only unknown cells and claims a second slot', async () => {
    const h = harness({
      first: matrix({ p1: { method: 'ReAct' } }),
      patch: matrix({ p1: { dataset: 'HotpotQA' }, p2: { method: 'Reflexion' } }),
    })
    const result = await body(await h.call())
    expect(h.compare).toHaveBeenCalledTimes(1)
    expect(h.verify).toHaveBeenCalledTimes(1)
    expect(h.claims).toEqual([1, 2])
    expect(h.compare.mock.calls.length + h.verify.mock.calls.length).toBe(h.claims.length)
    expect(h.releases).toEqual([])
    expect(result.matrix.rows[0].cells.method.value).toBe('ReAct')
    expect(result.matrix.rows[0].cells.dataset.value).toBe('HotpotQA')
    expect(result.matrix.rows[1].cells.method.value).toBe('Reflexion')
    expect(result.matrix.filled).toBe(3)
    expect(result.verify).toBe('attempted')
  })

  it('the verify call receives only the unknown cells as targets', async () => {
    const h = harness({ first: matrix({ p1: { method: 'ReAct' } }), patch: matrix({}) })
    await h.call()
    const targets = h.verify.mock.calls[0][1]
    expect(targets).toEqual([
      { id: 'p1', columnKeys: ['dataset'] },
      { id: 'p2', columnKeys: ['method', 'dataset'] },
    ])
  })

  it('fully filled matrix: no second call even with the flag on', async () => {
    const h = harness({ first: matrix({ p1: { method: 'ReAct', dataset: 'HotpotQA' }, p2: { method: 'Reflexion', dataset: 'HumanEval' } }) })
    const result = await body(await h.call())
    expect(h.verify).not.toHaveBeenCalled()
    expect(h.claims).toEqual([1])
    expect(result.matrix.filled).toBe(4)
  })

  it('an inconsistent unknown count cannot trigger an empty-target second call', async () => {
    const first = matrix({ p1: { method: 'ReAct', dataset: 'HotpotQA' }, p2: { method: 'Reflexion', dataset: 'HumanEval' } })
    first.unknown = 1
    const h = harness({ first })
    const result = await body(await h.call())
    expect(h.verify).not.toHaveBeenCalled()
    expect(h.claims).toEqual([1])
    expect(result.matrix).toEqual(first)
  })

  it('second quota claim exhausted: keep the first matrix, no second model call', async () => {
    const h = harness({ first: matrix({ p1: { method: 'ReAct' } }), second: 'exhausted' })
    const result = await body(await h.call())
    expect(h.verify).not.toHaveBeenCalled()
    expect(h.claims).toEqual([1, 2])
    expect(result.matrix.filled).toBe(1)
    expect(result.verify).toBe('quota-blocked')
  })

  it('second quota claim unavailable: keep the first matrix, no second model call', async () => {
    const h = harness({ first: matrix({ p1: { method: 'ReAct' } }), second: 'unavailable' })
    const result = await body(await h.call())
    expect(h.verify).not.toHaveBeenCalled()
    expect(result.matrix.filled).toBe(1)
    expect(result.verify).toBe('quota-blocked')
  })

  it('verify failure keeps the second slot and reports failed', async () => {
    const h = harness({ first: matrix({ p1: { method: 'ReAct' } }), verifyThrows: true })
    const result = await body(await h.call())
    expect(h.verify).toHaveBeenCalledTimes(1)
    expect(h.releases).toEqual([])
    expect(result.matrix.filled).toBe(1)
    expect(result.verify).toBe('failed')
  })

  it('the chain never exceeds two model calls', async () => {
    const h = harness({ first: matrix({}), patch: matrix({}) })
    await h.call()
    expect(h.compare.mock.calls.length + h.verify.mock.calls.length).toBeLessThanOrEqual(2)
  })

  it('a verify patch can never overwrite an already verified cell', async () => {
    const h = harness({
      first: matrix({ p1: { method: 'ReAct' } }),
      patch: matrix({ p1: { method: 'Fabricated' } }),
    })
    const result = await body(await h.call())
    expect(result.matrix.rows[0].cells.method.value).toBe('ReAct')
  })
})

describe('T12 bounded transient retry', () => {
  function retryHarness(compare: (input: CompareInput) => Promise<unknown>, second: 'claimed' | 'exhausted' | 'unavailable' = 'claimed') {
    const q = quotaMock(second)
    const verify = vi.fn(async () => matrix({}))
    const handler = createHandler({
      compare, verify, quota: q.quota, verifyPassEnabled: true,
      now: () => new Date('2026-11-14T00:00:00Z'),
    })
    const call = () => handler(new Request('https://site.example/functions/v1/app/compare', {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(input()),
    }))
    return { call, verify, ...q }
  }

  it('retries a timeout once, claims each attempt, and skips verify after the retry succeeds', async () => {
    const compare = vi.fn()
      .mockRejectedValueOnce(new Error('upstream_timeout'))
      .mockResolvedValueOnce({ requestId: REQUEST_ID, matrix: matrix({ p1: { method: 'ReAct' } }) })
    const h = retryHarness(compare)
    const response = await h.call()
    expect(response.status).toBe(200)
    expect(compare).toHaveBeenCalledTimes(2)
    expect(h.claims).toEqual([1, 2])
    expect(h.releases).toEqual([])
    expect(h.verify).not.toHaveBeenCalled()
    expect(compare.mock.calls.length + h.verify.mock.calls.length).toBeLessThanOrEqual(2)
  })

  it.each([
    ['upstream_timeout', 504],
    ['upstream_rate_limited', 503],
  ] as const)('releases both slots and returns %s after two attempts without a third call', async (code, status) => {
    const compare = vi.fn().mockRejectedValue(new Error(code))
    const h = retryHarness(compare)
    const response = await h.call()
    expect(response.status).toBe(status)
    expect(await response.json()).toEqual({ error: code })
    expect(compare).toHaveBeenCalledTimes(2)
    expect(h.claims).toEqual([1, 2])
    expect(h.releases).toEqual([])
    expect(h.verify).not.toHaveBeenCalled()
  })

  it('does not retry a permanent provider failure', async () => {
    const compare = vi.fn().mockRejectedValue(new Error('service_not_configured'))
    const h = retryHarness(compare)
    const response = await h.call()
    expect(response.status).toBe(503)
    expect(compare).toHaveBeenCalledTimes(1)
    expect(h.claims).toEqual([1])
    expect(h.releases).toEqual([])
  })

  it.each([
    ['exhausted', 429, 'quota_exhausted'],
    ['unavailable', 503, 'quota_unavailable'],
  ] as const)('stops before the retry model call when its slot is %s', async (second, status, error) => {
    const compare = vi.fn().mockRejectedValue(new Error('upstream_rate_limited'))
    const h = retryHarness(compare, second)
    const response = await h.call()
    expect(response.status).toBe(status)
    expect(await response.json()).toEqual({ error })
    expect(compare).toHaveBeenCalledTimes(1)
    expect(h.claims).toEqual([1, 2])
    expect(h.releases).toEqual([])
  })

  it('fails closed when the retry quota claim throws', async () => {
    const compare = vi.fn().mockRejectedValue(new Error('upstream_rate_limited'))
    const q = quotaMock()
    q.quota.claim = vi.fn()
      .mockResolvedValueOnce({ status: 'claimed', slot: 1 })
      .mockRejectedValueOnce(new Error('database unavailable'))
    const handler = createHandler({
      compare, quota: q.quota, now: () => new Date('2026-11-14T00:00:00Z'),
    })
    const response = await handler(new Request('https://site.example/functions/v1/app/compare', {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(input()),
    }))
    expect(response.status).toBe(503)
    expect(await response.json()).toEqual({ error: 'quota_unavailable' })
    expect(compare).toHaveBeenCalledTimes(1)
    expect(q.releases).toEqual([])
  })
})

describe('T12 pure helpers', () => {
  it('unknownTargets lists exactly the unknown cells per paper', () => {
    expect(unknownTargets(matrix({ p1: { method: 'ReAct' } }))).toEqual([
      { id: 'p1', columnKeys: ['dataset'] },
      { id: 'p2', columnKeys: ['method', 'dataset'] },
    ])
    expect(unknownTargets(matrix({ p1: { method: 'a', dataset: 'b' }, p2: { method: 'c', dataset: 'd' } }))).toEqual([])
  })

  it('mergeCellPatch keeps non-targeted columns and verified cells', () => {
    const previous = matrix({ p1: { method: 'ReAct' } })
    const patch = { columns: [{ key: 'dataset', label: '数据' }], rows: [{ id: 'p1', title: 'p1', cells: { dataset: { value: 'HotpotQA', evidence: 'span' } } }], filled: 1, total: 1, unknown: 0 } as ComparisonMatrix
    const merged = mergeCellPatch(previous, patch)
    expect(merged.columns).toEqual(previous.columns)
    expect(merged.rows[0].cells.method.value).toBe('ReAct')
    expect(merged.rows[0].cells.dataset.value).toBe('HotpotQA')
    expect(merged.filled).toBe(2)
    expect(merged.total).toBe(4)
  })

  it('negative control: a blind overwrite would lose the verified cell', () => {
    const previous = matrix({ p1: { method: 'ReAct' } })
    const patch = matrix({ p1: { method: 'Fabricated' } })
    expect(mergeCellPatch(previous, patch).rows[0].cells.method.value).toBe('ReAct')
    expect(patch.rows[0].cells.method.value).toBe('Fabricated')
  })
})