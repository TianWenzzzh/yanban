import type { Paper } from './paper'

export const UNKNOWN = '未知'
export type ComparisonColumn = { key: string; label: string }
export type MatrixCell = { value: string; evidence: string }
export type ComparisonMatrix = {
  columns: ComparisonColumn[]
  rows: Array<{ id: string; title: string; cells: Record<string, MatrixCell> }>
  filled: number; total: number; unknown: number
}

export const MATRIX_VALIDATOR_VERSION = '1'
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

function unsupported(answer: string, source: string): boolean {
  const tokens = answer.match(/\d+(?:[.,]\d+)?|[A-Za-z][A-Za-z0-9+._-]{1,}/g) ?? []
  return tokens.some(token => !source.includes(token))
}

export function validateCell(input: unknown, source: string): MatrixCell {
  if (!input || typeof input !== 'object') return { value: UNKNOWN, evidence: '' }
  const value = input as Record<string, unknown>
  if (typeof value.answer !== 'string' || typeof value.evidence !== 'string') return { value: UNKNOWN, evidence: '' }
  const answer = value.answer.trim()
  const evidence = value.evidence.trim()
  if (!answer || answer === UNKNOWN || NO_CONTENT.some(text => answer.includes(text))) return { value: UNKNOWN, evidence: '' }
  if (answer.length > 160 || evidence.length > 220 || !evidence) return { value: UNKNOWN, evidence: '' }
  if (!norm(source).includes(norm(evidence)) || unsupported(answer, source)) return { value: UNKNOWN, evidence: '' }
  return { value: answer, evidence }
}

export function validateMatrixPayload(raw: unknown, papers: Paper[], columns: ComparisonColumn[]): ComparisonMatrix {
  const items = Array.isArray(raw) ? raw
    : raw && typeof raw === 'object' && Array.isArray((raw as { items?: unknown }).items)
      ? (raw as { items: unknown[] }).items : []
  const byId = new Map(items.filter(item => item && typeof item === 'object')
    .map(item => [String((item as { id?: unknown }).id ?? ''), item]))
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
