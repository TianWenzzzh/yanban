import type { Project } from '../../functions/core/project'
import { isDecisionEntry } from '../../functions/core/decision-log'
import { isConversationTurn } from '../../functions/core/conversation'
import { isCompareDraft } from '../../functions/core/draft-resume'
import { isPaper, PAPER_SOURCES, PAPER_STATUSES } from '../../functions/core/paper'
import { isComparisonColumn, isComparisonMatrix, type ComparisonMatrix } from '../../functions/core/matrix'

export type StorageLike = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>
export type SaveResult = { ok: true } | { ok: false; code: 'storage_unavailable' | 'budget_exceeded' }

const KEY = 'yanban.projects.v1'
/** B2: single-entry localStorage budget; over-budget saves are refused, never silently truncated. */
export const STORAGE_BUDGET_BYTES = 4_000_000

function isMatrixCache(value: unknown): value is Record<string, ComparisonMatrix> {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return false
  return Object.values(value).every(isComparisonMatrix)
}

function isScreeningHistory(value: unknown): boolean {
  return Array.isArray(value) && value.every(decision =>
    typeof decision === 'object' && decision !== null
    && typeof decision.id === 'string' && decision.id.trim() !== ''
    && PAPER_SOURCES.includes(decision.source)
    && (decision.doi === null || typeof decision.doi === 'string')
    && PAPER_STATUSES.includes(decision.status)
    && typeof decision.exclusionReason === 'string')
}

function isAnnotations(value: unknown): boolean {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return false
  return Object.values(value).every(byPaper =>
    typeof byPaper === 'object' && byPaper !== null && !Array.isArray(byPaper)
    && Object.entries(byPaper).every(([idx, note]) => /^\d+$/.test(idx) && typeof note === 'string'))
}

export function isProject(value: unknown): value is Project {
  if (!value || typeof value !== 'object') return false
  const project = value as Partial<Project>
  return project.schemaVersion === 1
    && typeof project.id === 'string' && typeof project.title === 'string'
    && typeof project.query === 'string' && (project.mode === 'sample' || project.mode === 'live')
    && Array.isArray(project.papers) && project.papers.every(isPaper)
    && (project.screeningHistory === undefined || isScreeningHistory(project.screeningHistory))
    && Array.isArray(project.seenKeys) && project.seenKeys.every(key => typeof key === 'string')
    && Array.isArray(project.columns) && project.columns.every(isComparisonColumn)
    && isMatrixCache(project.matrixCache)
    && typeof project.createdAt === 'string' && typeof project.updatedAt === 'string'
    && (project.lastCheckedAt === null || typeof project.lastCheckedAt === 'string')
    && Array.isArray(project.lastCheckFailedSources)
    && project.lastCheckFailedSources.every(source => (PAPER_SOURCES as readonly string[]).includes(source))
    && (project.pendingQuery === undefined || typeof project.pendingQuery === 'string')
    && (project.decisions === undefined
      || (Array.isArray(project.decisions) && project.decisions.every(isDecisionEntry)))
    && (project.draft === undefined || isCompareDraft(project.draft))
    && (project.turns === undefined
      || (Array.isArray(project.turns) && project.turns.every(isConversationTurn)))
    && (project.annotations === undefined || isAnnotations(project.annotations))
    && (project.annotationCats === undefined || isAnnotations(project.annotationCats))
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
      const serialized = JSON.stringify(projects)
      if (new TextEncoder().encode(serialized).length > STORAGE_BUDGET_BYTES) return { ok: false, code: 'budget_exceeded' }
      try {
        storage.setItem(KEY, serialized)
        return { ok: true }
      } catch {
        return { ok: false, code: 'storage_unavailable' }
      }
    },
    clearProjects(): void { storage.removeItem(KEY) },
  }
}
