import type { Paper } from './paper.ts'
import { diagnoseCell, diagnoseMatrixPayload } from './diagnose.ts'

export { UNKNOWN } from './diagnose.ts'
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

export const MATRIX_VALIDATOR_VERSION = '3'
export function matrixCacheKey(
  papers: Paper[], columns: ComparisonColumn[], validator = MATRIX_VALIDATOR_VERSION,
): string {
  return JSON.stringify({
    validator,
    papers: papers.map(({ id, title, abstract }) => ({ id, title, abstract })),
    columns: columns.map(({ key, label }) => ({ key, label })),
  })
}

export function validateCell(input: unknown, source: string): MatrixCell {
  return diagnoseCell(input, source).cell
}

export function validateMatrixPayload(raw: unknown, papers: Paper[], columns: ComparisonColumn[]): ComparisonMatrix {
  return diagnoseMatrixPayload(raw, papers, columns).matrix
}
