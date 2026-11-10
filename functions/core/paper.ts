export type PaperSource = 'crossref' | 'openalex' | 'arxiv' | 'sample'
export type PaperStatus = 'unread' | 'read' | 'favorite' | 'excluded'
export type Paper = {
  key: string; id: string; title: string; abstract: string; authors: string[]
  year: number | null; doi: string | null; url: string; source: PaperSource
  status: PaperStatus; exclusionReason: string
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
  return typeof p.exclusionReason === 'string'
}

export function paperKey(paper: Pick<Paper, 'doi' | 'title'>): string {
  const doi = (paper.doi ?? '').trim().toLowerCase()
    .replace(/^https?:\/\/(?:dx\.)?doi\.org\//, '').replace(/^doi:\s*/, '')
  if (doi) return `doi:${doi}`
  const title = paper.title.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '')
  return title ? `title:${title}` : ''
}

function score(paper: Paper): number {
  return Number(Boolean(paper.abstract)) * 10000 + paper.abstract.length
    + Number(Boolean(paper.doi)) * 100 + paper.authors.length
}

export function mergePapers(papers: Paper[]): Paper[] {
  const merged = new Map<string, Paper>()
  for (const input of papers) {
    const key = paperKey(input)
    if (!key) continue
    const candidate = { ...input, key, title: input.title.trim(), abstract: input.abstract.trim() }
    const current = merged.get(key)
    if (!current || score(candidate) > score(current)) merged.set(key, candidate)
  }
  return [...merged.values()]
}
