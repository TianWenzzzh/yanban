import { APP_VERSION } from './config.ts'
import type { SearchResult } from './providers/search.ts'
import { classifySearch } from './shared/contracts/source-errors.ts'
import { readBoundedBody } from './shared/http-body.ts'

export type McpDeps = {
  search?: (query: string) => Promise<SearchResult>
  rateLimited?: () => boolean
}

type RpcId = string | number | null
type Rpc = { jsonrpc: '2.0'; id?: RpcId; method: string; params?: unknown }

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value)
}

function rpc(id: RpcId, result: unknown): Response {
  return Response.json({ jsonrpc: '2.0', id, result })
}
function rpcError(id: RpcId, code: number, message: string, status = 200): Response {
  return Response.json({ jsonrpc: '2.0', id, error: { code, message } }, { status })
}
function accepted(): Response {
  return new Response(null, { status: 202 })
}

const MAX_MCP_BODY_BYTES = 16 * 1024
const TOOLS = [
  {
    name: 'search_papers',
    description: '检索科研文献（Crossref/OpenAlex/arXiv），返回标题/摘要/作者/年份/DOI/被引。摘要级证据，不含全文。',
    inputSchema: { type: 'object', properties: { query: { type: 'string', description: '研究主题或检索式' } }, required: ['query'] },
  },
  {
    name: 'get_paper',
    description: '先检索再按 paperKey 精确读取单篇摘要级证据（只读，不编造；找不到明确报未找到）。',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: '研究主题或检索式' },
        key: { type: 'string', description: 'paperKey，如 doi:10.x/... 或 title:...' },
      },
      required: ['query', 'key'],
    },
  },
]

/** Minimal MCP (JSON-RPC 2.0 over HTTP) exposing the literature search to external agents. */
export async function handleMcp(request: Request, deps: McpDeps): Promise<Response> {
  if (request.method !== 'POST') return rpcError(null, -32600, 'method_not_allowed')
  let bytes: Uint8Array | 'too_large'
  try {
    bytes = await readBoundedBody(request, MAX_MCP_BODY_BYTES)
  } catch {
    return rpcError(null, -32600, 'invalid_request')
  }
  if (bytes === 'too_large') return rpcError(null, -32600, 'invalid_request')

  let payload: unknown
  try {
    payload = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes))
  } catch {
    return rpcError(null, -32700, 'parse_error')
  }
  if (!isRecord(payload) || payload.jsonrpc !== '2.0' || typeof payload.method !== 'string') {
    return rpcError(null, -32600, 'invalid_request')
  }
  const hasId = Object.prototype.hasOwnProperty.call(payload, 'id')
  const idValue = payload.id
  if (hasId && idValue !== null && typeof idValue !== 'string'
    && !(typeof idValue === 'number' && Number.isFinite(idValue))) {
    return rpcError(null, -32600, 'invalid_request')
  }
  if (Object.prototype.hasOwnProperty.call(payload, 'params') && !isRecord(payload.params) && !Array.isArray(payload.params)) {
    return rpcError(null, -32600, 'invalid_request')
  }

  const body = payload as unknown as Rpc
  const id = (hasId ? idValue : null) as RpcId
  const success = (result: unknown) => hasId ? rpc(id, result) : accepted()
  const error = (code: number, message: string) => hasId ? rpcError(id, code, message) : accepted()
  const method = body.method

  if (deps.rateLimited?.()) {
    return hasId ? rpcError(id, -32000, 'rate_limited', 429) : accepted()
  }

  if (method === 'notifications/initialized') return hasId ? rpcError(id, -32600, 'invalid_request') : accepted()
  if (method === 'initialize') {
    return success({
      protocolVersion: '2024-11-05',
      capabilities: { tools: {} },
      serverInfo: { name: 'yanban-studyhack', version: APP_VERSION },
    })
  }
  if (method === 'ping') return success({})
  if (method === 'tools/list') return success({ tools: TOOLS })
  if (method === 'tools/call') {
    const params = isRecord(body.params) ? body.params : {}
    const name = typeof params.name === 'string' ? params.name : ''
    if (name !== 'search_papers' && name !== 'get_paper') return error(-32602, 'unknown_tool')
    if (params.arguments !== undefined && !isRecord(params.arguments)) return error(-32602, 'invalid_params')
    const args = (params.arguments ?? {}) as Record<string, unknown>
    const query = typeof args.query === 'string' ? args.query.trim() : ''
    if (query === '') return error(-32602, 'query_required')
    if (query.length > 120) return error(-32602, 'query_too_long')
    if (!deps.search) return error(-32603, 'service_not_configured')
    if (name === 'get_paper') {
      const key = typeof args.key === 'string' ? args.key.trim() : ''
      if (key === '') return error(-32602, 'key_required')
      try {
        const result = await deps.search(query)
        const paper = result.papers.find(candidate => candidate.key === key)
        if (paper === undefined) {
          return success({ isError: true, content: [{ type: 'text', text: `未找到该 key 的论文：${key}（只读检索，不编造）` }] })
        }
        return success({
          isError: false,
          content: [{
            type: 'text',
            text: JSON.stringify({
              key: paper.key, title: paper.title, abstract: paper.abstract, doi: paper.doi, url: paper.url,
              source: paper.source, year: paper.year, citedBy: paper.citedBy ?? null,
              fwci: paper.fwci ?? null, percentile: paper.percentile ?? null, venue: paper.venue ?? null, oa: paper.oa ?? null,
            }),
          }],
        })
      } catch {
        return error(-32603, 'search_failed')
      }
    }
    try {
      const envelope = classifySearch(await deps.search(query), ['crossref', 'openalex', 'arxiv'])
      const papers = envelope.papers.map(p => ({
        title: p.title, authors: p.authors, year: p.year, doi: p.doi, url: p.url,
        source: p.source, citedBy: p.citedBy ?? null, abstract: p.abstract,
      }))
      return success({
        isError: envelope.status === 'unavailable',
        content: [{ type: 'text', text: JSON.stringify({ ...envelope, papers, failedSources: envelope.missing_sources }) }],
      })
    } catch {
      return error(-32603, 'search_failed')
    }
  }
  return error(-32601, 'method_not_found')
}
