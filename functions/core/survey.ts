import { UNKNOWN, validateCell, type ComparisonMatrix } from './matrix.ts'
import { unsupportedReason } from './diagnose.ts'
import type { Paper } from './paper.ts'

export type SurveyClaim = {
  columnKey: string; columnLabel: string; paperId: string; title: string
  value: string; evidence: string; status: 'evidence' | 'unknown'
}

/**
 * Every claim is re-validated against the paper abstract through the production validateCell, so a
 * cell without contiguous original-text evidence is forced to UNKNOWN. No fabricated claim can carry
 * 'evidence'; the survey draft is a skeleton of verified claims plus explicit unknowns, not free prose.
 */
export function buildSurveyClaims(matrix: ComparisonMatrix, papers: Paper[]): SurveyClaim[] {
  const byId = new Map(papers.map(paper => [paper.id, paper]))
  const claims: SurveyClaim[] = []
  for (const row of matrix.rows) {
    const paper = byId.get(row.id)
    if (paper === undefined) continue
    for (const column of matrix.columns) {
      const original = row.cells[column.key]
      const cell = validateCell(original && { answer: original.value, evidence: original.evidence }, paper.abstract)
      const unknown = cell.value === UNKNOWN
      claims.push({
        columnKey: column.key, columnLabel: column.label, paperId: row.id, title: row.title,
        value: cell.value, evidence: unknown ? '' : cell.evidence,
        status: unknown ? 'unknown' : 'evidence',
      })
    }
  }
  return claims
}

export type SurveySupport = { paperId: string; span: string }
export type RawSurveySentence = { text: string; support: SurveySupport[] }
export type SurveySentence = { text: string; support: SurveySupport[]; status: 'evidence' | 'speculation' }

const norm = (text: string) => text.replace(/\s+/g, ' ').trim()

/** Prose-level evidence-or-speculation invariant: a survey sentence is 'evidence' only if at least
 *  one support span is a contiguous substring of the cited abstract; fabricated spans are dropped. */
export function packSurveyProse(raw: RawSurveySentence[], papers: Paper[]): SurveySentence[] {
  const byId = new Map(papers.map(paper => [paper.id, paper]))
  return raw.map(sentence => {
    const support = sentence.support.filter(item => {
      const paper = byId.get(item.paperId)
      const span = norm(item.span)
      return paper !== undefined && span !== '' && norm(paper.abstract).includes(span)
        && unsupportedReason(sentence.text, paper.abstract, span) === null
    })
    return { text: sentence.text, support, status: support.length > 0 ? 'evidence' : 'speculation' }
  })
}