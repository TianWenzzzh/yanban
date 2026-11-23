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

/** Formal (non-arxiv) DOI is the preferred citation; fall back to whichever DOI exists. */
function pickPreferredDoi(a: Paper, b: Paper): string | null {
  const formal = [a, b].find(p => p.source !== 'arxiv' && p.doi)
  return formal?.doi ?? a.doi ?? b.doi ?? null
}

/** Winner-takes-all (existing score rule) plus the canonical preferred_doi; no field-level merging. */
function combine(current: Paper, incoming: Paper): Paper {
  const winner = score(incoming) > score(current) ? incoming : current
  const retracted = current.retracted === true || incoming.retracted === true
  return { ...winner, preferred_doi: pickPreferredDoi(current, incoming), ...(retracted ? { retracted: true } : {}) }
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
    if (titleMatch && !yearGapForbidsMerge(titleMatch, candidate)) {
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
