export type PaperSource = 'crossref' | 'openalex' | 'arxiv' | 'sample'
export type PaperStatus = 'unread' | 'read' | 'favorite' | 'excluded'
export type Paper = {
  key: string; id: string; title: string; abstract: string; authors: string[]
  year: number | null; doi: string | null; url: string; source: PaperSource
  status: PaperStatus; exclusionReason: string
  /** Canonical DOI after cross-source merge (formal version preferred); absent on stored/input records. */
  preferred_doi?: string | null
  /** OpenAlex is_retracted; undefined means the source does not report it (unverified, not "clean"). */
  retracted?: boolean
  /** Cited-by count (OpenAlex cited_by_count / Crossref is-referenced-by-count); undefined = source silent. */
  citedBy?: number
  /** Venue / ISSN / type / OA from OpenAlex primary_location.source; undefined = source silent. */
  venue?: string | null
  issn?: string | null
  type?: string | null
  oa?: boolean
  /** OpenAlex field-normalized metrics (nightly); undefined = source silent, never 0. */
  fwci?: number | null
  percentile?: number | null
  citesByYear?: Array<{ year: number; count: number }>
  /** OpenAlex study_designs auto-labels; undefined = source silent. */
  designs?: string[]
  /** Crossref publisher / container-title context. */
  publisher?: string | null
  /** DOI of a Crossref update-to retraction notice; presence gates comparison like retraction. */
  retractionNotice?: string | null
}

export const PAPER_SOURCES: readonly PaperSource[] = ['crossref', 'openalex', 'arxiv', 'sample']
export const PAPER_STATUSES: readonly PaperStatus[] = ['unread', 'read', 'favorite', 'excluded']

function isHttpUrl(value: string): boolean {
  try {
    const url = new URL(value)
    return url.protocol === 'https:' || url.protocol === 'http:'
  } catch {
    return false
  }
}

/** Stored-shape gate (key included); the search transform in api.ts assigns keys later, so it cannot serve here. */
export function isPaper(value: unknown): value is Paper {
  if (typeof value !== 'object' || value === null) return false
  const p = value as Record<string, unknown>
  if (typeof p.key !== 'string') return false
  if (typeof p.id !== 'string' || p.id.trim() === '') return false
  if (typeof p.title !== 'string' || p.title.trim() === '') return false
  if (typeof p.abstract !== 'string') return false
  if (!Array.isArray(p.authors) || !p.authors.every(author => typeof author === 'string')) return false
  if (p.year !== null && !(typeof p.year === 'number' && Number.isInteger(p.year))) return false
  if (p.doi !== null && typeof p.doi !== 'string') return false
  if (typeof p.url !== 'string' || !isHttpUrl(p.url)) return false
  if (typeof p.source !== 'string' || !(PAPER_SOURCES as readonly string[]).includes(p.source)) return false
  if (typeof p.status !== 'string' || !(PAPER_STATUSES as readonly string[]).includes(p.status)) return false
  if (typeof p.exclusionReason !== 'string') return false
  if (p.citedBy !== undefined && !(typeof p.citedBy === 'number' && Number.isInteger(p.citedBy) && p.citedBy >= 0)) return false
  if (p.fwci !== undefined && p.fwci !== null && !(typeof p.fwci === 'number' && Number.isFinite(p.fwci))) return false
  if (p.percentile !== undefined && p.percentile !== null && !(typeof p.percentile === 'number' && p.percentile >= 0 && p.percentile <= 1)) return false
  if (p.oa !== undefined && typeof p.oa !== 'boolean') return false
  if (p.designs !== undefined && !(Array.isArray(p.designs) && p.designs.every(d => typeof d === 'string'))) return false
  if (p.citesByYear !== undefined && !(Array.isArray(p.citesByYear) && p.citesByYear.every(y => typeof y === 'object' && y !== null && typeof (y as { year?: unknown }).year === 'number' && typeof (y as { count?: unknown }).count === 'number'))) return false
  for (const field of ['venue', 'issn', 'type', 'publisher', 'retractionNotice'] as const) {
    const v = p[field]
    if (v !== undefined && v !== null && typeof v !== 'string') return false
  }
  return p.retracted === undefined || typeof p.retracted === 'boolean'
}

/** NFKC + lowercase + strip non-alphanumeric; the shared identity normalization for titles. */
function normalizedTitle(title: string): string {
  return title.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '')
}

