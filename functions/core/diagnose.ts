import { boundaryHas, latinTokens, numericTokens, QUANTIFIERS } from './attribution.ts'

export const UNKNOWN = '未知'

export type DiagnosticColumn = { key: string; label: string }
export type DiagnosticPaper = { id: string; title: string; abstract: string }
export type DiagnosticCell = { value: string; evidence: string }
export type DiagnosticMatrix = {
  columns: DiagnosticColumn[]
  rows: Array<{ id: string; title: string; cells: Record<string, DiagnosticCell> }>
  filled: number
  total: number
  unknown: number
}

export type CellRejectionReason =
  | 'bad_shape'
  | 'abstained'
  | 'no_content_phrase'
  | 'answer_too_long'
  | 'evidence_too_long'
  | 'evidence_empty'
  | 'evidence_not_substring'
  | 'number_not_in_span'
  | 'quantifier_not_in_span'
  | 'negation_not_in_span'
  | 'latin_not_in_source'

export type MatrixRejectionReason = 'paper_id_not_found' | 'column_key_absent'
export type DiagnosisReason = CellRejectionReason | MatrixRejectionReason

export type DiagnosedCell = {
  cell: DiagnosticCell
  reason: DiagnosisReason | null
  answerLen: number
  evidenceLen: number
  /** B1: original-abstract character span of the accepted evidence; null when rejected. */
  spanStart: number | null
  spanEnd: number | null
}

export type DiagnosedMatrixCell = DiagnosedCell & {
  paperId: string
  columnKey: string
  evidenceInAbstract: boolean
  evidenceInTitle: boolean
}

export const DIAGNOSIS_GROUPS = {
  format: ['paper_id_not_found', 'column_key_absent', 'bad_shape'],
  fidelity: ['evidence_not_substring', 'number_not_in_span', 'quantifier_not_in_span', 'negation_not_in_span', 'latin_not_in_source'],
  abstention: ['abstained', 'no_content_phrase'],
  length: ['answer_too_long', 'evidence_too_long'],
  other: ['evidence_empty'],
} as const satisfies Record<string, readonly DiagnosisReason[]>

export type DiagnosisGroup = keyof typeof DIAGNOSIS_GROUPS

const NO_CONTENT = ['未提供', '没有提供', '未提及', '未说明', '未给出', '原文未', 'not provided', '未报告']
const norm = (text: string) => text.replace(/\s+/g, ' ').trim()

