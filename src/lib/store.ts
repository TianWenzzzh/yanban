import type { Project } from '../../functions/core/project'
import { isPaper, PAPER_SOURCES } from '../../functions/core/paper'
import { isComparisonColumn, isComparisonMatrix, type ComparisonMatrix } from '../../functions/core/matrix'

export type StorageLike = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>
export type SaveResult = { ok: true } | { ok: false; code: 'storage_unavailable' }

const KEY = 'yanban.projects.v1'

function isMatrixCache(value: unknown): value is Record<string, ComparisonMatrix> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return false
  return Object.values(value).every(isComparisonMatrix)
}

function isProject(value: unknown): value is Project {
  if (!value || typeof value !== 'object') return false
  const project = value as Partial<Project>
  return project.schemaVersion === 1
    && typeof project.id === 'string' && typeof project.title === 'string'
    && typeof project.query === 'string' && (project.mode === 'sample' || project.mode === 'live')
    && Array.isArray(project.papers) && project.papers.every(isPaper)
    && Array.isArray(project.seenKeys) && project.seenKeys.every(key => typeof key === 'string')
    && Array.isArray(project.columns) && project.columns.every(isComparisonColumn)
    && isMatrixCache(project.matrixCache)
    && typeof project.createdAt === 'string' && typeof project.updatedAt === 'string'
    && (project.lastCheckedAt === null || typeof project.lastCheckedAt === 'string')
    && Array.isArray(project.lastCheckFailedSources)
    && project.lastCheckFailedSources.every(source => (PAPER_SOURCES as readonly string[]).includes(source))
}

export function createProjectStore(storage: StorageLike) {
  return {
    loadProjects(): Project[] {
      const raw = storage.getItem(KEY)
      if (raw === null) return []
      let parsed: unknown
      try { parsed = JSON.parse(raw) } catch { throw new Error('corrupt_storage') }
      if (!Array.isArray(parsed) || !parsed.every(isProject)) throw new Error('corrupt_storage')
      return parsed
    },
    saveProjects(projects: Project[]): SaveResult {
      try {
        storage.setItem(KEY, JSON.stringify(projects))
        return { ok: true }
      } catch {
        return { ok: false, code: 'storage_unavailable' }
      }
    },
    clearProjects(): void { storage.removeItem(KEY) },
  }
}
