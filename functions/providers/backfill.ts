import type { Paper } from '../core/paper.ts'
import type { SourceStrikes } from '../core/source-strikes.ts'
import { openAlexAbstract } from './parsers.ts'
import { SEARCH_SOURCE_TIMEOUT_MS } from '../shared/config/limits.ts'
import { structuredLog } from '../shared/log/structured-log.ts'

/** Batch abstract backfill: one OpenAlex list call with filter=doi:a|b… (LocalCitationNetwork pattern),
 *  decoded by the same inverted-index reader the openalex provider uses. Fail-closed: on any error the
 *  papers keep their empty abstracts and the caller logs; nothing is fabricated. */
const normDoi = (doi: string) => doi.replace(/^https?:\/\/(dx\.)?doi\.org\//i, '').toLowerCase()

export async function backfillAbstracts(
  papers: Paper[],
  fetchImpl: typeof fetch = globalThis.fetch,
  signal?: AbortSignal,
  strikes?: SourceStrikes,
): Promise<{ papers: Paper[]; failed: boolean }> {
  const targets = papers.filter(p => p.abstract === '' && p.doi !== null && p.doi !== '')
  if (targets.length === 0) return { papers, failed: false }
  // G5b: the backfill is OpenAlex's second attempt in this request. Once the source has exhausted
  // its strike budget it is unavailable, and a third attempt must not be made.
  if (strikes && !strikes.allow('openalex')) {
    structuredLog('WARN', 'backfill.unavailable', { error_code: 'SOURCE_STRIKES_EXHAUSTED' })
    return { papers, failed: true }
  }
  const filter = encodeURIComponent(targets.map(p => normDoi(p.doi as string)).join('|'))
  try {
    const response = await Promise.race([
      fetchImpl(`https://api.openalex.org/works?filter=doi:${filter}&select=doi,abstract_inverted_index&per-page=50`, { signal }),
      new Promise<never>((_resolve, reject) => setTimeout(() => reject(new Error('upstream_timeout')), SEARCH_SOURCE_TIMEOUT_MS)),
    ])
    if (!response.ok) throw new Error(`upstream_http_${response.status}`)
    const payload = await response.json() as { results?: { doi?: string; abstract_inverted_index?: unknown }[] }
    const byDoi = new Map<string, string>()
    for (const result of payload.results ?? []) {
      if (typeof result.doi === 'string') byDoi.set(normDoi(result.doi), openAlexAbstract(result.abstract_inverted_index))
    }
    return {
      papers: papers.map(p => (p.abstract === '' && p.doi !== null && p.doi !== '' ? { ...p, abstract: byDoi.get(normDoi(p.doi)) ?? '' } : p)),
      failed: false,
    }
  } catch (error) {
    const reason = String(error instanceof Error ? error.message : error).toUpperCase().slice(0, 60)
    if (reason.includes('TIMEOUT') || reason.includes('ABORT')) strikes?.record('openalex')
    structuredLog('WARN', 'backfill.unavailable', { error_code: reason })
    return { papers, failed: true }
  }
}