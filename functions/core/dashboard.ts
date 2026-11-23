import type { ComparisonMatrix } from './matrix.ts'
import { UNKNOWN } from './matrix.ts'
import type { Project } from './project.ts'

export type DashboardStats = {
  paperCount: number
  sources: Array<{ name: string; count: number }>
  filled: number
  total: number
  fillRate: number | null
  exclusions: Array<{ reason: string; count: number }>
  retractedCount: number
  noAbstractCount: number
}

/** T16 V1: every number is derived from the live project/matrix; nothing is stored or fetched. */
export function dashboardStats(project: Project, matrix: ComparisonMatrix | null): DashboardStats {
  const sourceNames = ['crossref', 'openalex', 'arxiv', 'sample'] as const
  const sources = sourceNames
    .map(name => ({ name, count: project.papers.filter(p => p.source === name).length }))
    .filter(entry => entry.count > 0)
  const exclusions = new Map<string, number>()
  for (const paper of project.papers) {
    if (paper.status === 'excluded') {
      const reason = paper.exclusionReason.trim() === '' ? '（未填理由）' : paper.exclusionReason.trim()
      exclusions.set(reason, (exclusions.get(reason) ?? 0) + 1)
    }
  }
  const filled = matrix ? matrix.filled : 0
  const total = matrix ? matrix.total : 0
  return {
    paperCount: project.papers.length,
    sources,
    filled,
    total,
    fillRate: total > 0 ? filled / total : null,
    exclusions: [...exclusions].map(([reason, count]) => ({ reason, count })),
    retractedCount: project.papers.filter(p => p.retracted === true).length,
    noAbstractCount: project.papers.filter(p => p.abstract === '').length,
  }
}

export const UNKNOWN_CELL = UNKNOWN