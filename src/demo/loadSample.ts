import { matrixCacheKey, validateMatrixPayload } from '../../functions/core/matrix'
import { paperKey, type Paper } from '../../functions/core/paper'
import { DEFAULT_COLUMNS, type Project } from '../../functions/core/project'
import snapshot from './papers.json'
import payload from './sample-matrix.json'
import crossSnapshot from './papers-cross.json'
import crossPayload from './sample-matrix-cross.json'
import retractSnapshot from './papers-retract.json'
import retractPayload from './sample-matrix-retract.json'

export type PresetId = 'reasoning' | 'cross' | 'retract'

export const PRESETS: Array<{ id: PresetId; label: string; hint: string }> = [
  { id: 'reasoning', label: '推理 agents', hint: '推理、反思与工具使用' },
  { id: 'cross', label: '跨学科迁移', hint: '化学 × 机器学习' },
  { id: 'retract', label: '撤稿警示', hint: '含 1 篇已撤稿（禁选）' },
]

type Snapshot = { fetchedAt: string; papers: Array<Record<string, unknown>> }

function build(id: string, title: string, query: string, snap: Snapshot, matrixPayload: unknown): Project {
  const papers: Paper[] = snap.papers.map(paper => ({
    ...(paper as object),
    key: paperKey(paper as never),
    source: 'sample',
    status: 'unread',
    exclusionReason: '',
  })) as Paper[]
  const columns = DEFAULT_COLUMNS
  const matrix = validateMatrixPayload(matrixPayload, papers, columns)
  const cacheKey = matrixCacheKey(papers, columns)
  return {
    schemaVersion: 1,
    id: `sample-${id}`,
    title,
    query,
    mode: 'sample',
    papers,
    seenKeys: papers.map(paper => paper.key),
    columns,
    matrixCache: { [cacheKey]: matrix },
    createdAt: snap.fetchedAt,
    updatedAt: snap.fetchedAt,
    lastCheckedAt: null,
    lastCheckFailedSources: [],
  }
}

/** T16 V3: three frozen presets, zero network / zero compare requests. */
export function loadPreset(id: PresetId): Project {
  if (id === 'cross') {
    return build('cross', '冻结示例：化学 × 机器学习', 'graph neural networks molecular property', crossSnapshot as Snapshot, crossPayload)
  }
  if (id === 'retract') {
    return build('retract', '冻结示例：撤稿警示', 'supplements memory replication', retractSnapshot as Snapshot, retractPayload)
  }
  return build('reasoning-and-tools', '冻结示例：推理、反思与工具使用', 'reasoning agents and tool use', snapshot as Snapshot, payload)
}

export function loadSampleProject(): Project {
  return loadPreset('reasoning')
}