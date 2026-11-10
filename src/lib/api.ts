import { mergePapers, PAPER_SOURCES, PAPER_STATUSES, type Paper, type PaperSource, type PaperStatus } from '../../functions/core/paper'
import {
  isUnavailableReason,
  type PolicyEvent,
  type SourceFailureDetail,
  type UnavailableReason,
} from '../../shared/contracts/source-errors'
import { SEARCH_TIMEOUT_MS } from '../../shared/config/limits'

/**
 * Browser-side client for the search Function.
 *
 * Only the relative same-origin path is ever requested, so the browser resolves it against
 * the current origin; no absolute or caller-supplied URL can reach `fetch`.
 */
export const SEARCH_PATH = '/functions/v1/app/search'

/** Re-exported; the single value lives in shared/config/limits.ts. */
export { SEARCH_TIMEOUT_MS }

export type SearchSuccess = { papers: Paper[]; failedSources: PaperSource[] }

/** Narrow client errors; the raw upstream body never leaves this module. */
export type SearchErrorCode =
  | 'timeout'
  | 'network'
  | 'redirect'
  | 'invalid_response'
  | 'invalid_input'
  | 'unauthorized'
  | 'forbidden'
  | 'upstream_timeout'
  | 'service_not_configured'
  | 'internal_error'
  /** Client-synthesized: HTTP 200 with zero papers and every live source failed; never a server code. */
  | 'all_sources_failed'

export type SearchOutcome =
  | { kind: 'ok'; result: SearchSuccess }
  /** Superseded or caller-aborted request: a sentinel that must never render or dispatch success. */
  | { kind: 'stale' }
  | { kind: 'error'; code: SearchErrorCode }

const SOURCES: readonly PaperSource[] = PAPER_SOURCES
/** The server's live providers only; `sample` is a client-side frozen fixture, never a live source. */
export const LIVE_SOURCES: readonly PaperSource[] = ['crossref', 'openalex', 'arxiv']
const STATUSES: readonly PaperStatus[] = PAPER_STATUSES

const STABLE_CODES = new Set<SearchErrorCode>([
  'invalid_input', 'upstream_timeout', 'service_not_configured', 'internal_error',
])

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function included<T extends string>(list: readonly T[], value: unknown): value is T {
  return typeof value === 'string' && (list as readonly string[]).includes(value)
}

/** Only http(s) links may reach an `href`; anything else fails the payload. */
function httpUrl(value: unknown): string | null {
  if (typeof value !== 'string') return null
  try {
    const url = new URL(value)
    return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : null
  } catch {
    return null
  }
}

function toPaper(value: unknown): Paper | null {
  if (!isRecord(value)) return null
  const { id, title, abstract, authors, year, doi, url, source, status, exclusionReason } = value
  if (typeof id !== 'string' || id.trim() === '') return null
  if (typeof title !== 'string' || title.trim() === '') return null
  if (typeof abstract !== 'string') return null
  if (!Array.isArray(authors) || !authors.every(author => typeof author === 'string')) return null
  if (year !== null && !(typeof year === 'number' && Number.isInteger(year))) return null
  if (doi !== null && typeof doi !== 'string') return null
  if (typeof source !== 'string' || !included(SOURCES, source)) return null
  if (!included(STATUSES, status)) return null
  if (typeof exclusionReason !== 'string') return null
  const link = httpUrl(url)
  if (link === null) return null
  return {
    key: '', id: id.trim(), title, abstract, authors: [...authors] as string[], year: year as number | null,
    doi: doi as string | null, url: link, source, status, exclusionReason,
  }
}

/**
 * Structural gate for the `SearchResult` payload; `mergePapers` then assigns stable keys.
 * Records are validated one by one: a malformed paper is dropped while the valid ones are kept,
 * so a single bad entry cannot discard an entire successful payload. Required fields of the
 * accepted records are not weakened. An empty `papers` list stays a valid empty success, while a
 * non-empty list with no valid record remains `invalid_response`.
 */
export function parseSearchResult(value: unknown): SearchSuccess | null {
  if (!isRecord(value)) return null
  if (!Array.isArray(value.papers) || !Array.isArray(value.failedSources)) return null
  if (!value.failedSources.every(source => included(SOURCES, source))) return null
  const papers = value.papers.map(toPaper).filter((paper): paper is Paper => paper !== null)
  if (value.papers.length > 0 && papers.length === 0) return null
  return { papers: mergePapers(papers), failedSources: [...value.failedSources] as PaperSource[] }
}

const FOUR_STATUSES = ['full', 'degraded', 'no_evidence_confirmed', 'unavailable'] as const

