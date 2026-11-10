export type PaperSource = 'crossref' | 'openalex' | 'arxiv' | 'sample'
export type PaperStatus = 'unread' | 'read' | 'favorite' | 'excluded'
export type Paper = {
  key: string; id: string; title: string; abstract: string; authors: string[]
  year: number | null; doi: string | null; url: string; source: PaperSource
  status: PaperStatus; exclusionReason: string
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
