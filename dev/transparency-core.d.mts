export type TransparencySource = { path?: string; text?: string; value?: unknown; kind?: string; mode?: string; name?: string }
export type TransparencyRound = {
  stamp: string
  kind: string
  filled: number
  total: number
  unknown: number
  rate: number
  receipt: string
  evidencePath: string
  roundId: string
  receiptLocation: string
}
export type TransparencyRange = {
  rounds: number
  minRate: number
  maxRate: number
  minReceipt: string
  maxReceipt: string
}
export type TransparencyAudit = {
  corpusFiles: number
  cells: number
  filled: number
  verdictDifferences: number
  rejectedByCurrentGate: number
  rejectionGroups?: Record<string, number>
  spanCovered?: number
  artefact: string
}
export type HonestySummary = {
  cells: number
  filled: number
  unknown: number
  unknownRate: number
  rejectedByCurrentGate: number
  rejectionGroups: Record<string, number>
  spanCovered: number
  spanCoverage: number
}
export declare const SAMPLE_KIND: string
export declare const MEASURED_KIND: string
export declare const RECEIPT_RE: RegExp
export declare function collectRounds(sources: TransparencySource[]): TransparencyRound[]
export declare function deriveRange(rows: TransparencyRound[]): TransparencyRange | null
export declare function fillRateSentence(range: TransparencyRange | null): string
export declare function auditLayerSentence(audit: TransparencyAudit | null): string
export declare function honestySummary(audit: TransparencyAudit | null): HonestySummary | null
export declare function selectAuditAt<T extends { generatedAt?: string; stamp?: string }>(audits: T[], generatedAt: string): T
export declare function emptyAbstractBackfill(acceptances: Array<{ dir: string; value?: unknown }>): { emptyAbstractsCloud: number | null; note: string }
export declare function validateEvidencePaths(rows: Array<{ evidencePath?: string; path?: string }>, exists: (path: string) => boolean): string[]
export declare function buildPayload(input: {
  rounds: TransparencyRound[]
  range: TransparencyRange | null
  audit?: TransparencyAudit | null
  gateVersion: string
  quota: { dailyCompareLimit: number; failClosed: boolean; sourceTimeoutMs: number }
  recall?: { meanRecall: { baseline: { r1: number; r2: number; r4: number }; bm25: { r1: number; r2: number; r4: number } }; provenance: string } | null
  recallProvenance?: string
  retraction?: { source: string; crossref: string; action: string }
  backfill: { source: string; emptyAbstractsCloud: number | null; note: string }
  evidencePack?: string
}): {
  generatedAt: string
  gateVersion: string
  quota: { dailyCompareLimit: number; failClosed: boolean; sourceTimeoutMs: number }
  fillRateTable: TransparencyRound[]
  fillRateRange: {
    measuredRounds: number
    minRate: number
    maxRate: number
    minReceipt: string
    maxReceipt: string
    note: string
  } | null
  auditLayer: TransparencyAudit | null
  honesty: HonestySummary | null
  recall: { baseline: { r1: number; r2: number; r4: number }; bm25: { r1: number; r2: number; r4: number } } | null
  recallProvenance: string
  retraction: { source: string; crossref: string; action: string }
  backfill: { source: string; emptyAbstractsCloud: number | null; note: string }
  knownLimitations: string[]
  evidencePack: string
}
