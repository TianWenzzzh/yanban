import type { ComparisonColumn, ComparisonMatrix } from './core/matrix.ts'
import type { Paper } from './core/paper.ts'
import type { CitationWork } from './core/citations.ts'
import type { SearchResult } from './providers/search.ts'
import type { VerifyTarget } from './providers/glm.ts'
import { mergeCellPatch, unknownTargets } from './core/draft-resume.ts'
import { APP_VERSION, DAILY_COMPARE_LIMIT, VERIFY_PASS_ENABLED } from './config.ts'
import { MAX_COMPARE_PAPERS, MIN_COMPARE_PAPERS, RATE_LIMIT_RPM } from './shared/config/limits.ts'
import { classifySearch } from './shared/contracts/source-errors.ts'
import { structuredLog, type LogFields } from './shared/log/structured-log.ts'
import { createRateLimiter, type RateLimiter } from './platform/rate-limit.ts'
import { serverKeyPresent } from './providers/glm.ts'

export type CompareInput = {
  requestId: string
  trace_id?: string
  papers: Array<Pick<Paper, 'id' | 'title' | 'abstract'>>
  columns: ComparisonColumn[]
}
export type QuotaStatus = 'claimed' | 'exhausted' | 'unavailable'
export type QuotaClaim = { status: QuotaStatus; slot: number | null }
export type HandlerDeps = {
  search(query: string): Promise<SearchResult>
  compare(input: CompareInput): Promise<unknown>
  /** G1 call 2: fills only the still-unknown cells; absent means the verify pass is unavailable. */
  verify?(input: CompareInput, targets: VerifyTarget[]): Promise<ComparisonMatrix>
  verifyPassEnabled?: boolean
  /** T17 W1: referenced_works explorer; absent means the citation route is not configured. */
  citations?(workId: string): Promise<CitationWork[]>
  quota: {
    claim(day: string, limit: number): Promise<QuotaClaim>
    release(day: string, slot: number): Promise<void>
    /** G5: today's remaining budget, or null when the baseline is missing/corrupt/unreadable. */
    remaining?(day: string, limit: number): Promise<number | null>
  }
  rateLimit?: RateLimiter
  rateLimitRpm?: number
  dailyCompareLimit?: number
  now(): Date
}
export type Handler = (request: Request) => Promise<Response>
export type CreateHandler = (deps?: Partial<HandlerDeps>) => Handler

/** 64 KiB of UTF-8 bytes, counted before decoding. */
const MAX_COMPARE_BODY_BYTES = 64 * 1024
const MAX_PAPER_ID_CHARS = 120
const MAX_TITLE_CHARS = 500
const MAX_ABSTRACT_CHARS = 6000
const MIN_COMPARE_COLUMNS = 1
/** Four default columns plus at most two custom columns. */
const MAX_COMPARE_COLUMNS = 6
const MAX_COLUMN_TEXT_CHARS = 40
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/** Stable public error codes and their HTTP status; anything else is internal_error. */
const COMPARE_STATUS = new Map<string, number>([
  ['invalid_input', 400],
  ['payload_too_large', 413],
  ['service_not_configured', 503],
  ['quota_exhausted', 429],
  ['rate_limited', 429],
  ['quota_unavailable', 503],
  ['upstream_rate_limited', 503],
  ['upstream_timeout', 504],
  ['llm_invalid_output', 503],
  ['internal_error', 500],
])

/** Live providers queried by searchAll; the sample source is offline-only and excluded. */
const LIVE_SEARCH_SOURCES = ['crossref', 'openalex', 'arxiv'] as const

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status, headers: { 'content-type': 'application/json; charset=utf-8' },
  })
}

function failure(code: string, ctx: LogFields = {}): Response {
  const status = COMPARE_STATUS.get(code)
  structuredLog(status !== undefined && status >= 500 ? 'ERROR' : 'WARN', 'request.reject', {
    error_code: code, http_status: status ?? 500, ...ctx,
  })
  return status === undefined ? json({ error: 'internal_error' }, 500) : json({ error: code }, status)
}

