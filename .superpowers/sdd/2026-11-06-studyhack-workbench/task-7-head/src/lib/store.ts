import type { Project } from '../../functions/core/project'

export type StorageLike = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>
export type SaveResult = { ok: true } | { ok: false; code: 'storage_unavailable' }

const KEY = 'yanban.projects.v1'

function isProject(value: unknown): value is Project {
  if (!value || typeof value !== 'object') return false
  const project = value as Partial<Project>
  return project.schemaVersion === 1
    && typeof project.id === 'string' && typeof project.title === 'string'
    && typeof project.query === 'string' && (project.mode === 'sample' || project.mode === 'live')
    && Array.isArray(project.papers) && Array.isArray(project.seenKeys)
    && Array.isArray(project.columns) && project.matrixCache !== null && typeof project.matrixCache === 'object'
    && typeof project.createdAt === 'string' && typeof project.updatedAt === 'string'
    && (project.lastCheckedAt === null || typeof project.lastCheckedAt === 'string')
    && Array.isArray(project.lastCheckFailedSources)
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
