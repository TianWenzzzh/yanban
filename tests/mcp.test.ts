import { describe, expect, it } from 'vitest'
import { createHandler } from '../functions/handler'

function handler() {
  return createHandler({
    search: async (query: string) => ({
      papers: [{ key: 'doi:1', id: '1', title: `P:${query}`, abstract: 'a', authors: [], year: 2026, doi: '10.1/1', url: 'https://x.test', source: 'crossref', status: 'unread', exclusionReason: '', citedBy: 5 }],
      failedSources: [], failureDetails: [],
    }),
    compare: async () => ({}),
    quota: { claim: async () => ({ status: 'claimed', slot: 1 }), remaining: async () => null },
  } as never)
}

async function rpc(method: string, params?: Record<string, unknown>, id: number | null = 1) {
  const res = await handler()(new Request('http://local/mcp', { method: 'POST', body: JSON.stringify({ jsonrpc: '2.0', id, method, params }) }))
  return { status: res.status, body: await res.json() }
}

async function rawRpc(payload: string) {
  const res = await handler()(new Request('http://local/mcp', { method: 'POST', body: payload }))
  return { status: res.status, body: await res.json() }
}

describe('B5 MCP read-only get_paper', () => {
  it('tools/list exposes get_paper alongside search_papers', async () => {
    const { body } = await rpc('tools/list')
    expect(body.result.tools.map((tool: { name: string }) => tool.name)).toEqual(['search_papers', 'get_paper'])
  })

  it('get_paper returns the matched paper abstract-level evidence by key', async () => {
    const { body } = await rpc('tools/call', { name: 'get_paper', arguments: { query: 'RSI', key: 'doi:1' } })
    expect(body.result.isError).toBe(false)
    const payload = JSON.parse(body.result.content[0].text)
    expect(payload).toMatchObject({ key: 'doi:1', title: 'P:RSI', abstract: 'a', doi: '10.1/1', citedBy: 5 })
  })

  it('get_paper reports not-found honestly instead of fabricating', async () => {
    const { body } = await rpc('tools/call', { name: 'get_paper', arguments: { query: 'RSI', key: 'doi:missing' } })
    expect(body.result.isError).toBe(true)
    expect(body.result.content[0].text).toContain('未找到')
  })

  it('get_paper rejects missing key and over-long query', async () => {
    const noKey = await rpc('tools/call', { name: 'get_paper', arguments: { query: 'RSI' } })
    expect(noKey.body.error.code).toBe(-32602)
    const longQuery = await rpc('tools/call', { name: 'get_paper', arguments: { query: 'x'.repeat(121), key: 'doi:1' } })
    expect(longQuery.body.error.code).toBe(-32602)
  })
})

