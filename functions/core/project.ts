import type { ComparisonColumn, ComparisonMatrix } from './matrix.ts'
import type { Paper, PaperSource } from './paper.ts'

export type Project = {
  schemaVersion: 1; id: string; title: string; query: string; mode: 'sample' | 'live'
  papers: Paper[]; seenKeys: string[]; columns: ComparisonColumn[]
  matrixCache: Record<string, ComparisonMatrix>; createdAt: string; updatedAt: string
  lastCheckedAt: string | null; lastCheckFailedSources: PaperSource[]
}

export const DEFAULT_COLUMNS: ComparisonColumn[] = [
  { key: 'method', label: '方法' }, { key: 'dataset', label: '数据' },
  { key: 'metric', label: '指标' }, { key: 'limitation', label: '局限' },
]

export function createProject(title: string, now = new Date().toISOString()): Project {
  return { schemaVersion: 1, id: crypto.randomUUID(), title, query: title, mode: 'live',
    papers: [], seenKeys: [], columns: DEFAULT_COLUMNS, matrixCache: {}, createdAt: now,
    updatedAt: now, lastCheckedAt: null, lastCheckFailedSources: [] }
}
