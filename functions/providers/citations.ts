import { rankCitations, type CitationWork } from '../core/citations.ts'
import { openAlexAbstract } from './parsers.ts'
import { SEARCH_SOURCE_TIMEOUT_MS } from '../shared/config/limits.ts'

export type CitationsDeps = { fetch?: typeof fetch }

/** One batch page of referenced works; keeps the request bounded and the prompt-free path cheap. */
const MAX_REFERENCES = 50
const WORK_ID = /(?:^|\/)(W\d+)$/i

/** Extract the bare OpenAlex work id from an id, a landing URL, or a bare W-token; null otherwise. */
export function openAlexWorkId(value: string): string | null {
  const match = WORK_ID.exec(value.trim())
  return match ? match[1].toUpperCase() : null
}

function toCitation(value: unknown): CitationWork | null {
  if (!value || typeof value !== 'object') return null
  const item = value as Record<string, unknown>
  const rawId = typeof item.id === 'string' ? item.id : ''
  const id = openAlexWorkId(rawId)
  const title = typeof item.title === 'string' ? item.title.trim()
    : typeof item.display_name === 'string' ? item.display_name.trim() : ''
  if (!id || !title) return null
  return {
    id,
    title,
    citedByCount: typeof item.cited_by_count === 'number' ? item.cited_by_count : 0,
    year: typeof item.publication_year === 'number' ? item.publication_year : null,
    doi: typeof item.doi === 'string' ? item.doi : null,
    url: rawId.startsWith('http') ? rawId : `https://openalex.org/${id}`,
    abstract: openAlexAbstract(item.abstract_inverted_index),
    retracted: item.is_retracted === true ? true : undefined,
  }
}

/**
 * Fetch a work's referenced_works, then batch-fetch their metadata (cited_by_count + abstract)
 * from OpenAlex and rank them. Same-origin only: the browser calls our Function, never OpenAlex
 * directly, so the CSP connect-src 'self' rule holds. No model is involved.
 */
export async function fetchCitations(workId: string, deps: CitationsDeps = {}): Promise<CitationWork[]> {
  const id = openAlexWorkId(workId)
  if (!id) throw new Error('invalid_input')
  const fetchImpl = deps.fetch ?? globalThis.fetch
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), SEARCH_SOURCE_TIMEOUT_MS)
  try {
    const workResponse = await fetchImpl(`https://api.openalex.org/works/${id}`, { signal: controller.signal })
    if (!workResponse.ok) throw new Error(`upstream_http_${workResponse.status}`)
    const work = await workResponse.json() as Record<string, unknown>
    const refs = Array.isArray(work.referenced_works) ? work.referenced_works : []
    const refIds = refs
      .map(ref => (typeof ref === 'string' ? openAlexWorkId(ref) : null))
      .filter((ref): ref is string => ref !== null)
      .slice(0, MAX_REFERENCES)
    if (refIds.length === 0) return []
    const params = new URLSearchParams({
      filter: `ids.openalex:${refIds.join('|')}`,
      'per-page': String(MAX_REFERENCES),
      select: 'id,title,cited_by_count,publication_year,doi,is_retracted,abstract_inverted_index',
    })
    const batchResponse = await fetchImpl(`https://api.openalex.org/works?${params}`, { signal: controller.signal })
    if (!batchResponse.ok) throw new Error(`upstream_http_${batchResponse.status}`)
    const batch = await batchResponse.json() as Record<string, unknown>
    const results = Array.isArray(batch.results) ? batch.results : []
    return rankCitations(results.map(toCitation).filter((work): work is CitationWork => work !== null))
  } finally {
    clearTimeout(timer)
  }
}