/** W3C traceparent → trace id; anything unparseable falls back to a fresh id. */
function traceFromHeader(header: string | null): { traceId: string; spanId: string } {
  const match = header ? /^00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$/i.exec(header) : null
  return {
    traceId: match?.[1]?.toLowerCase() ?? crypto.randomUUID().replace(/-/g, ''),
    spanId: crypto.randomUUID().replace(/-/g, '').slice(0, 16),
  }
}

function matchesRoute(pathname: string, route: 'search' | 'health' | 'compare' | 'citations'): boolean {
  // The published gateway strips /functions/v1 and forwards /app/<route>; local dev keeps the full path.
  return pathname === `/${route}` || new RegExp(`^/(?:functions/v1/)?[^/]+/${route}$`).test(pathname)
}

/** Reads the body chunk by chunk and cancels the stream as soon as it passes the byte limit. */
async function readBoundedBody(request: Request): Promise<Uint8Array | 'too_large'> {
  const stream = request.body
  if (!stream) return new Uint8Array(0)
  const reader = stream.getReader()
  const chunks: Uint8Array[] = []
  let received = 0
  for (;;) {
    const { done, value } = await reader.read()
    if (done) break
    if (!value) continue
    received += value.byteLength
    if (received > MAX_COMPARE_BODY_BYTES) {
      await reader.cancel()
      return 'too_large'
    }
    chunks.push(value)
  }
  const bytes = new Uint8Array(received)
  let offset = 0
  for (const chunk of chunks) {
    bytes.set(chunk, offset)
    offset += chunk.byteLength
  }
  return bytes
}

function text(value: unknown): string | null {
  return typeof value === 'string' ? value.trim() : null
}

/** Structural validation of the compare contract; returns null for every rejected payload. */
function parseCompareInput(bytes: Uint8Array): CompareInput | null {
  let payload: unknown
  try {
    payload = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(bytes))
  } catch {
    return null
  }
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return null
  const body = payload as Record<string, unknown>
  const requestId = text(body.requestId)
  if (!requestId || !UUID_PATTERN.test(requestId)) return null

  if (!Array.isArray(body.papers)) return null
  if (body.papers.length < MIN_COMPARE_PAPERS || body.papers.length > MAX_COMPARE_PAPERS) return null
  const papers: CompareInput['papers'] = []
  for (const item of body.papers) {
    if (!item || typeof item !== 'object') return null
    const paper = item as Record<string, unknown>
    const id = text(paper.id)
    const title = text(paper.title)
    const abstract = text(paper.abstract)
    if (!id || id.length > MAX_PAPER_ID_CHARS) return null
    if (!title || title.length > MAX_TITLE_CHARS) return null
    if (!abstract || abstract.length > MAX_ABSTRACT_CHARS) return null
    papers.push({ id, title, abstract })
  }

  if (!Array.isArray(body.columns)) return null
  if (body.columns.length < MIN_COMPARE_COLUMNS || body.columns.length > MAX_COMPARE_COLUMNS) return null
  const columns: ComparisonColumn[] = []
  const keys = new Set<string>()
  for (const item of body.columns) {
    if (!item || typeof item !== 'object') return null
    const column = item as Record<string, unknown>
    const key = text(column.key)
    const label = text(column.label)
    if (!key || key.length > MAX_COLUMN_TEXT_CHARS) return null
    if (!label || label.length > MAX_COLUMN_TEXT_CHARS) return null
    if (keys.has(key)) return null
    keys.add(key)
    columns.push({ key, label })
  }
  return { requestId, papers, columns }
}

function utcDay(now: Date): string {
  return now.toISOString().slice(0, 10)
}

/**
 * G1: at most one extra model call, and only when the first matrix still has unknown cells AND a
 * second quota slot can be claimed. A failed verify releases its slot and keeps the first matrix;
 * the chain therefore never exceeds two calls and never spends quota it could not claim.
 */
async function maybeVerifyPass(
  input: CompareInput,
  matrix: ComparisonMatrix,
  day: string,
  limit: number,
  deps: Partial<HandlerDeps>,
): Promise<ComparisonMatrix> {
  const enabled = deps.verifyPassEnabled ?? VERIFY_PASS_ENABLED
  if (!enabled || !deps.verify || !deps.quota || matrix.unknown === 0) return matrix
  const targets = unknownTargets(matrix)
  if (targets.length === 0) return matrix
  let claim: QuotaClaim
  try { claim = await deps.quota.claim(day, limit) } catch { return matrix }
  if (claim.status !== 'claimed') return matrix
  try {
    const patch = await deps.verify(input, targets)
    return mergeCellPatch(matrix, patch)
  } catch {
    if (claim.slot !== null) {
      try { await deps.quota.release(day, claim.slot) } catch { /* best effort */ }
    }
    return matrix
  }
}

