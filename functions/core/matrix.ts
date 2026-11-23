import type { Paper } from './paper.ts'
import { boundaryHas, latinTokens, numericTokens, QUANTIFIERS } from './attribution.ts'

export const UNKNOWN = '未知'
export type ComparisonColumn = { key: string; label: string }
export type MatrixCell = { value: string; evidence: string }
export type ComparisonMatrix = {
  columns: ComparisonColumn[]
  rows: Array<{ id: string; title: string; cells: Record<string, MatrixCell> }>
  filled: number; total: number; unknown: number
}

export function isComparisonColumn(value: unknown): value is ComparisonColumn {
  if (typeof value !== 'object' || value === null) return false
  const column = value as Record<string, unknown>
  return typeof column.key === 'string' && typeof column.label === 'string'
}

function isMatrixCell(value: unknown): value is MatrixCell {
  if (typeof value !== 'object' || value === null) return false
  const cell = value as Record<string, unknown>
  return typeof cell.value === 'string' && typeof cell.evidence === 'string'
}

/** Structural gate for a restored cache value; cell evidence is re-validated separately on display (F6). */
export function isComparisonMatrix(value: unknown): value is ComparisonMatrix {
  if (typeof value !== 'object' || value === null) return false
  const matrix = value as Record<string, unknown>
  if (!Array.isArray(matrix.columns) || !matrix.columns.every(isComparisonColumn)) return false
  if (!Array.isArray(matrix.rows)) return false
  for (const row of matrix.rows) {
    if (typeof row !== 'object' || row === null) return false
    const item = row as Record<string, unknown>
    if (typeof item.id !== 'string' || typeof item.title !== 'string') return false
    if (typeof item.cells !== 'object' || item.cells === null || Array.isArray(item.cells)) return false
    if (!Object.values(item.cells).every(isMatrixCell)) return false
  }
  return typeof matrix.filled === 'number' && typeof matrix.total === 'number' && typeof matrix.unknown === 'number'
}

export const MATRIX_VALIDATOR_VERSION = '2'
export function matrixCacheKey(
  papers: Paper[], columns: ComparisonColumn[], validator = MATRIX_VALIDATOR_VERSION,
): string {
  return JSON.stringify({
    validator,
    papers: papers.map(({ id, title, abstract }) => ({ id, title, abstract })),
    columns: columns.map(({ key, label }) => ({ key, label })),
  })
}

const NO_CONTENT = ['未提供', '没有提供', '未提及', '未说明', '未给出', '原文未', 'not provided', '未报告']
const norm = (text: string) => text.replace(/\s+/g, ' ').trim()

/** E1/E2 (survey R9): numbers and quantifiers must live in the CITED span, with numeric boundaries
 *  (paper-qa name_in_text pattern); latin names may still come from anywhere in title+abstract. */
function unsupported(answer: string, source: string, evidence: string): boolean {
  const span = norm(evidence)
  if (numericTokens(answer).some(token => !boundaryHas(span, token))) return true
  if (QUANTIFIERS.some(q => answer.includes(q) && !evidence.includes(q))) return true
  return latinTokens(answer).some(token => !norm(source).includes(token))
}

export function validateCell(input: unknown, source: string): MatrixCell {
  if (!input || typeof input !== 'object') return { value: UNKNOWN, evidence: '' }
  const value = input as Record<string, unknown>
  if (typeof value.answer !== 'string' || typeof value.evidence !== 'string') return { value: UNKNOWN, evidence: '' }
  const answer = value.answer.trim()
  const evidence = value.evidence.trim()
  if (!answer || answer === UNKNOWN || NO_CONTENT.some(text => answer.includes(text))) return { value: UNKNOWN, evidence: '' }
  if (answer.length > 160 || evidence.length > 220 || !evidence) return { value: UNKNOWN, evidence: '' }
  if (!norm(source).includes(norm(evidence)) || unsupported(answer, source, evidence)) return { value: UNKNOWN, evidence: '' }
  return { value: answer, evidence }
}

export function validateMatrixPayload(raw: unknown, papers: Paper[], columns: ComparisonColumn[]): ComparisonMatrix {
  const items = Array.isArray(raw) ? raw
    : raw && typeof raw === 'object' && Array.isArray((raw as { items?: unknown }).items)
      ? (raw as { items: unknown[] }).items : []
  // The model may emit one object per (paper, column) instead of one object per paper.
  // Merge same-id objects so no column is silently dropped; rows still come only from
  // input papers, so unknown ids remain excluded.
  const byId = new Map<string, Record<string, unknown>>()
  for (const item of items.filter(item => item && typeof item === 'object')) {
    const id = String((item as { id?: unknown }).id ?? '')
    const prev = byId.get(id)
    byId.set(id, prev ? { ...prev, ...(item as Record<string, unknown>) } : (item as Record<string, unknown>))
  }
  let filled = 0
  const rows = papers.map(paper => {
    const item = byId.get(paper.id) as Record<string, unknown> | undefined
    const cells: Record<string, MatrixCell> = {}
    for (const column of columns) {
      cells[column.key] = validateCell(item?.[column.key], `${paper.title}\n${paper.abstract}`)
      if (cells[column.key].value !== UNKNOWN) filled += 1
    }
    return { id: paper.id, title: paper.title, cells }
  })
  const total = papers.length * columns.length
  return { columns, rows, filled, total, unknown: total - filled }
}