/** B1: locate evidence in the ORIGINAL abstract (whitespace-flexible, contiguous tokens). */
export function evidenceSpan(source: string, evidence: string): { start: number; end: number } | null {
  const trimmed = evidence.trim()
  if (trimmed === '') return null
  const tokens = trimmed.split(/\s+/u).map(token => token.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  const match = source.match(new RegExp(tokens.join('\\s+'), 'u'))
  if (match === null || match.index === undefined) return null
  return { start: match.index, end: match.index + match[0].length }
}

const NEGATIONS = ['无法', '不能', '不可', '没有', '未能', '失败', '相反', '不存在', '不支持']

/** A conservative lower bound on entailment: numeric/quantifier/negation/latin tokens in the answer
 *  must be present in the cited span/source. Paraphrase is not covered; callers downgrade to speculation. */
export function unsupportedReason(answer: string, source: string, evidence: string): CellRejectionReason | null {
  const span = norm(evidence)
  if (numericTokens(answer).some(token => !boundaryHas(span, token))) return 'number_not_in_span'
  if (QUANTIFIERS.some(q => answer.includes(q) && !evidence.includes(q))) return 'quantifier_not_in_span'
  if (NEGATIONS.some(n => answer.includes(n) && !evidence.includes(n))) return 'negation_not_in_span'
  if (latinTokens(answer).some(token => !norm(source).includes(token))) return 'latin_not_in_source'
  return null
}

export function diagnoseCell(input: unknown, source: string): DiagnosedCell {
  if (!input || typeof input !== 'object') {
    return { cell: { value: UNKNOWN, evidence: '' }, reason: 'bad_shape', answerLen: 0, evidenceLen: 0, spanStart: null, spanEnd: null }
  }
  const value = input as Record<string, unknown>
  if (typeof value.answer !== 'string' || typeof value.evidence !== 'string') {
    return {
      cell: { value: UNKNOWN, evidence: '' },
      reason: 'bad_shape',
      answerLen: typeof value.answer === 'string' ? value.answer.length : 0,
      evidenceLen: typeof value.evidence === 'string' ? value.evidence.length : 0,
      spanStart: null,
      spanEnd: null,
    }
  }
  const answer = value.answer.trim()
  const evidence = value.evidence.trim()
  const rejected = (reason: CellRejectionReason): DiagnosedCell => ({
    cell: { value: UNKNOWN, evidence: '' }, reason, answerLen: answer.length, evidenceLen: evidence.length,
    spanStart: null, spanEnd: null,
  })
  if (!answer || answer === UNKNOWN) return rejected('abstained')
  if (NO_CONTENT.some(text => answer.includes(text))) return rejected('no_content_phrase')
  if (answer.length > 160) return rejected('answer_too_long')
  if (evidence.length > 220) return rejected('evidence_too_long')
  if (!evidence) return rejected('evidence_empty')
  if (!norm(source).includes(norm(evidence))) return rejected('evidence_not_substring')
  const unsupported = unsupportedReason(answer, source, evidence)
  if (unsupported) return rejected(unsupported)
  const span = evidenceSpan(source, evidence)
  return {
    cell: { value: answer, evidence }, reason: null, answerLen: answer.length, evidenceLen: evidence.length,
    spanStart: span?.start ?? null, spanEnd: span?.end ?? null,
  }
}

export function diagnosisGroup(reason: DiagnosisReason): DiagnosisGroup {
  for (const [group, reasons] of Object.entries(DIAGNOSIS_GROUPS)) {
    if ((reasons as readonly DiagnosisReason[]).includes(reason)) return group as DiagnosisGroup
  }
  throw new Error(`unclassified diagnosis reason: ${reason}`)
}

export function diagnoseMatrixPayload(
  raw: unknown,
  papers: DiagnosticPaper[],
  columns: DiagnosticColumn[],
): { matrix: DiagnosticMatrix; diagnoses: DiagnosedMatrixCell[] } {
  const items = Array.isArray(raw) ? raw
    : raw && typeof raw === 'object' && Array.isArray((raw as { items?: unknown }).items)
      ? (raw as { items: unknown[] }).items : []
  const byId = new Map<string, Record<string, unknown>>()
  for (const item of items.filter(item => item && typeof item === 'object')) {
    const id = String((item as { id?: unknown }).id ?? '')
    const prev = byId.get(id)
    byId.set(id, prev ? { ...prev, ...(item as Record<string, unknown>) } : (item as Record<string, unknown>))
  }
  let filled = 0
  const diagnoses: DiagnosedMatrixCell[] = []
  const rows = papers.map(paper => {
    const item = byId.get(paper.id)
    const cells: Record<string, DiagnosticCell> = {}
    for (const column of columns) {
      const input = item?.[column.key]
      const diagnosed = diagnoseCell(input, paper.abstract)
      if (item === undefined) diagnosed.reason = 'paper_id_not_found'
      else if (input === undefined) diagnosed.reason = 'column_key_absent'
      cells[column.key] = diagnosed.cell
      if (diagnosed.cell.value !== UNKNOWN) filled += 1
      const evidence = typeof (input as { evidence?: unknown } | null)?.evidence === 'string'
        ? (input as { evidence: string }).evidence.trim() : ''
      diagnoses.push({
        ...diagnosed,
        paperId: paper.id,
        columnKey: column.key,
        evidenceInAbstract: evidence !== '' && typeof paper.abstract === 'string'
          && norm(paper.abstract).includes(norm(evidence)),
        evidenceInTitle: evidence !== '' && typeof paper.title === 'string'
          && norm(paper.title).includes(norm(evidence)),
      })
    }
    return { id: paper.id, title: paper.title, cells }
  })
  const total = papers.length * columns.length
  return {
    matrix: { columns, rows, filled, total, unknown: total - filled },
    diagnoses,
  }
}