type ParsedEnvelope =
  | {
    status: 'unavailable'
    reason: UnavailableReason
    papers: Paper[]
    missing: PaperSource[]
    details: SourceFailureDetail[]
    unique_works_total: number
    single_source_evidence: boolean
    policy_events: PolicyEvent[]
  }
  | {
    status: 'full' | 'degraded' | 'no_evidence_confirmed'
    reason: null
    papers: Paper[]
    missing: PaperSource[]
    details: SourceFailureDetail[]
    unique_works_total: number
    single_source_evidence: boolean
    policy_events: PolicyEvent[]
  }

/** Validates the optional policy events; a malformed entry rejects the envelope. */
function parsePolicyEvents(value: unknown): PolicyEvent[] | null {
  if (value === undefined) return []
  if (!Array.isArray(value)) return null
  const events: PolicyEvent[] = []
  for (const entry of value) {
    if (!isRecord(entry)) return null
    if (typeof entry.policy_id !== 'string' || entry.policy_id.trim() === '') return null
    if (typeof entry.action !== 'string' || entry.action.trim() === '') return null
    if (typeof entry.outcome !== 'string' || entry.outcome.trim() === '') return null
    if (typeof entry.http_status !== 'number' || !Number.isInteger(entry.http_status)
      || entry.http_status < 100 || entry.http_status >= 600) return null
    events.push({
      policy_id: entry.policy_id, action: entry.action,
      outcome: entry.outcome, http_status: entry.http_status,
    })
  }
  return events
}

/** Validates the optional per-source failure details; a malformed entry rejects the envelope. */
function parseFailureDetails(value: unknown): SourceFailureDetail[] | null {
  if (value === undefined) return []
  if (!Array.isArray(value)) return null
  const details: SourceFailureDetail[] = []
  for (const entry of value) {
    if (!isRecord(entry)) return null
    if (!included(SOURCES, entry.source) || !isUnavailableReason(entry.reason)) return null
    details.push({ source: entry.source, reason: entry.reason })
  }
  return details
}

/** Structural gate for the four-state envelope; old-shape payloads return null and keep their own path. */
export function parseSearchEnvelope(value: unknown): ParsedEnvelope | null {
  if (!isRecord(value) || !included(FOUR_STATUSES, value.status)) return null
  const missing = Array.isArray(value.missing_sources) ? value.missing_sources : []
  if (!missing.every(source => included(SOURCES, source))) return null
  const details = parseFailureDetails(value.failure_details)
  if (details === null) return null
  if (typeof value.unique_works_total !== 'number' || !Number.isInteger(value.unique_works_total)
    || value.unique_works_total < 0) return null
  if (typeof value.single_source_evidence !== 'boolean') return null
  const policyEvents = parsePolicyEvents(value.policy_events)
  if (policyEvents === null) return null
  if (value.status === 'unavailable') {
    if (!isUnavailableReason(value.unavailable_reason)) return null
    return {
      status: 'unavailable', reason: value.unavailable_reason, papers: [],
      missing: [...missing], details,
      unique_works_total: value.unique_works_total,
      single_source_evidence: value.single_source_evidence,
      policy_events: policyEvents,
    }
  }
  const rawPapers = Array.isArray(value.papers) ? value.papers : []
  const papers = rawPapers.map(toPaper).filter((paper): paper is Paper => paper !== null)
  if (rawPapers.length > 0 && papers.length === 0) return null
  // Cross-check the envelope's own invariants; a mismatched status is a malformed payload.
  if (value.status === 'full' && papers.length === 0) return null
  if (value.status === 'degraded' && (missing.length === 0 || papers.length === 0)) return null
  if (value.status === 'no_evidence_confirmed' && papers.length > 0) return null
  return {
    status: value.status as 'full' | 'degraded' | 'no_evidence_confirmed',
    reason: null,
    papers: mergePapers(papers),
    missing: [...missing],
    details,
    unique_works_total: value.unique_works_total,
    single_source_evidence: value.single_source_evidence,
    policy_events: policyEvents,
  }
}

function reasonToClientCode(reason: UnavailableReason): SearchErrorCode {
  return reason === 'upstream_timeout' ? 'upstream_timeout' : 'internal_error'
}

function isJson(contentType: string): boolean {
  return /^application\/(?:[\w.+-]+\+)?json\b/i.test(contentType)
}

function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}

/**
 * Releases a body we deliberately never read, so no upstream payload is buffered or surfaced.
 * The browser reports the cancelled stream as `net::ERR_ABORTED`, which the e2e declares.
 */