describe('MCP endpoint', () => {
  it('initialize returns protocol + serverInfo', async () => {
    const { body } = await rpc('initialize')
    expect(body.result.protocolVersion).toBe('2024-11-05')
    expect(body.result.serverInfo.name).toBe('yanban-studyhack')
  })
  it('tools/list exposes search_papers', async () => {
    const { body } = await rpc('tools/list')
    expect(body.result.tools[0].name).toBe('search_papers')
  })
  it('tools/call search_papers returns papers text content', async () => {
    const { body } = await rpc('tools/call', { name: 'search_papers', arguments: { query: 'RSI' } })
    const text = body.result.content[0].text
    expect(text).toContain('P:RSI')
    expect(text).toContain('"citedBy":5')
  })
  it('reports all-source failure as an MCP tool error instead of confirmed-empty success', async () => {
    const endpoint = createHandler({
      search: async () => ({
        papers: [], failedSources: ['crossref', 'openalex', 'arxiv'],
        failureDetails: ['crossref', 'openalex', 'arxiv'].map(source => ({ source, reason: 'upstream_timeout' })),
      }),
      compare: async () => ({}),
      quota: { claim: async () => ({ status: 'claimed', slot: 1 }), remaining: async () => null },
    } as never)
    const response = await endpoint(new Request('http://local/mcp', {
      method: 'POST', body: JSON.stringify({ jsonrpc: '2.0', id: 7, method: 'tools/call', params: { name: 'search_papers', arguments: { query: 'RSI' } } }),
    }))
    const body = await response.json()
    expect(body.result.isError).toBe(true)
    expect(JSON.parse(body.result.content[0].text)).toMatchObject({
      status: 'unavailable', data_integrity: 'invalid', unavailable_reason: 'upstream_timeout',
      papers: [], missing_sources: ['crossref', 'openalex', 'arxiv'],
    })
  })
  it('rejects unknown tool and unknown method', async () => {
    const bad = await rpc('tools/call', { name: 'nope', arguments: {} })
    expect(bad.body.error.code).toBe(-32602)
    const unknown = await rpc('bogus/method')
    expect(unknown.body.error.code).toBe(-32601)
  })
  it('rejects non-POST', async () => {
    const res = await handler()(new Request('http://local/mcp', { method: 'GET' }))
    expect(res.status).toBe(200)
    const body = await res.json()
    expect(body.error.code).toBe(-32600)
  })
  it('rate limits MCP requests with a JSON-RPC error preserving the request id', async () => {
    const limited = createHandler({
      search: async () => ({ papers: [], failedSources: [], failureDetails: [] }),
      compare: async () => ({}),
      quota: { claim: async () => ({ status: 'claimed', slot: 1 }), remaining: async () => null },
      rateLimitRpm: 1,
    } as never)
    const send = () => limited(new Request('http://local/mcp', {
      method: 'POST', body: JSON.stringify({ jsonrpc: '2.0', id: 'limited-request', method: 'ping' }),
    }))
    expect((await send()).status).toBe(200)
    const res = await send()
    expect(res.status).toBe(429)
    expect(await res.json()).toEqual({
      jsonrpc: '2.0', id: 'limited-request', error: { code: -32000, message: 'rate_limited' },
    })
  })
  it('rate limits MCP notifications without adding a JSON-RPC response body', async () => {
    const limited = createHandler({
      search: async () => ({ papers: [], failedSources: [], failureDetails: [] }),
      compare: async () => ({}),
      quota: { claim: async () => ({ status: 'claimed', slot: 1 }), remaining: async () => null },
      rateLimitRpm: 1,
    } as never)
    const send = () => limited(new Request('http://local/mcp', {
      method: 'POST', body: JSON.stringify({ jsonrpc: '2.0', method: 'notifications/initialized' }),
    }))
    expect((await send()).status).toBe(202)
    const res = await send()
    expect(res.status).toBe(202)
    expect(await res.text()).toBe('')
  })
  it('rejects non-object JSON without throwing', async () => {
    const res = await handler()(new Request('http://local/mcp', { method: 'POST', body: 'null' }))
    expect(res.status).toBe(200)
    expect((await res.json()).error.code).toBe(-32600)
  })
  it('rejects an overlong search query', async () => {
    const { body } = await rpc('tools/call', { name: 'search_papers', arguments: { query: 'x'.repeat(121) } })
    expect(body.error.code).toBe(-32602)
  })
  it('rejects a request body over 16 KiB without invoking search', async () => {
    let calls = 0
    const endpoint = createHandler({
      search: async () => { calls += 1; return { papers: [], failedSources: [], failureDetails: [] } },
      compare: async () => ({}),
      quota: { claim: async () => ({ status: 'claimed', slot: 1 }), remaining: async () => null },
    } as never)
    const response = await endpoint(new Request('http://local/mcp', {
      method: 'POST',
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'search_papers', arguments: { query: 'RSI' } }, padding: 'x'.repeat(17 * 1024) }),
    }))
    expect(response.status).toBe(200)
    expect(await response.json()).toMatchObject({ jsonrpc: '2.0', id: null, error: { code: -32600, message: 'invalid_request' } })
    expect(calls).toBe(0)
  })
  it.each([
    ['jsonrpc version', { jsonrpc: '1.0', id: 1, method: 'ping' }],
    ['method type', { jsonrpc: '2.0', id: 1, method: 1 }],
    ['id type', { jsonrpc: '2.0', id: true, method: 'ping' }],
    ['params type', { jsonrpc: '2.0', id: 1, method: 'ping', params: 'bad' }],
  ])('rejects an invalid JSON-RPC envelope: %s', async (_name, payload) => {
    const { body } = await rawRpc(JSON.stringify(payload))
    expect(body).toMatchObject({ jsonrpc: '2.0', id: null, error: { code: -32600, message: 'invalid_request' } })
  })
  it('accepts notifications and never returns a JSON-RPC response', async () => {
    for (const method of ['notifications/initialized', 'ping', 'bogus/method']) {
      const response = await handler()(new Request('http://local/mcp', {
        method: 'POST', body: JSON.stringify({ jsonrpc: '2.0', method }),
      }))
      expect(response.status).toBe(202)
      expect(await response.text()).toBe('')
    }
  })
})
