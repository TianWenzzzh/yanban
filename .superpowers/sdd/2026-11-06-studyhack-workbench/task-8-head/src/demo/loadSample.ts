import { matrixCacheKey, validateMatrixPayload } from '../../functions/core/matrix'
import { paperKey, type Paper } from '../../functions/core/paper'
import { DEFAULT_COLUMNS, type Project } from '../../functions/core/project'
import snapshot from './papers.json'
import payload from './sample-matrix.json'

export function loadSampleProject(): Project {
  const papers: Paper[] = snapshot.papers.map(paper => ({
    ...paper,
    key: paperKey(paper),
    source: 'sample',
    status: 'unread',
    exclusionReason: '',
  }))
  const columns = DEFAULT_COLUMNS
  const matrix = validateMatrixPayload(payload, papers, columns)
  const cacheKey = matrixCacheKey(papers, columns)
  return {
    schemaVersion: 1,
    id: 'sample-reasoning-and-tools',
    title: '冻结示例：推理、反思与工具使用',
    query: 'reasoning agents and tool use',
    mode: 'sample',
    papers,
    seenKeys: papers.map(paper => paper.key),
    columns,
    matrixCache: { [cacheKey]: matrix },
    createdAt: snapshot.fetchedAt,
    updatedAt: snapshot.fetchedAt,
    lastCheckedAt: null,
    lastCheckFailedSources: [],
  }
}