function abandon(response: Response): void {
  void response.body?.cancel().catch(() => undefined)
}

/**
 * GET /search with a bounded, cancellable request.
 * `callerSignal` cancels a superseded search; a timeout of the caller's signal is reported as
 * `stale`, the client's own 12 s budget as `timeout`.
 */
export async function searchPapers(query: string, callerSignal?: AbortSignal): Promise<SearchOutcome> {
  const trimmed = query.trim()
  if (trimmed === '') return { kind: 'error', code: 'invalid_input' }
  if (callerSignal?.aborted) return { kind: 'stale' }

  const timeout = AbortSignal.timeout(SEARCH_TIMEOUT_MS)
  const signal = callerSignal ? AbortSignal.any([callerSignal, timeout]) : timeout
  const url = `${SEARCH_PATH}?${new URLSearchParams({ q: trimmed })}`

  let response: Response
  try {
    response = await fetch(url, {
      method: 'GET',
      headers: { accept: 'application/json' },
      redirect: 'manual',
      credentials: 'same-origin',
      signal,
    })
  } catch (error) {
    if (callerSignal?.aborted) return { kind: 'stale' }
    if (timeout.aborted || isAbortError(error)) return { kind: 'error', code: 'timeout' }
    return { kind: 'error', code: 'network' }
  }

  // A response can still settle after an abort; it must not be applied.
  if (callerSignal?.aborted) { abandon(response); return { kind: 'stale' } }
  if (response.type === 'opaqueredirect' || (response.status >= 300 && response.status < 400)) {
    abandon(response)
    return { kind: 'error', code: 'redirect' }
  }
  if (response.status === 401) { abandon(response); return { kind: 'error', code: 'unauthorized' } }
  if (response.status === 403) { abandon(response); return { kind: 'error', code: 'forbidden' } }
  if (!response.ok) {
    const code = await stableErrorCode(response)
    if (callerSignal?.aborted) return { kind: 'stale' }
    return { kind: 'error', code }
  }
  if (!isJson(response.headers.get('content-type') ?? '')) {
    abandon(response)
    return { kind: 'error', code: 'invalid_response' }
  }

  let payload: unknown
  try {
    payload = await response.json()
  } catch {
    if (callerSignal?.aborted) return { kind: 'stale' }
    return { kind: 'error', code: 'invalid_response' }
  }
  if (callerSignal?.aborted) return { kind: 'stale' }

  if (isRecord(payload) && typeof payload.error === 'string') {
    const code = payload.error
    return { kind: 'error', code: STABLE_CODES.has(code as SearchErrorCode) ? code as SearchErrorCode : 'internal_error' }
  }
  const envelope = parseSearchEnvelope(payload)
  if (envelope) {
    if (envelope.status === 'unavailable') {
      return { kind: 'error', code: reasonToClientCode(envelope.reason) }
    }
    return { kind: 'ok', result: { papers: envelope.papers, failedSources: envelope.missing } }
  }
  const result = parseSearchResult(payload)
  if (result === null) return { kind: 'error', code: 'invalid_response' }
  return { kind: 'ok', result }
}

/** Reads only the `{ error }` envelope of a non-2xx JSON reply; bodies are never surfaced. */
async function stableErrorCode(response: Response): Promise<SearchErrorCode> {
  if (!isJson(response.headers.get('content-type') ?? '')) {
    abandon(response)
    return 'invalid_response'
  }
  try {
    const payload = await response.json()
    if (isRecord(payload) && typeof payload.error === 'string') {
      const code = payload.error
      if (STABLE_CODES.has(code as SearchErrorCode)) return code as SearchErrorCode
    }
    const envelope = parseSearchEnvelope(payload)
    if (envelope?.status === 'unavailable') return reasonToClientCode(envelope.reason)
  } catch {
    // Fall through: an unparseable failure body is still just an internal error.
  }
  return 'internal_error'
}

/** Human-readable, stable wording per client error code. */
export const SEARCH_ERROR_TEXT: Record<SearchErrorCode, string> = {
  timeout: '检索超时，请稍后重试',
  network: '网络连接异常，检索失败',
  redirect: '检索请求被重定向，已中止',
  invalid_response: '检索响应格式不正确',
  invalid_input: '检索词不被支持，请缩短后重试',
  unauthorized: '检索未授权，请检查访问权限',
  forbidden: '检索服务拒绝本次访问',
  upstream_timeout: '文献源响应超时，检索失败',
  service_not_configured: '检索服务尚未配置',
  internal_error: '检索服务暂时不可用，检索失败',
  all_sources_failed: '所有文献来源均未返回，无法确认是否有新文献',
}
