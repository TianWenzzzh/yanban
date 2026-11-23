import { paperKey, type Paper } from './paper.ts'
import type { Project } from './project.ts'

export type ScreeningDecision = Pick<Paper, 'id' | 'source' | 'doi' | 'status' | 'exclusionReason'>

function doiKey(doi: string | null) {
  return paperKey({ doi, title: '' })
}

function sameRecord(a: ScreeningDecision, b: ScreeningDecision) {
  const left = doiKey(a.doi)
  const right = doiKey(b.doi)
  if (left && right) return left === right
  return a.source === b.source && a.id === b.id
}

export function retainScreening(project: Project, results: Paper[]): Pick<Project, 'papers' | 'screeningHistory'> {
  if (project.mode === 'sample') return { papers: results, screeningHistory: undefined }
  const previous: ScreeningDecision[] = [...project.papers, ...(project.screeningHistory ?? [])]
  const consumed = new Set<ScreeningDecision>()
  const papers = results.map(paper => {
    const matches = previous.filter(record => sameRecord(record, paper))
    for (const record of matches) consumed.add(record)
    const decision = matches[0]
    return decision === undefined ? paper : { ...paper, status: decision.status, exclusionReason: decision.exclusionReason }
  })
  const history = previous
    .filter(record => !consumed.has(record) && record.status !== 'unread')
    .map(({ id, source, doi, status, exclusionReason }) => ({ id, source, doi, status, exclusionReason }))
  return { papers, screeningHistory: history.length === 0 ? undefined : history }
}

/** PRISMA-style box counts with asreview's unlabeled-by-subtraction arithmetic. Dedup happens in the
 *  server merge, so no duplicate count is invented here (honest deviation from the PRISMA template). */
export type ScreeningCounts = {
  identified: number
  screened: number
  included: number
  excluded: { reason: string; n: number }[]
  unlabeled: number
}

export function screeningCounts(papers: Paper[]): ScreeningCounts {
  const included = papers.filter(p => p.status === 'read' || p.status === 'favorite').length
  const excludedPapers = papers.filter(p => p.status === 'excluded')
  const byReason = new Map<string, number>()
  for (const p of excludedPapers) {
    const reason = p.exclusionReason === '' ? '未填理由' : p.exclusionReason
    byReason.set(reason, (byReason.get(reason) ?? 0) + 1)
  }
  const identified = papers.length
  return {
    identified,
    screened: included + excludedPapers.length,
    included,
    excluded: [...byReason.entries()].map(([reason, n]) => ({ reason, n })),
    unlabeled: identified - included - excludedPapers.length,
  }
}