export function paperKey(paper: Pick<Paper, 'doi' | 'title'>): string {
  const doi = (paper.doi ?? '').trim().toLowerCase()
    .replace(/^https?:\/\/(?:dx\.)?doi\.org\//, '').replace(/^doi:\s*/, '')
  if (doi) return `doi:${doi}`
  const title = normalizedTitle(paper.title)
  return title ? `title:${title}` : ''
}

function score(paper: Paper): number {
  return Number(Boolean(paper.abstract)) * 10000 + paper.abstract.length
    + Number(Boolean(paper.doi)) * 100 + paper.authors.length
}

/** Guard against over-merging: same title but years at least 2 apart stay separate (editorial/erratum). */
function yearGapForbidsMerge(a: Paper, b: Paper): boolean {
  if (a.year === null || b.year === null) return false // gap cannot be established; title match stands
  return Math.abs(a.year - b.year) >= 2
}

/** Conflicting formal DOIs identify different works; an arXiv side may still be the preprint of the formal record. */
function doiConflictForbidsMerge(a: Paper, b: Paper): boolean {
  const left = (a.doi ?? '').trim().toLowerCase()
  const right = (b.doi ?? '').trim().toLowerCase()
  if (left === '' || right === '' || left === right) return false
  return a.source !== 'arxiv' && b.source !== 'arxiv'
}

/** Formal (non-arxiv) DOI is the preferred citation; fall back to whichever DOI exists. */
function pickPreferredDoi(a: Paper, b: Paper): string | null {
  const formal = [a, b].find(p => p.source !== 'arxiv' && p.doi)
  return formal?.doi ?? a.doi ?? b.doi ?? null
}

/** Winner-takes-all (existing score rule) plus the canonical preferred_doi; no field-level merging. */
function combine(current: Paper, incoming: Paper): Paper {
  const winner = score(incoming) > score(current) ? incoming : current
  const other = winner === current ? incoming : current
  const retracted = current.retracted === true || incoming.retracted === true
  const citedBy = winner.citedBy ?? other.citedBy
  const retractionNotice = current.retractionNotice ?? incoming.retractionNotice ?? null
  return {
    ...winner, preferred_doi: pickPreferredDoi(current, incoming),
    ...(citedBy !== undefined ? { citedBy } : {}),
    ...(retracted ? { retracted: true } : {}),
    ...(retractionNotice !== null ? { retractionNotice } : {}),
    fwci: winner.fwci ?? other.fwci ?? null,
    percentile: winner.percentile ?? other.percentile ?? null,
    venue: winner.venue ?? other.venue ?? null,
    issn: winner.issn ?? other.issn ?? null,
    type: winner.type ?? other.type ?? null,
    publisher: winner.publisher ?? other.publisher ?? null,
    ...(winner.oa !== undefined ? { oa: winner.oa } : other.oa !== undefined ? { oa: other.oa } : {}),
    ...(winner.designs !== undefined ? { designs: winner.designs } : other.designs !== undefined ? { designs: other.designs } : {}),
    ...(winner.citesByYear !== undefined ? { citesByYear: winner.citesByYear } : other.citesByYear !== undefined ? { citesByYear: other.citesByYear } : {}),
  }
}

export function mergePapers(papers: Paper[]): Paper[] {
  const byKey = new Map<string, Paper>()
  const byTitle = new Map<string, Paper>()
  for (const input of papers) {
    const key = paperKey(input)
    if (!key) continue
    const candidate: Paper = {
      ...input, key,
      title: input.title.trim(),
      abstract: input.abstract.trim(),
      preferred_doi: input.preferred_doi ?? input.doi ?? null,
    }
    const current = byKey.get(key)
    if (current) {
      const merged = combine(current, candidate)
      byKey.set(key, merged)
      byTitle.set(normalizedTitle(merged.title), merged)
      continue
    }
    const titleNorm = normalizedTitle(candidate.title)
    const titleMatch = titleNorm ? byTitle.get(titleNorm) : undefined
    if (titleMatch && !yearGapForbidsMerge(titleMatch, candidate) && !doiConflictForbidsMerge(titleMatch, candidate)) {
      const merged = combine(titleMatch, candidate)
      byKey.set(titleMatch.key, merged)
      byKey.set(candidate.key, merged) // alias: same work, second DOI key
      byTitle.set(titleNorm, merged)
      continue
    }
    byKey.set(key, candidate)
    if (titleNorm) byTitle.set(titleNorm, candidate)
  }
  return [...new Set(byKey.values())]
}