export const createHandler: CreateHandler = (deps = {}) => {
  // One limiter per handler instance: a per-request limiter would reset its window every call.
  const limiter = deps.rateLimit ?? createRateLimiter()
  const rpmLimit = deps.rateLimitRpm ?? RATE_LIMIT_RPM
  return async request => {
  const startedAt = Date.now()
  const pathname = new URL(request.url).pathname
  const { traceId, spanId } = traceFromHeader(request.headers.get('traceparent'))
  const genId = crypto.randomUUID()
  const subject = request.headers.get('x-forwarded-for')?.split(',')[0]?.trim() || 'local'
  const rateReject = (rid: string): Response | null => {
    const decision = limiter.check(subject, rpmLimit)
    if (decision.allowed) return null
    structuredLog('WARN', 'quota.reject', {
      ...ctx(rid),
      limit_name: 'rate_limit_rpm',
      limit_value: decision.limit,
      observed_value: decision.observed,
      window_ms: decision.windowMs,
      error_code: 'RATE_LIMITED',
    })
    return failure('rate_limited', ctx(rid))
  }
  const routeLabel = matchesRoute(pathname, 'health') ? 'health'
    : matchesRoute(pathname, 'compare') ? 'compare'
      : matchesRoute(pathname, 'citations') ? 'citations'
        : matchesRoute(pathname, 'search') ? 'search' : 'not_found'
  const ctx = (requestId: string): LogFields => ({
    request_id: requestId, trace_id: traceId, span_id: spanId,
    route: routeLabel, method: request.method ?? 'GET', latency_ms: Date.now() - startedAt,
  })
  if (matchesRoute(pathname, 'health')) {
    if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405)
    structuredLog('INFO', 'request.start', ctx(genId))
    structuredLog('INFO', 'request.end', { ...ctx(genId), http_status: 200 })
    let quotaRemaining: number | null = null
    if (deps.quota?.remaining) {
      try {
        quotaRemaining = await deps.quota.remaining(
          utcDay(deps.now?.() ?? new Date()), deps.dailyCompareLimit ?? DAILY_COMPARE_LIMIT,
        )
      } catch { quotaRemaining = null }
    }
    return json({
      ok: true,
      version: APP_VERSION,
      search: deps.search ? 'configured' : 'not_configured',
      compare: deps.compare && deps.quota ? 'configured' : 'not_configured',
      compareKey: serverKeyPresent() ? 'present' : 'missing',
      quotaRemaining,
    })
  }
  if (matchesRoute(pathname, 'compare')) {
    if (request.method !== 'POST') return json({ error: 'method_not_allowed' }, 405)
    const rateLimitedCompare = rateReject(genId)
    if (rateLimitedCompare) return rateLimitedCompare
    let body: Uint8Array | 'too_large'
    try {
      body = await readBoundedBody(request)
    } catch {
      // An upload aborted mid-stream rejects reader.read(); that is bad input, never an internal detail.
      return failure('invalid_input', ctx(genId))
    }
    if (body === 'too_large') return failure('payload_too_large', ctx(genId))
    const input = parseCompareInput(body)
    if (!input) return failure('invalid_input', ctx(genId))
    // Contract §4: request_id in logs equals the one in the response body; trace links the arrival span.
    input.trace_id = traceId
    const rid = input.requestId
    structuredLog('INFO', 'request.start', ctx(rid))
    if (!deps.compare || !deps.quota) return failure('service_not_configured', ctx(rid))
    const day = utcDay(deps.now?.() ?? new Date())
    const dailyLimit = deps.dailyCompareLimit ?? DAILY_COMPARE_LIMIT
    let claimResult: QuotaClaim
    try {
      claimResult = await deps.quota.claim(day, dailyLimit)
    } catch {
      return failure('quota_unavailable', ctx(rid))
    }
    if (claimResult.status === 'exhausted') {
      structuredLog('WARN', 'quota.reject', {
        ...ctx(rid),
        limit_name: 'daily_compare_limit',
        limit_value: dailyLimit,
        observed_value: dailyLimit + 1,
        error_code: 'QUOTA_EXCEEDED',
      })
      return failure('quota_exhausted', ctx(rid))
    }
    if (claimResult.status !== 'claimed') return failure('quota_unavailable', ctx(rid))
    try {
      const result = await deps.compare(input)
      const matrix = await maybeVerifyPass(input, (result as { matrix: ComparisonMatrix }).matrix, day, dailyLimit, deps)
      structuredLog('INFO', 'request.end', { ...ctx(rid), http_status: 200 })
      return json({ ...(result as object), matrix })
    } catch (error) {
      // Return the slot so a failed compare never consumes a day's quota; a release failure
      // must not mask the original error, so it is swallowed here.
      if (claimResult.slot !== null) {
        try { await deps.quota.release(day, claimResult.slot) } catch { /* best effort */ }
      }
      // A fetch-level abort can win the race against the deadline rejection; both are the
      // same timeout to the caller and must map to our own 504 body, never a bare 500.
      if (error instanceof Error && (error.name === 'AbortError' || error.message === 'upstream_timeout')) {
        return failure('upstream_timeout', ctx(rid))
      }
      return failure(error instanceof Error ? error.message : 'internal_error', ctx(rid))
    }
  }
  if (matchesRoute(pathname, 'citations')) {
    if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405)
    structuredLog('INFO', 'request.start', ctx(genId))
    const rid = genId
    const rateLimitedCitations = rateReject(rid)
    if (rateLimitedCitations) return rateLimitedCitations
    const workId = (new URL(request.url).searchParams.get('id') ?? '').trim()
    if (!workId || workId.length > 200) return failure('invalid_input', ctx(rid))
    if (!deps.citations) return failure('service_not_configured', ctx(rid))
    try {
      const citations = await deps.citations(workId)
      structuredLog('INFO', 'request.end', { ...ctx(rid), http_status: 200, result_count: citations.length })
      return json({ citations })
    } catch (error) {
      const message = error instanceof Error ? error.message : ''
      if (error instanceof Error && (error.name === 'AbortError' || message === 'upstream_timeout')) {
        return failure('upstream_timeout', ctx(rid))
      }
      // A missing work (404) is bad input; a 429 is the upstream rate limit; anything else is internal.
      if (message === 'invalid_input' || message === 'upstream_http_404') return failure('invalid_input', ctx(rid))
      if (message === 'upstream_http_429') return failure('upstream_rate_limited', ctx(rid))
      return failure('internal_error', ctx(rid))
    }
  }
  if (!matchesRoute(pathname, 'search')) return json({ error: 'not_found' }, 404)
  if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405)
  structuredLog('INFO', 'request.start', ctx(genId))
  const rid = genId
  const rateLimitedSearch = rateReject(rid)
  if (rateLimitedSearch) return rateLimitedSearch
  const query = (new URL(request.url).searchParams.get('q') ?? '').trim()
  if (!query || query.length > 120) return failure('invalid_input', ctx(rid))
  if (!deps.search) return failure('service_not_configured', ctx(rid))
  try {
    const envelope = classifySearch(await deps.search(query), LIVE_SEARCH_SOURCES)
    const httpStatus = envelope.status === 'unavailable'
      ? (envelope.unavailable_reason === 'extraction_failed' ? 502 : 503)
      : 200
    structuredLog(httpStatus === 200 ? 'INFO' : 'ERROR', 'request.end', {
      ...ctx(rid),
      http_status: httpStatus,
      status: envelope.status,
      unavailable_reason: envelope.unavailable_reason ?? undefined,
      missing_source_count: envelope.missing_sources?.length ?? 0,
      result_count: envelope.papers?.length ?? 0,
    })
    // Contract §3.1: extraction failures are 502; every other all-source failure is 503.
    return json(envelope, httpStatus)
  } catch (error) {
    if (error instanceof Error && (error.name === 'AbortError' || error.message === 'upstream_timeout')) {
      return failure('upstream_timeout', ctx(rid))
    }
    return failure('internal_error', ctx(rid))
  }
  }
}
