import { MAX_COMPARE_PAPERS } from '../shared/config/limits.ts'
import { paperKey, type Paper } from './paper.ts'

/** One referenced work, reduced to the fields the citation explorer renders. */
export type CitationWork = {
  id: string
  title: string
  citedByCount: number
  year: number | null
  doi: string | null
  url: string
  /** Reconstructed abstract; empty when the source reports none (the compare pre-filter then drops it). */
  abstract?: string
  /** OpenAlex is_retracted; a retracted work is never offered for comparison. */
  retracted?: boolean
}

/** Lift a referenced work into a library Paper so it can be selected for comparison like any other. */
export function citationToPaper(work: CitationWork): Paper {
  return {
    key: paperKey({ doi: work.doi, title: work.title }),
    id: work.id, title: work.title, abstract: work.abstract ?? '', authors: [],
    year: work.year, doi: work.doi, url: work.url, source: 'openalex',
    status: 'unread', exclusionReason: '', retracted: work.retracted,
  }
}

/**
 * Dedupe by id (keeping the highest cited_by_count), drop idless/titleless/retracted records,
 * and sort by cited_by_count descending. Ties break on title so the order is deterministic.
 */
export function rankCitations(works: readonly CitationWork[]): CitationWork[] {
  const byId = new Map<string, CitationWork>()
  for (const work of works) {
    const id = work.id.trim()
    const title = work.title.trim()
    if (!id || !title || work.retracted === true) continue
    const citedByCount = Number.isFinite(work.citedByCount) ? Math.max(0, Math.trunc(work.citedByCount)) : 0
    const previous = byId.get(id)
    if (!previous || citedByCount > previous.citedByCount) {
      byId.set(id, { ...work, id, title, citedByCount })
    }
  }
  return [...byId.values()].sort((a, b) => b.citedByCount - a.citedByCount || a.title.localeCompare(b.title))
}

/**
 * Choose which ranked citations to add without exceeding the compare cap. Already-selected ids
 * are skipped and at most (max - selectedCount) works are returned, so the selection can never
 * grow past MAX_COMPARE_PAPERS through the citation explorer.
 */
export function selectCitationsToAdd(
  ranked: readonly CitationWork[],
  selectedIds: readonly string[],
  selectedCount: number,
  max: number = MAX_COMPARE_PAPERS,
): CitationWork[] {
  const slots = Math.max(0, max - Math.max(0, selectedCount))
  if (slots === 0) return []
  const seen = new Set(selectedIds)
  const chosen: CitationWork[] = []
  for (const work of ranked) {
    if (chosen.length >= slots) break
    if (seen.has(work.id)) continue
    seen.add(work.id)
    chosen.push(work)
  }
  return chosen
}