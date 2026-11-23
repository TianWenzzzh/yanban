import { UNKNOWN, type ComparisonMatrix } from './matrix.ts'
import type { VerifyTarget } from '../providers/glm.ts'

/** U2: what a quota-exhausted session leaves behind so tomorrow's run can continue it. */
export type CompareDraft = { query: string; selection: string[]; columnKeys: string[]; columnLabels?: string[]; at: string }

export function isCompareDraft(value: unknown): value is CompareDraft {
  if (typeof value !== 'object' || value === null) return false
  const draft = value as Record<string, unknown>
  return typeof draft.query === 'string'
    && Array.isArray(draft.selection) && draft.selection.every(key => typeof key === 'string')
    && Array.isArray(draft.columnKeys) && draft.columnKeys.every(key => typeof key === 'string')
    && (draft.columnLabels === undefined || (Array.isArray(draft.columnLabels)
      && draft.columnLabels.length === draft.columnKeys.length
      && draft.columnLabels.every(label => typeof label === 'string')))
    && typeof draft.at === 'string'
}

/**
 * Resume merges by cell: a cell that was already verified keeps its answer and evidence, and only
 * the unknown cells take the new run's result. A blind overwrite would silently drop verified work.
 */
export function mergeMatrices(previous: ComparisonMatrix | undefined, next: ComparisonMatrix): ComparisonMatrix {
  if (previous === undefined) return next
  const before = new Map(previous.rows.map(row => [row.id, row]))
  let filled = 0
  const rows = next.rows.map(row => {
    const old = before.get(row.id)
    const cells: ComparisonMatrix['rows'][number]['cells'] = {}
    for (const [key, cell] of Object.entries(row.cells)) {
      const kept = old?.cells[key]
      cells[key] = kept !== undefined && kept.value !== UNKNOWN ? kept : cell
      if (cells[key].value !== UNKNOWN) filled += 1
    }
    return { ...row, cells }
  })
  const total = rows.length * next.columns.length
  return { ...next, rows, filled, total, unknown: total - filled }
}

/** G1: exactly the still-unknown cells, per paper, in column order. */
export function unknownTargets(matrix: ComparisonMatrix): VerifyTarget[] {
  const targets: VerifyTarget[] = []
  for (const row of matrix.rows) {
    const columnKeys = matrix.columns
      .filter(column => row.cells[column.key] === undefined || row.cells[column.key].value === UNKNOWN)
      .map(column => column.key)
    if (columnKeys.length > 0) targets.push({ id: row.id, columnKeys })
  }
  return targets
}

/**
 * G1 merge: a verify patch may only fill cells that are still unknown. Verified cells and columns
 * absent from the patch are preserved verbatim, so a second call can never overwrite evidence.
 */
export function mergeCellPatch(previous: ComparisonMatrix, patch: ComparisonMatrix): ComparisonMatrix {
  const patchRows = new Map(patch.rows.map(row => [row.id, row]))
  let filled = 0
  const rows = previous.rows.map(row => {
    const incoming = patchRows.get(row.id)
    const cells: ComparisonMatrix['rows'][number]['cells'] = {}
    for (const column of previous.columns) {
      const current = row.cells[column.key]
      const offered = incoming?.cells[column.key]
      const keep = current !== undefined && current.value !== UNKNOWN
      cells[column.key] = keep || offered === undefined || offered.value === UNKNOWN ? current : offered
      if (cells[column.key] !== undefined && cells[column.key].value !== UNKNOWN) filled += 1
    }
    return { ...row, cells }
  })
  const total = rows.length * previous.columns.length
  return { ...previous, rows, filled, total, unknown: total - filled }
}