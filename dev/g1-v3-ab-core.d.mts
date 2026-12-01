export interface FrozenPaper { id: string; title: string; abstract: string }
export interface FrozenColumn { key: string; label: string }
export interface FrozenInput { query: string; papers: FrozenPaper[]; columns: FrozenColumn[] }
export interface AuditCell {
  id: string; column: string; value: string; evidence: string
  unknown: boolean; contiguous: boolean; attribution: unknown; extended: unknown[]
}
export interface AuditResult {
  pass: boolean; errors: string[]; filled: number; unknown: number; total: number
  macroPSpan: number; extendedMissing: number; cells: AuditCell[]
}
export interface Round {
  arm: string; round: number
  filled?: number; total?: number
  unknown?: number; modelCalls?: number; quotaBefore?: number; quotaAfter?: number
}
export interface Summary {
  complete: boolean; errors: string[]; rounds: Round[]
  macroA: number | null; macroB: number | null; delta: number | null; p2: boolean
}
export interface CostResult {
  pass: boolean; errors: string[]
  rounds: Array<Round & { expectedModelCalls: number; quotaDelta: number }>
}

export function frozenInputSha256(input: unknown): string
export function validateFrozenInput(input: unknown): { pass: boolean; errors: string[] }
export function auditMatrix(matrix: unknown, papers: FrozenPaper[], columns: FrozenColumn[]): AuditResult
export function expectedModelCalls(arm: string, unknown: number): number
export function summarizeRounds(rounds: Round[]): Summary
export function auditCost(rounds: Round[]): CostResult