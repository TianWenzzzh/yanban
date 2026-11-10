import type { ComparisonColumn } from './core/matrix.ts'
import type { Paper } from './core/paper.ts'
import type { SearchResult } from './providers/search.ts'
import { APP_VERSION } from './config.ts'

export type CompareInput = {
  requestId: string
  papers: Array<Pick<Paper, 'id' | 'title' | 'abstract'>>
  columns: ComparisonColumn[]
}
export type QuotaStatus = 'claimed' | 'exhausted' | 'unavailable'
export type HandlerDeps = {
  search(query: string): Promise<SearchResult>
  compare(input: CompareInput): Promise<unknown>
  quota: { claim(day: string, limit: number): Promise<QuotaStatus> }
  now(): Date
}
export type Handler = (request: Request) => Promise<Response>
export type CreateHandler = (deps?: Partial<HandlerDeps>) => Handler

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status, headers: { 'content-type': 'application/json; charset=utf-8' },
  })
}

function matchesRoute(pathname: string, route: 'search' | 'health'): boolean {
  return pathname === `/${route}` || new RegExp(`^/functions/v1/[^/]+/${route}$`).test(pathname)
}

export const createHandler: CreateHandler = (deps = {}) => async request => {
  const pathname = new URL(request.url).pathname
  if (matchesRoute(pathname, 'health')) {
    if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405)
    return json({
      ok: true,
      version: APP_VERSION,
      search: deps.search ? 'configured' : 'not_configured',
      compare: deps.compare && deps.quota ? 'configured' : 'not_configured',
    })
  }
  if (!matchesRoute(pathname, 'search')) return json({ error: 'not_found' }, 404)
  if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405)
  const query = (new URL(request.url).searchParams.get('q') ?? '').trim()
  if (!query || query.length > 120) return json({ error: 'invalid_input' }, 400)
  if (!deps.search) return json({ error: 'service_not_configured' }, 503)
  try {
    return json(await deps.search(query))
  } catch (error) {
    if (error instanceof Error && (error.name === 'AbortError' || error.message === 'upstream_timeout')) {
      return json({ error: 'upstream_timeout' }, 504)
    }
    return json({ error: 'internal_error' }, 500)
  }
}
