import { mergePapers, type Paper, type PaperSource } from '../core/paper.ts'
import { rankPapers } from '../core/rank.ts'
import { createSourceStrikes } from '../core/source-strikes.ts'
import { backfillAbstracts } from './backfill.ts'
import { parseArxiv, parseCrossref, parseOpenAlex } from './parsers.ts'
import type { PolicyEvent, SourceFailureDetail, UnavailableReason } from '../shared/contracts/source-errors.ts'
import { SEARCH_SOURCE_TIMEOUT_MS, SEARCH_TIMEOUT_MS } from '../shared/config/limits.ts'
import { structuredLog } from '../shared/log/structured-log.ts'

export type SearchResult = {
  papers: Paper[]
  failedSources: PaperSource[]
  failureDetails: SourceFailureDetail[]
  /** Observation-only policy events; no producer exists today, so normally absent/empty. */
  policyEvents?: PolicyEvent[]
}
export type SearchDeps = { fetch?: typeof fetch }

type SearchSource = Exclude<PaperSource, 'sample'>
type Provider = {
  source: SearchSource
  url(query: string): string
  parse(response: Response): Promise<Paper[]>
}

const providers: Provider[] = [
  {
    source: 'crossref',
    url(query) {
      const params = new URLSearchParams({ 'query.bibliographic': query, rows: '12' })
      return `https://api.crossref.org/works?${params}`
    },
    async parse(response) { return parseCrossref(await response.json()) },
  },
  {
    source: 'openalex',
    url(query) {
      const params = new URLSearchParams({ search: query, 'per-page': '12' })
      return `https://api.openalex.org/works?${params}`
    },
    async parse(response) { return parseOpenAlex(await response.json()) },
  },
  {
    source: 'arxiv',
    url(query) {
      const params = new URLSearchParams({ search_query: `all:${query}`, start: '0', max_results: '12' })
      return `https://export.arxiv.org/api/query?${params}`
    },
    async parse(response) { return parseArxiv(await response.text()) },
  },
]

/** Maps a provider rejection to one of the contract's closed unavailable reasons. */
function failureReason(error: unknown): UnavailableReason {
  if (error instanceof DOMException && error.name === 'AbortError') return 'upstream_timeout'
  const message = error instanceof Error ? error.message : String(error)
  if (message === 'upstream_timeout') return 'upstream_timeout'
  const httpMatch = /^upstream_http_(\d+)$/.exec(message)
  if (httpMatch) return Number(httpMatch[1]) === 429 ? 'upstream_rate_limited' : 'upstream_error'
  // Parser/structural failures (invalid_arxiv_atom, invalid_*_payload, ...).
  return 'extraction_failed'
}

export async function searchAll(query: string, deps: SearchDeps = {}): Promise<SearchResult> {
  const normalized = query.trim()
  if (!normalized || normalized.length > 120) throw new Error('invalid_input')
  const fetchImpl = deps.fetch ?? globalThis.fetch
  // G5b: one strike registry per request, shared by the provider fan-out and the backfill attempt.
  const strikes = createSourceStrikes()
  const overall = new AbortController()
  let timer: ReturnType<typeof setTimeout>
  const deadline = new Promise<never>((_resolve, reject) => {
    timer = setTimeout(() => { overall.abort(); reject(new Error('upstream_timeout')) }, SEARCH_TIMEOUT_MS)
  })
  const requests = providers.map(async provider => {
    const controller = new AbortController()
    const abort = () => controller.abort()
    const sourceTimer = setTimeout(abort, SEARCH_SOURCE_TIMEOUT_MS)
    overall.signal.addEventListener('abort', abort, { once: true })
    const sourceStart = Date.now()
    let upstreamStatus = 0
    try {
      const response = await fetchImpl(provider.url(normalized), { signal: controller.signal })
      upstreamStatus = response.status
      if (!response.ok) throw new Error(`upstream_http_${response.status}`)
      const parsed = (await provider.parse(response)).slice(0, 12)
      structuredLog('INFO', 'upstream.call', {
        upstream: provider.source,
        upstream_status: upstreamStatus,
        latency_ms: Date.now() - sourceStart,
      })
      return parsed
    } catch (error) {
      const reason = failureReason(error)
      if (reason === 'upstream_timeout') strikes.record(provider.source)
      // Exactly one log line per source per outcome: name + status + reason are what V2c asserts.
      structuredLog('WARN', 'upstream.call', {
        upstream: provider.source,
        upstream_status: upstreamStatus,
        latency_ms: Date.now() - sourceStart,
        error_code: String(reason).toUpperCase(),
      })
      throw error
    } finally {
      clearTimeout(sourceTimer)
      overall.signal.removeEventListener('abort', abort)
    }
  })
  try {
    // Each provider races the shared deadline individually, so a provider that already
    // fulfilled keeps its papers when the deadline fires; only pending ones settle failed.
    const settled = await Promise.allSettled(requests.map(request => Promise.race([request, deadline])))
    const failedSources: PaperSource[] = []
    const failureDetails: SourceFailureDetail[] = []
    const papers: Paper[] = []
    settled.forEach((result, index) => {
      if (result.status === 'fulfilled') {
        papers.push(...result.value)
      } else {
        const source = providers[index].source
        failedSources.push(source)
        failureDetails.push({ source, reason: failureReason(result.reason) })
      }
    })
    const merged = mergePapers(papers)
    const backfilled = await backfillAbstracts(merged, fetchImpl, overall.signal, strikes)
    // A source is annotated only once it exhausted its budget: a single timeout stays a plain detail.
    const annotated = failureDetails.map(detail => strikes.exhausted(detail.source)
      ? { ...detail, strikes: strikes.strikesOf(detail.source) } : detail)
    return { papers: rankPapers(backfilled.papers, normalized).slice(0, 12), failedSources, failureDetails: annotated }
  } finally {
    clearTimeout(timer!)
  }
}
