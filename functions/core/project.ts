import type { ComparisonColumn, ComparisonMatrix } from './matrix.ts'
import type { DecisionEntry } from './decision-log.ts'
import type { CompareDraft } from './draft-resume.ts'
import type { ConversationTurn } from './conversation.ts'
import type { Paper, PaperSource } from './paper.ts'
import type { ScreeningDecision } from './screening.ts'

export type Project = {
  schemaVersion: 1; id: string; title: string; query: string; mode: 'sample' | 'live'
  papers: Paper[]; seenKeys: string[]; columns: ComparisonColumn[]
  screeningHistory?: ScreeningDecision[]
  matrixCache: Record<string, ComparisonMatrix>; createdAt: string; updatedAt: string
  lastCheckedAt: string | null; lastCheckFailedSources: PaperSource[]
  /** An unfinished query survives project switches without becoming a successful search. */
  pendingQuery?: string
  /** G6 decision ring; absent on projects written before it existed. */
  decisions?: DecisionEntry[]
  /** U2: an interrupted comparison that tomorrow's run can continue. */
  draft?: CompareDraft
  /** Persistent multi-turn mentor conversation; absent on projects written before it existed. */
  turns?: ConversationTurn[]
  /** Per-paper sentence annotations (paperKey -> sentenceIndex -> note); human-authored, local-only. */
  annotations?: Record<string, Record<number, string>>
  /** Per-paper sentence annotation category (paperKey -> sentenceIndex -> category id). */
  annotationCats?: Record<string, Record<number, string>>
}

export const DEFAULT_COLUMNS: ComparisonColumn[] = [
  { key: 'method', label: '方法' }, { key: 'dataset', label: '数据' },
  { key: 'metric', label: '指标' }, { key: 'limitation', label: '局限' },
]

/** Review preset (robvis domain templates): cross-discipline reading questions, not custom slots. */
export const REVIEW_PRESET: ComparisonColumn[] = [
  { key: 'review_data', label: '测试数据' },
  { key: 'review_control', label: '对照与样本' },
  { key: 'review_causal', label: '因果强度' },
  { key: 'review_transfer', label: '可迁移条件' },
]

export function createProject(title: string, now = new Date().toISOString()): Project {
  return { schemaVersion: 1, id: crypto.randomUUID(), title, query: title, mode: 'live',
    papers: [], seenKeys: [], columns: DEFAULT_COLUMNS, matrixCache: {}, createdAt: now,
    updatedAt: now, lastCheckedAt: null, lastCheckFailedSources: [] }
}
