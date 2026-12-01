import { buildSurveyClaims, type SurveyClaim } from './survey.ts'
import { packDirections, type Direction, type RawDirection } from './directions.ts'
import { UNKNOWN, type ComparisonMatrix } from './matrix.ts'
import type { Paper } from './paper.ts'

export type AssistantCounts = {
  evidenceClaims: number; unknownClaims: number
  evidenceDirections: number; speculationDirections: number
}
export type AssistantDraft = { survey: SurveyClaim[]; directions: Direction[]; counts: AssistantCounts }

/**
 * Deterministic, zero-model assistant backbone. Survey claims are re-validated against abstracts;
 * research directions are derived from the limitation column — an evidenced limitation becomes a
 * grounded gap, an unknown limitation becomes an explicitly-marked speculation (open question).
 * A fabricated limitation span is demoted to speculation by packDirections, never promoted to fact.
 */
export function buildAssistantDraft(matrix: ComparisonMatrix, papers: Paper[]): AssistantDraft {
  const survey = buildSurveyClaims(matrix, papers)
  const byId = new Map(papers.map(paper => [paper.id, paper]))
  const limitColumns = matrix.columns.filter(column => /局限|limitation/iu.test(column.label))
  const raw: RawDirection[] = []
  for (const row of matrix.rows) {
    const paper = byId.get(row.id)
    if (paper === undefined) continue
    for (const column of limitColumns) {
      const cell = row.cells[column.key]
      if (!cell) continue
      if (cell.value !== UNKNOWN && cell.evidence !== '') {
        raw.push({
          id: `${row.id}-${column.key}`, title: `${paper.title}：${cell.value}`,
          gap: cell.value, support: [{ paperId: row.id, span: cell.evidence }],
        })
      } else {
        raw.push({
          id: `${row.id}-${column.key}`, title: `${paper.title} 的${column.label}尚不明确`,
          gap: '摘要未给出，需进一步检索', support: [],
        })
      }
    }
  }
  const directions = packDirections(raw, papers)
  return {
    survey, directions,
    counts: {
      evidenceClaims: survey.filter(claim => claim.status === 'evidence').length,
      unknownClaims: survey.filter(claim => claim.status === 'unknown').length,
      evidenceDirections: directions.filter(direction => direction.status === 'evidence').length,
      speculationDirections: directions.filter(direction => direction.status === 'speculation').length,
    },
  }
}