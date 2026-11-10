import { useEffect, useReducer, useRef } from 'react'

// The Task 9 panel keeps the core `ComparisonMatrix` type name for its matrix shape, so the
// component is bound under its view name rather than shadowing that type.
import ComparisonMatrixView, {
  DEFAULT_COLUMN_KEYS, MAX_CUSTOM_COLUMNS, MAX_LABEL_CHARS, MAX_SELECTED, MIN_SELECTED,
} from './components/ComparisonMatrix'
import EvidenceDrawer from './components/EvidenceDrawer'
import ExportMenu from './components/ExportMenu'
import FollowUp from './components/FollowUp'
import PaperLibrary, { type PendingExclusion } from './components/PaperLibrary'
import ProjectSwitcher from './components/ProjectSwitcher'
import TopicSearch from './components/TopicSearch'
import { LIVE_SOURCES, SEARCH_ERROR_TEXT, searchPapers, type SearchErrorCode } from './lib/api'
import { createProjectStore } from './lib/store'
import { applyCheck } from '../functions/core/diff'
import { projectToMarkdown, visiblePapers, type PaperFilter } from '../functions/core/export'
import {
  UNKNOWN, matrixCacheKey, validateMatrixPayload,
  type ComparisonColumn, type ComparisonMatrix, type MatrixCell,
} from '../functions/core/matrix'
import type { Paper, PaperSource, PaperStatus } from '../functions/core/paper'
import { createProject, type Project } from '../functions/core/project'
import { APP_VERSION, productName } from './config'

const EMPTY_RESULT_TEXT = '没有找到论文，可缩短检索式或打开示例课题'

type Request = { id: number; query: string }
/** Where the displayed papers come from, so the cache is never presented as a fresh result. */
type Origin = 'none' | 'search' | 'restored'
/** One compare submit: the requestId it owns, the cache slot it may write and what it sends. */
type CompareRequest = { id: string; cacheKey: string; papers: Paper[]; columns: ComparisonColumn[] }

/**
 * All Task 9 state in one nested group. It stays optional so the Task 8 unit-test seam, which
 * pins `State` from a literal through the exported reducer, keeps typechecking: this task's file
 * list does not allow editing `tests/`. `EMPTY_COMPARE` is the only default it ever needs.
 */
type CompareState = {
  selection: string[]
  request: CompareRequest | null
  failure: CompareErrorCode | null
  /** Informed consent for this page session: only a first successful compare grants it. */
  privacyAccepted: boolean
  noticeOpen: boolean
  /** The one open custom-column editor row; null when no draft exists. */
  draftLabel: string | null
  columnFailure: string | null
  /** Cache key of the matrix this session just validated, so a cache hit is never called fresh. */
  lastCommittedKey: string | null
  nextColumnIndex: number
  evidence: { paperId: string; columnKey: string } | null
}

const EMPTY_COMPARE: CompareState = {
  selection: [],
  request: null,
  failure: null,
  privacyAccepted: false,
  noticeOpen: false,
  draftLabel: null,
  columnFailure: null,
  lastCommittedKey: null,
  nextColumnIndex: 1,
  evidence: null,
}

/**
 * Manual follow-up state. Optional for the same reason as `compare`: the Task 8 unit-test seam pins
 * `State` from a literal, and this task may not edit `tests/`. `EMPTY_FOLLOWUP` is its only default.
 */
type FollowUpState = {
  request: { id: number; query: string } | null
  nextId: number
  result: { fresh: Paper[]; failedSources: PaperSource[]; at: string } | null
  failure: SearchErrorCode | null
}

const EMPTY_FOLLOWUP: FollowUpState = { request: null, nextId: 0, result: null, failure: null }

type State = {
  project: Project
  /** The closed projects, never rewritten except by an explicit switch/create/delete. */
  projects?: Project[]
  filter: PaperFilter
  request: Request | null
  nextRequestId: number
  failure: SearchErrorCode | null
  pending: PendingExclusion
  origin: Origin
  failedSources: PaperSource[]
  saveWarning: boolean
  storageWarning: string | null
  compare?: CompareState
  followUp?: FollowUpState
}

type Action =
  | { type: 'search/submit'; query: string }
  | { type: 'search/success'; id: number; query: string; papers: Paper[]; failedSources: PaperSource[]; at: string }
  | { type: 'search/failure'; id: number; code: SearchErrorCode }
  | { type: 'search/stale'; id: number }
  | { type: 'filter/change'; filter: PaperFilter }
  | { type: 'status/change'; key: string; status: PaperStatus; at: string }
  | { type: 'exclude/open'; key: string; reason: string }
  | { type: 'exclude/draft'; key: string; reason: string }
  | { type: 'exclude/commit'; key: string; reason: string; at: string }
  | { type: 'exclude/cancel' }
  | { type: 'paper/restore'; key: string; at: string }
  | { type: 'storage/failed' }
  | { type: 'selection/toggle'; key: string }
  | { type: 'compare/notice/open' }
  | { type: 'compare/notice/cancel' }
  | { type: 'compare/submit'; request: CompareRequest }
  | { type: 'compare/success'; id: string; cacheKey: string; matrix: ComparisonMatrix; at: string }
  | { type: 'compare/failure'; id: string; code: CompareErrorCode }
  | { type: 'column/draft/open' }
  | { type: 'column/draft/change'; label: string }
  | { type: 'column/commit'; at: string }
  | { type: 'column/remove'; key: string; at: string }
  | { type: 'evidence/open'; paperId: string; columnKey: string }
  | { type: 'evidence/close' }
  | { type: 'followup/submit' }
  | { type: 'followup/success'; id: number; papers: Paper[]; failedSources: PaperSource[]; at: string }
  | { type: 'followup/failure'; id: number; code: SearchErrorCode }
  | { type: 'followup/stale'; id: number }
  | { type: 'project/switch'; id: string }
  | { type: 'project/create' }
  | { type: 'project/delete'; id: string }

type Store = ReturnType<typeof createProjectStore>

/* ------------------------------------------------------------ compare client */

/**
 * Browser-side client for the compare Function. It lives here rather than in `lib/api.ts` because
 * that module owns search only; the rules are the same as search — a relative same-origin path,
 * no caller-supplied URL, and no Secret or raw upstream error text reaching the browser.
 */
const COMPARE_PATH = '/functions/v1/app/compare'
/** Matches the model adapter's 45 s server budget and the caller's cancellation. */
const COMPARE_TIMEOUT_MS = 45_000
/** The compare contract's per-paper abstract cap. */
const MAX_ABSTRACT_CHARS = 6000

/** Narrow client codes; only these labels are ever shown, never an upstream body. */
type CompareErrorCode =
  | 'timeout'
  | 'network'
  | 'redirect'
  | 'invalid_response'
  | 'invalid_input'
  | 'payload_too_large'
  | 'unauthorized'
  | 'forbidden'
  | 'upstream_timeout'
  | 'upstream_rate_limited'
  | 'quota_exhausted'
  | 'quota_unavailable'
  | 'model_invalid_response'
  | 'service_not_configured'
  | 'internal_error'

const COMPARE_ERROR_TEXT: Record<CompareErrorCode, string> = {
  timeout: '比较超时，请稍后重试',
  network: '网络连接异常，比较失败',
  redirect: '比较请求被重定向，已中止',
  invalid_response: '比较响应格式不正确',
  invalid_input: '比较请求不被支持，请减少论文或比较列',
  payload_too_large: '比较请求过大，请减少论文或缩短摘要',
  unauthorized: '比较未授权，请检查访问权限',
  forbidden: '比较服务拒绝本次访问',
  upstream_timeout: '模型响应超时，比较失败',
  upstream_rate_limited: '模型正在限流，比较失败',
  quota_exhausted: '今天的比较配额已用完，明天再来',
  quota_unavailable: '比较次数暂时无法记录，比较失败',
  model_invalid_response: '模型返回的内容无法核验，比较失败',
  service_not_configured: '比较服务尚未配置',
  internal_error: '比较服务暂时不可用，比较失败',
}

/** The stable codes the compare route may answer; anything else collapses to internal_error. */
const COMPARE_STABLE_CODES = new Set<CompareErrorCode>([
  'invalid_input', 'payload_too_large', 'service_not_configured', 'quota_exhausted', 'quota_unavailable',
  'upstream_rate_limited', 'upstream_timeout', 'model_invalid_response', 'internal_error',
])

type CompareOutcome =
  | { kind: 'ok'; matrix: ComparisonMatrix }
  /** Superseded or cancelled by the browser: never renders, never clears loading. */
  | { kind: 'stale' }
  | { kind: 'error'; code: CompareErrorCode }

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isAbortError(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}

/** Releases a body we deliberately never read, so no upstream payload is buffered or surfaced. */
function abandon(response: Response): void {
  void response.body?.cancel().catch(() => undefined)
}

/** Reads only the `{ error }` envelope of a failure reply; bodies are never surfaced. */
async function stableErrorCode(response: Response): Promise<CompareErrorCode> {
  try {
    const payload: unknown = await response.json()
    if (isRecord(payload) && typeof payload.error === 'string'
      && COMPARE_STABLE_CODES.has(payload.error as CompareErrorCode)) {
      return payload.error as CompareErrorCode
    }
  } catch {
    // An unparseable failure body is still just an internal error.
  }
  return 'internal_error'
}

/**
 * Strict envelope gate. Accepts only the server contract `{ requestId, matrix }` (Task 7 success,
 * functions/providers/glm.ts CompareResult) — whose cell values are re-checked below against the
 * browser's own papers. A reply tagged with another requestId is not this request's answer.
 * Exported as a unit-test seam (like `reducer`): the envelope shape is invisible to the browser e2e
 * once the server contract is the only accepted shape.
 */
export function compareItems(payload: unknown, requestId: string): unknown[] | null {
  if (!isRecord(payload)) return null
  if (payload.requestId !== requestId) return null
  const matrix = payload.matrix
  if (!isRecord(matrix) || !Array.isArray(matrix.rows)) return null
  return matrix.rows.map(row => {
    if (!isRecord(row)) return {}
    const cells = isRecord(row.cells) ? row.cells : {}
    const item: Record<string, unknown> = { id: row.id }
    for (const [key, cell] of Object.entries(cells)) {
      item[key] = isRecord(cell) ? { answer: cell.value, evidence: cell.evidence } : {}
    }
    return item
  })
}

async function runCompare(request: CompareRequest, callerSignal: AbortSignal): Promise<CompareOutcome> {
  if (callerSignal.aborted) return { kind: 'stale' }
  const timeout = AbortSignal.timeout(COMPARE_TIMEOUT_MS)
  const signal = AbortSignal.any([callerSignal, timeout])
  const body = JSON.stringify({
    requestId: request.id,
    papers: request.papers.map(paper => ({
      id: paper.id, title: paper.title, abstract: paper.abstract.slice(0, MAX_ABSTRACT_CHARS),
    })),
    columns: request.columns.map(column => ({ key: column.key, label: column.label })),
  })

  let response: Response
  try {
    response = await fetch(COMPARE_PATH, {
      method: 'POST',
      headers: { 'content-type': 'application/json', accept: 'application/json' },
      body,
      redirect: 'manual',
      credentials: 'same-origin',
      signal,
    })
  } catch (error) {
    if (callerSignal.aborted) return { kind: 'stale' }
    if (timeout.aborted || isAbortError(error)) return { kind: 'error', code: 'timeout' }
    return { kind: 'error', code: 'network' }
  }

  // A response can still settle after an abort; it must not be applied.
  if (callerSignal.aborted) { abandon(response); return { kind: 'stale' } }
  if (response.type === 'opaqueredirect' || (response.status >= 300 && response.status < 400)) {
    abandon(response)
    return { kind: 'error', code: 'redirect' }
  }
  if (response.status === 401) { abandon(response); return { kind: 'error', code: 'unauthorized' } }
  if (response.status === 403) { abandon(response); return { kind: 'error', code: 'forbidden' } }
  if (!response.ok) {
    const code = await stableErrorCode(response)
    if (callerSignal.aborted) return { kind: 'stale' }
    return { kind: 'error', code }
  }

  let payload: unknown
  try {
    payload = await response.json()
  } catch {
    if (callerSignal.aborted) return { kind: 'stale' }
    return { kind: 'error', code: 'invalid_response' }
  }
  if (callerSignal.aborted) return { kind: 'stale' }

  if (isRecord(payload) && typeof payload.error === 'string') {
    const code = payload.error
    return { kind: 'error', code: COMPARE_STABLE_CODES.has(code as CompareErrorCode) ? code as CompareErrorCode : 'internal_error' }
  }
  const items = compareItems(payload, request.id)
  if (items === null) return { kind: 'error', code: 'invalid_response' }
  // Nothing is displayed or cached before this gate: an unsupported answer falls back to 未知.
  return { kind: 'ok', matrix: validateMatrixPayload(items, request.papers, request.columns) }
}

/* ------------------------------------------------------------ reducer */

function now(): string {
  return new Date().toISOString()
}

function replacePapers(project: Project, papers: Paper[], at: string): Project {
  return { ...project, papers, seenKeys: [...new Set([...project.seenKeys, ...papers.map(paper => paper.key)])], updatedAt: at }
}

const customCount = (columns: ComparisonColumn[]) => columns.filter(column => !DEFAULT_COLUMN_KEYS.has(column.key)).length

/** Custom column keys stay unique across reloads by continuing after the highest stored index. */
function nextColumnIndex(columns: ComparisonColumn[]): number {
  return columns.reduce((max, column) => {
    const matched = /^custom-(\d+)$/.exec(column.key)
    return matched === null ? max : Math.max(max, Number(matched[1]))
  }, 0) + 1
}

/** The drawer only ever opens for a cell that survived validation in the matrix on screen. */
function resolveEvidence(project: Project, matrix: ComparisonMatrix, open: { paperId: string; columnKey: string }) {
  const paper = project.papers.find(candidate => candidate.id === open.paperId)
  const column = project.columns.find(candidate => candidate.key === open.columnKey)
  const cell: MatrixCell | undefined = matrix.rows.find(row => row.id === open.paperId)?.cells[open.columnKey]
  if (paper === undefined || column === undefined || cell === undefined || cell.value === UNKNOWN) return null
  return { paper, cell, columnLabel: column.label }
}

/**
 * F6: a restored `matrixCache` entry passed only the store's shape check, so its cells are
 * re-validated against the browser's own papers/columns before display. A tampered cell carrying a
 * fabricated number or proper name fails `validateCell` and falls back to 未知; a legal cell passes
 * again unchanged. This runs on the display path, so neither the sample nor a live cache can show
 * an unsupported value.
 */
function revalidateCachedMatrix(matrix: ComparisonMatrix, papers: Paper[], columns: ComparisonColumn[]): ComparisonMatrix {
  const items = matrix.rows.map(row => {
    const item: Record<string, unknown> = { id: row.id }
    for (const column of columns) {
      const cell = row.cells[column.key]
      item[column.key] = cell === undefined ? {} : { answer: cell.value, evidence: cell.evidence }
    }
    return item
  })
  return validateMatrixPayload(items, papers, columns)
}

/** Exported as a unit-test seam: the stale-requestId guard is invisible to the browser e2e, because abort prevents the old response from ever arriving. */
export function reducer(state: State, action: Action): State {
  const cmp = state.compare ?? EMPTY_COMPARE
  const fu = state.followUp ?? EMPTY_FOLLOWUP
  const closed = state.projects ?? []
  switch (action.type) {
    case 'search/submit': {
      // The button is disabled while loading; a repeated identical submit is still refused,
      // while a different query replaces the running request (its effect cleanup aborts it).
      if (state.request !== null && state.request.query === action.query) return state
      const id = state.nextRequestId + 1
      return { ...state, nextRequestId: id, request: { id, query: action.query }, failure: null }
    }

    case 'search/success': {
      if (state.request === null || state.request.id !== action.id) return state
      const { project } = state
      const nextProject: Project = {
        ...project,
        title: project.title === '' ? action.query : project.title,
        query: action.query,
        mode: 'live',
        papers: action.papers,
        seenKeys: [...new Set([...project.seenKeys, ...action.papers.map(paper => paper.key)])],
        lastCheckedAt: action.at,
        lastCheckFailedSources: action.failedSources,
        updatedAt: action.at,
      }
      return {
        ...state,
        project: nextProject,
        request: null,
        failure: null,
        pending: null,
        origin: 'search',
        failedSources: action.failedSources,
        // A successful search is the latest library update, so the old follow-up receipt (fresh
        // list and warning) is void. An in-flight check is aborted by the effect cleanup and its
        // late answer is refused by the id guard; the warning now comes from the persisted field.
        followUp: { ...EMPTY_FOLLOWUP },
      }
    }

    case 'search/failure': {
      if (state.request === null || state.request.id !== action.id) return state
      // A failed search must not touch papers, the last successful query or the filter.
      return { ...state, request: null, failure: action.code }
    }

    case 'search/stale':
      // Superseded or cancelled responses are dropped: they cannot render or dispatch success.
      return state

    case 'filter/change':
      return { ...state, filter: action.filter, pending: null }

    case 'status/change':
      return {
        ...state,
        pending: null,
        project: replacePapers(
          state.project,
          state.project.papers.map(paper =>
            paper.key === action.key ? { ...paper, status: action.status, exclusionReason: '' } : paper),
          action.at,
        ),
      }

    case 'exclude/open':
      return { ...state, pending: { key: action.key, reason: action.reason } }

    case 'exclude/draft':
      // Editing a reason owns the draft for that paper, including a row that is already excluded;
      // discarding the edit when no draft was opened would make the visible editor a fake control.
      return { ...state, pending: { key: action.key, reason: action.reason } }

    case 'exclude/commit': {
      if (state.pending === null || state.pending.key !== action.key) return state
      return {
        ...state,
        pending: null,
        project: replacePapers(
          state.project,
          state.project.papers.map(paper =>
            paper.key === action.key ? { ...paper, status: 'excluded', exclusionReason: action.reason } : paper),
          action.at,
        ),
      }
    }

    case 'exclude/cancel':
      return { ...state, pending: null }

    case 'paper/restore':
      return {
        ...state,
        pending: null,
        project: replacePapers(
          state.project,
          state.project.papers.map(paper =>
            paper.key === action.key ? { ...paper, status: 'unread', exclusionReason: '' } : paper),
          action.at,
        ),
      }

    case 'storage/failed':
      return state.saveWarning ? state : { ...state, saveWarning: true }

    case 'selection/toggle': {
      const paper = state.project.papers.find(candidate => candidate.key === action.key)
      // A paper without an abstract can never enter a comparison, and the maximum is a hard stop.
      if (paper === undefined || paper.abstract === '') return state
      const selected = new Set(cmp.selection)
      if (selected.has(action.key)) selected.delete(action.key)
      else {
        if (selected.size >= MAX_SELECTED) return state
        selected.add(action.key)
      }
      // Another paper set is another cache key, so what was just validated is no longer the fresh one.
      return { ...state, compare: { ...cmp, selection: [...selected], lastCommittedKey: null } }
    }

    case 'compare/notice/open':
      return { ...state, compare: { ...cmp, noticeOpen: true } }

    case 'compare/notice/cancel':
      return cmp.noticeOpen ? { ...state, compare: { ...cmp, noticeOpen: false } } : state

    case 'compare/submit':
      return {
        ...state,
        compare: { ...cmp, noticeOpen: false, request: action.request, failure: null, columnFailure: null, evidence: null },
      }

    case 'compare/success': {
      // Only the requestId still on screen may write the matrix, the cache or the receipt.
      if (cmp.request === null || cmp.request.id !== action.id) return state
      return {
        ...state,
        project: {
          ...state.project,
          matrixCache: { ...state.project.matrixCache, [action.cacheKey]: action.matrix },
          updatedAt: action.at,
        },
        compare: {
          ...cmp,
          request: null,
          failure: null,
          privacyAccepted: true,
          lastCommittedKey: action.cacheKey,
        },
      }
    }

    case 'compare/failure': {
      if (cmp.request === null || cmp.request.id !== action.id) return state
      // Selection, columns and any earlier cached matrix all survive a failure; nothing retries.
      return { ...state, compare: { ...cmp, request: null, failure: action.code } }
    }

    case 'column/draft/open':
      if (state.project.mode === 'sample') return state
      return customCount(state.project.columns) >= MAX_CUSTOM_COLUMNS
        ? state
        : { ...state, compare: { ...cmp, draftLabel: '', columnFailure: null } }

    case 'column/draft/change':
      return cmp.draftLabel === null ? state : { ...state, compare: { ...cmp, draftLabel: action.label } }

    case 'column/commit': {
      if (state.project.mode === 'sample') return state
      if (cmp.draftLabel === null) return state
      const label = cmp.draftLabel.trim()
      if (label === '') return { ...state, compare: { ...cmp, columnFailure: '列名不能为空，请填写后再添加。' } }
      if (label.length > MAX_LABEL_CHARS) {
        return { ...state, compare: { ...cmp, columnFailure: `列名不能超过 ${MAX_LABEL_CHARS} 个字符。` } }
      }
      if (state.project.columns.some(column => column.label.toLowerCase() === label.toLowerCase())) {
        return { ...state, compare: { ...cmp, columnFailure: '已有重复的列名，请使用其他名称。' } }
      }
      if (customCount(state.project.columns) >= MAX_CUSTOM_COLUMNS) {
        return { ...state, compare: { ...cmp, columnFailure: `自定义列最多 ${MAX_CUSTOM_COLUMNS} 个，请先移除一个。` } }
      }
      const column: ComparisonColumn = { key: `custom-${cmp.nextColumnIndex}`, label }
      return {
        ...state,
        project: { ...state.project, columns: [...state.project.columns, column], updatedAt: action.at },
        compare: {
          ...cmp,
          draftLabel: null,
          columnFailure: null,
          lastCommittedKey: null,
          nextColumnIndex: cmp.nextColumnIndex + 1,
        },
      }
    }

    case 'column/remove': {
      if (DEFAULT_COLUMN_KEYS.has(action.key)) return state
      const columns = state.project.columns.filter(column => column.key !== action.key)
      if (columns.length === state.project.columns.length) return state
      return {
        ...state,
        project: { ...state.project, columns, updatedAt: action.at },
        compare: { ...cmp, columnFailure: null, lastCommittedKey: null },
      }
    }

    case 'evidence/open':
      return { ...state, compare: { ...cmp, evidence: { paperId: action.paperId, columnKey: action.columnKey } } }

    case 'evidence/close':
      return cmp.evidence === null ? state : { ...state, compare: { ...cmp, evidence: null } }

    case 'followup/submit': {
      // Only a live project with a query can be re-checked; the button is disabled otherwise.
      if (state.project.mode === 'sample' || state.project.query.trim() === '') return state
      if (fu.request !== null) return state
      const id = fu.nextId + 1
      return {
        ...state,
        followUp: { ...fu, nextId: id, request: { id, query: state.project.query }, failure: null, result: null },
      }
    }

    case 'followup/success': {
      // Only the requestId still on screen may apply a check; a superseded answer writes nothing.
      if (fu.request === null || fu.request.id !== action.id) return state
      const applied = applyCheck(state.project, action.papers, action.at, action.failedSources)
      return {
        ...state,
        project: applied.project,
        // The warning describes the latest successful library update, so a check owns the top-level
        // failedSources too; otherwise a later failed check would fall back to the old search's list.
        failedSources: action.failedSources,
        followUp: {
          ...fu, request: null, failure: null,
          result: { fresh: applied.fresh, failedSources: action.failedSources, at: action.at },
        },
      }
    }

    case 'followup/failure': {
      if (fu.request === null || fu.request.id !== action.id) return state
      // A failed check is atomic: papers, seenKeys and lastCheckedAt are left exactly as they were.
      return { ...state, followUp: { ...fu, request: null, failure: action.code, result: null } }
    }

    case 'followup/stale':
      return state

    case 'project/switch': {
      const target = closed.find(project => project.id === action.id)
      if (target === undefined) return state
      return {
        ...state,
        project: target,
        projects: [state.project, ...closed.filter(project => project.id !== action.id)],
        filter: 'all', request: null, failure: null, pending: null,
        origin: 'restored', failedSources: target.lastCheckFailedSources,
        compare: { ...EMPTY_COMPARE, privacyAccepted: cmp.privacyAccepted, nextColumnIndex: nextColumnIndex(target.columns) },
        followUp: { ...EMPTY_FOLLOWUP },
      }
    }

    case 'project/create': {
      const created = createProject('')
      return {
        ...state,
        project: created,
        projects: [state.project, ...closed],
        filter: 'all', request: null, failure: null, pending: null,
        origin: 'none', failedSources: [],
        compare: { ...EMPTY_COMPARE, privacyAccepted: cmp.privacyAccepted },
        followUp: { ...EMPTY_FOLLOWUP },
      }
    }

    case 'project/delete': {
      if (action.id !== state.project.id) {
        const remaining = closed.filter(project => project.id !== action.id)
        return remaining.length === closed.length ? state : { ...state, projects: remaining }
      }
      // Deleting the open project opens the next closed one, or a fresh empty project if none remain.
      const nextProject = closed[0] ?? createProject('')
      return {
        ...state,
        project: nextProject,
        projects: closed.slice(1),
        filter: 'all', request: null, failure: null, pending: null,
        origin: closed.length > 0 ? 'restored' : 'none',
        failedSources: nextProject.lastCheckFailedSources,
        compare: { ...EMPTY_COMPARE, privacyAccepted: cmp.privacyAccepted, nextColumnIndex: nextColumnIndex(nextProject.columns) },
        followUp: { ...EMPTY_FOLLOWUP },
      }
    }
  }
}

function initialState(store: Store): State {
  const base: State = {
    project: createProject(''),
    projects: [],
    filter: 'all',
    request: null,
    nextRequestId: 0,
    failure: null,
    pending: null,
    origin: 'none',
    failedSources: [],
    saveWarning: false,
    storageWarning: null,
    compare: { ...EMPTY_COMPARE },
    followUp: { ...EMPTY_FOLLOWUP },
  }
  let stored: Project[]
  try {
    stored = store.loadProjects()
  } catch {
    // Never clear or overwrite unreadable storage; the page keeps working in memory only.
    return { ...base, storageWarning: '本机保存的数据无法解析，已停止写入以免覆盖。你可以先导出当前课题自行备份。' }
  }
  const project = stored[0]
  if (!project) return base
  return {
    ...base,
    project,
    // The remaining stored projects stay closed and untouched until the user switches to them.
    projects: stored.slice(1),
    origin: 'restored',
    failedSources: project.lastCheckFailedSources,
    compare: { ...base.compare as CompareState, nextColumnIndex: nextColumnIndex(project.columns) },
  }
}

function downloadMarkdown(project: Project, papers: Paper[]) {
  const name = (project.query || 'yanban').replace(/[\\/:*?"<>|]/g, '_').slice(0, 60)
  const url = URL.createObjectURL(new Blob([projectToMarkdown(project, papers)], { type: 'text/markdown;charset=utf-8' }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `${name}.md`
  anchor.click()
  URL.revokeObjectURL(url)
}

export default function App() {
  const storeRef = useRef<Store | null>(null)
  if (storeRef.current === null) storeRef.current = createProjectStore(window.localStorage)
  const store = storeRef.current

  const [state, dispatch] = useReducer(reducer, store, initialState)
  const shownPapers = visiblePapers(state.project, state.filter)

  // One effect per request identity: replacing the request aborts the previous fetch.
  const { request } = state
  useEffect(() => {
    if (request === null) return
    const controller = new AbortController()
    let cancelled = false
    void searchPapers(request.query, controller.signal).then(outcome => {
      if (cancelled) return
      if (outcome.kind === 'stale') dispatch({ type: 'search/stale', id: request.id })
      else if (outcome.kind === 'error') dispatch({ type: 'search/failure', id: request.id, code: outcome.code })
      else dispatch({
        type: 'search/success', id: request.id, query: request.query,
        papers: outcome.result.papers, failedSources: outcome.result.failedSources, at: now(),
      })
    })
    return () => {
      cancelled = true
      controller.abort()
    }
  }, [request])

  // Same shape for compare: a new requestId supersedes the running one and aborts its fetch.
  const compare = state.compare?.request ?? null
  useEffect(() => {
    if (compare === null) return
    const controller = new AbortController()
    let cancelled = false
    void runCompare(compare, controller.signal).then(outcome => {
      // A superseded or cancelled answer is dropped here and refused again by the reducer guard.
      if (cancelled || outcome.kind === 'stale') return
      if (outcome.kind === 'error') dispatch({ type: 'compare/failure', id: compare.id, code: outcome.code })
      else dispatch({
        type: 'compare/success', id: compare.id, cacheKey: compare.cacheKey, matrix: outcome.matrix, at: now(),
      })
    })
    return () => {
      cancelled = true
      controller.abort()
    }
  }, [compare])

  // Same shape for follow-up: a new check supersedes the running one, and switching projects
  // (which clears followUp.request) aborts the in-flight fetch so its stale answer never renders.
  const followRequest = state.followUp?.request ?? null
  useEffect(() => {
    if (followRequest === null) return
    const controller = new AbortController()
    let cancelled = false
    void searchPapers(followRequest.query, controller.signal).then(outcome => {
      if (cancelled) return
      if (outcome.kind === 'stale') dispatch({ type: 'followup/stale', id: followRequest.id })
      else if (outcome.kind === 'error') dispatch({ type: 'followup/failure', id: followRequest.id, code: outcome.code })
      else if (outcome.result.papers.length === 0
        && LIVE_SOURCES.every(source => outcome.result.failedSources.includes(source))) {
        // I1: the server's reachable complete-failure shape is HTTP 200 + zero papers + every live
        // source failed. It must stay atomic instead of stamping a false 「没有新文献」 receipt.
        dispatch({ type: 'followup/failure', id: followRequest.id, code: 'all_sources_failed' })
      } else dispatch({
        type: 'followup/success', id: followRequest.id,
        papers: outcome.result.papers, failedSources: outcome.result.failedSources, at: now(),
      })
    })
    return () => {
      cancelled = true
      controller.abort()
    }
  }, [followRequest])

  // Single store instance. The full list is persisted as [open, ...closed]; closed projects pass
  // through by reference and are never rewritten. A save runs only when the open project or the
  // closed list actually changes, and never while corrupt storage has halted writes.
  const savedRef = useRef<{ project: Project; projects: Project[] } | null>(null)
  useEffect(() => {
    const closed = state.projects ?? []
    const previous = savedRef.current
    if (previous !== null && previous.project === state.project && previous.projects === closed) return
    savedRef.current = { project: state.project, projects: closed }
    if (previous === null) return
    if (state.storageWarning !== null) return
    const result = store.saveProjects([state.project, ...closed])
    if (!result.ok) dispatch({ type: 'storage/failed' })
  }, [state, store])

  const loading = state.request !== null
  const paperCount = state.project.papers.length
  // Item 10: the server's reachable complete-failure shape is HTTP 200 + zero papers + every live
  // source failed. The search still legally replaces the library and stamps it (the atomicity
  // contract differs from follow-up), but the receipt must not claim a completed search.
  const searchAllSourcesFailed = state.origin === 'search' && paperCount === 0
    && LIVE_SOURCES.every(source => state.failedSources.includes(source))

  let statusText = '输入课题后点击检索，结果只保存在这台设备。'
  if (loading) statusText = `正在检索：${state.request?.query}…`
  else if (state.failure !== null) {
    statusText = paperCount === 0
      ? '检索未成功，本机没有可展示的缓存结果。'
      : `检索未成功，当前展示的是缓存结果：${state.project.query} · ${paperCount} 篇`
  }
  else if (state.origin === 'search') statusText = searchAllSourcesFailed
    ? `返回的来源中没有结果：${state.project.query}（${state.failedSources.join('、')} 均未返回）`
    : `检索完成：${state.project.query} · 找到 ${paperCount} 篇`
  else if (state.origin === 'restored') statusText = `已从本机缓存恢复上次结果：${state.project.query} · ${paperCount} 篇`
  if (!loading && state.failure === null && state.origin !== 'none' && state.failedSources.length > 0 && !searchAllSourcesFailed) {
    statusText += `（部分来源未返回：${state.failedSources.join('、')}）`
  }

  // The cache marker only appears when there actually is a cached paper list to show.
  let sourceNote: string | null = null
  if (state.project.papers.length > 0) {
    if (state.failure !== null) sourceNote = `当前展示的是缓存结果 · 上次成功：${state.project.query}`
    else if (state.origin === 'restored') sourceNote = `来自本机缓存 · 上次成功：${state.project.query}`
  }

  let emptyText = '输入课题后点击检索，结果只保存在这台设备。'
  if (state.project.papers.length > 0) emptyText = '这个筛选下暂时没有论文，可切换上方筛选。'
  else if (state.failure !== null) emptyText = '检索失败，且本机没有可展示的缓存结果。'
  else if (state.origin === 'search') emptyText = searchAllSourcesFailed
    ? '返回的来源中没有结果，可稍后重试或打开示例课题。'
    : EMPTY_RESULT_TEXT
  else if (state.origin === 'restored') emptyText = `本机缓存的课题「${state.project.query}」没有论文。`

  /* ------------------------------------------------------------ compare view */

  const cmp = state.compare ?? EMPTY_COMPARE
  const isSample = state.project.mode === 'sample'
  const selectedPapers = state.project.papers.filter(paper => cmp.selection.includes(paper.key))
  // The frozen snapshot was validated for the whole paper set, so its own key drives the sample view.
  const viewPapers = isSample ? state.project.papers : selectedPapers
  const viewKey = isSample
    ? matrixCacheKey(state.project.papers, state.project.columns)
    : selectedPapers.length === 0 ? null : matrixCacheKey(selectedPapers, state.project.columns)
  const cachedMatrix = viewKey === null ? undefined : state.project.matrixCache[viewKey]
  // F6: re-validate any cached matrix against the current papers/columns before it reaches the UI.
  const displayMatrix = cachedMatrix === undefined
    ? undefined
    : revalidateCachedMatrix(cachedMatrix, viewPapers, state.project.columns)
  const comparing = cmp.request !== null
  const selectionValid = selectedPapers.length >= MIN_SELECTED && selectedPapers.length <= MAX_SELECTED
  /**
   * While a compare runs the button refuses the identical request; a changed paper set or column
   * set is a different identity and may supersede it, which is what aborts the older fetch.
   */
  let compareDisabled: boolean
  if (isSample) compareDisabled = true
  else if (comparing) compareDisabled = cmp.request?.cacheKey === viewKey
  else compareDisabled = !selectionValid

  const counts = displayMatrix === undefined
    ? ''
    : `填入 ${displayMatrix.filled} / ${displayMatrix.total} 格，未知 ${displayMatrix.unknown} 格`
  let matrixStatus: string
  if (comparing) matrixStatus = `正在比较 ${cmp.request?.papers.length ?? 0} 篇 × ${cmp.request?.columns.length ?? 0} 列……`
  else if (displayMatrix === undefined) {
    // F5: with the notice open over a valid selection, "select 2–4 papers" would contradict the
    // state; the receipt instead points at the two actions the notice actually offers.
    matrixStatus = isSample
      ? '冻结示例的矩阵按整组论文快照，当前论文集合与之不一致，无法展示。'
      : cmp.noticeOpen && selectionValid
        ? '选择已就绪，请确认发送或取消本次比较。'
        : `选择 ${MIN_SELECTED}–${MAX_SELECTED} 篇有摘要的论文后点击「开始比较」。`
  }
  else if (isSample) matrixStatus = `冻结示例矩阵（快照缓存，不发起比较请求）：${counts}`
  else if (viewKey !== null && viewKey === cmp.lastCommittedKey) matrixStatus = `本次比较完成：${counts}`
  else matrixStatus = `来自本机缓存的矩阵：${counts}`

  const matrixAlert = cmp.failure !== null
    ? `${COMPARE_ERROR_TEXT[cmp.failure]}。已保留你的选择与比较列，未自动重试。`
    : cmp.columnFailure

  function buildRequest(): CompareRequest | null {
    if (viewKey === null) return null
    return { id: crypto.randomUUID(), cacheKey: viewKey, papers: selectedPapers, columns: state.project.columns }
  }

  function handleCompare() {
    if (isSample || !selectionValid) return
    const pending = buildRequest()
    if (pending === null) return
    // The cache key is computed before any request: a hit is shown with zero model calls.
    if (state.project.matrixCache[pending.cacheKey] !== undefined) return
    // Before the first successful compare of this session the notice has to be confirmed.
    if (!cmp.privacyAccepted) {
      dispatch({ type: 'compare/notice/open' })
      return
    }
    dispatch({ type: 'compare/submit', request: pending })
  }

  const evidence = cmp.evidence === null || displayMatrix === undefined
    ? null
    : resolveEvidence(state.project, displayMatrix, cmp.evidence)

  /* ------------------------------------------------------------ follow-up view */

  const fu = state.followUp ?? EMPTY_FOLLOWUP
  const followLoading = fu.request !== null
  const followDisabled = isSample || state.project.query.trim() === ''
  let followStatus = '点击「检查新文献」按当前检索式复查，不会自动推送。'
  if (followLoading) followStatus = `正在检查新文献：${fu.request?.query}…`
  else if (fu.failure !== null) followStatus = '本次检查未成功，已见集合与上次检查时间保持不变。'
  else if (fu.result !== null) {
    followStatus = fu.result.fresh.length === 0
      ? (fu.result.failedSources.length > 0
        ? '检查完成：返回的来源中没有新文献。'
        : '检查完成：没有新文献。')
      : `检查完成：发现 ${fu.result.fresh.length} 篇新文献。`
  }
  const allProjects = [state.project, ...(state.projects ?? [])]

  return (
    <main className="workbench">
      <header className="topbar">
        <p className="brand">{productName} · 课题跟踪工作台</p>
        <p className="badges">
          <span className="badge badge--mode">{state.project.mode === 'sample' ? '冻结示例' : '真实检索'}</span>
          <span className="badge">v{APP_VERSION}</span>
          <span className="badge badge--local">仅存本机</span>
        </p>
      </header>

      <h1>{state.project.title === '' ? '不只找到论文，更让课题接着走。' : state.project.title}</h1>
      <p className="tagline">真实文献检索、逐篇状态标记与排除理由，全部保存在这台浏览器里。</p>

      <ProjectSwitcher
        projects={allProjects.map(project => ({ id: project.id, title: project.title }))}
        currentId={state.project.id}
        onSwitch={id => dispatch({ type: 'project/switch', id })}
        onCreate={() => dispatch({ type: 'project/create' })}
        onDelete={id => dispatch({ type: 'project/delete', id })}
      />

      <TopicSearch loading={loading} statusText={statusText} onSubmit={query => dispatch({ type: 'search/submit', query })} />

      {state.failure !== null && (
        <p role="alert" className="alert">
          {SEARCH_ERROR_TEXT[state.failure]}。
          {paperCount === 0
            ? '本次没有可展示的缓存结果，重新检索即可。'
            : `已保留上次成功的 ${paperCount} 篇结果，未覆盖你的论文库。`}
        </p>
      )}
      {state.storageWarning !== null && (
        <p role="status" className="notice">
          {state.storageWarning}
          <button type="button" onClick={() => downloadMarkdown(state.project, shownPapers)}>导出当前课题</button>
        </p>
      )}
      {state.saveWarning && (
        <p role="status" className="notice notice--warn">
          本机保存失败，最近的改动只存在于当前页面。
          <button type="button" onClick={() => downloadMarkdown(state.project, shownPapers)}>导出当前课题</button>
        </p>
      )}

      <PaperLibrary
        papers={shownPapers}
        filter={state.filter}
        pending={state.pending}
        emptyText={emptyText}
        loading={loading}
        sourceNote={sourceNote}
        onFilterChange={filter => dispatch({ type: 'filter/change', filter })}
        onStatusChange={(key, status) => {
          if (status === 'excluded') {
            const paper = state.project.papers.find(candidate => candidate.key === key)
            dispatch({ type: 'exclude/open', key, reason: paper?.exclusionReason ?? '' })
            return
          }
          dispatch({ type: 'status/change', key, status, at: now() })
        }}
        onReasonChange={(key, reason) => dispatch({ type: 'exclude/draft', key, reason })}
        onExcludeCommit={(key, reason) => dispatch({ type: 'exclude/commit', key, reason, at: now() })}
        onExcludeCancel={() => dispatch({ type: 'exclude/cancel' })}
        onRestore={key => dispatch({ type: 'paper/restore', key, at: now() })}
      />

      <FollowUp
        disabled={followDisabled}
        loading={followLoading}
        statusText={followStatus}
        failureText={fu.failure === null ? null : `${SEARCH_ERROR_TEXT[fu.failure]}。`}
        fresh={fu.result?.fresh ?? []}
        failedSources={fu.failure !== null ? [] : (fu.result?.failedSources ?? state.failedSources)}
        lastCheckedAt={state.project.lastCheckedAt}
        onCheck={() => dispatch({ type: 'followup/submit' })}
      />

      <ComparisonMatrixView
        papers={shownPapers}
        selection={cmp.selection}
        columns={state.project.columns}
        matrix={displayMatrix ?? null}
        statusText={matrixStatus}
        alertText={matrixAlert}
        compareDisabled={compareDisabled}
        loading={comparing}
        isSample={isSample}
        noticeOpen={cmp.noticeOpen}
        draftLabel={cmp.draftLabel}
        onToggle={key => dispatch({ type: 'selection/toggle', key })}
        onCompare={handleCompare}
        onConfirmNotice={() => {
          if (isSample || !selectionValid) return
          const pending = buildRequest()
          if (pending === null) return
          if (state.project.matrixCache[pending.cacheKey] !== undefined) {
            // N2: a cache hit is shown with zero requests, and the notice must not stay open over it.
            dispatch({ type: 'compare/notice/cancel' })
            return
          }
          dispatch({ type: 'compare/submit', request: pending })
        }}
        onCancelNotice={() => dispatch({ type: 'compare/notice/cancel' })}
        onOpenDraft={() => dispatch({ type: 'column/draft/open' })}
        onDraft={label => dispatch({ type: 'column/draft/change', label })}
        onCommitDraft={() => dispatch({ type: 'column/commit', at: now() })}
        onRemoveColumn={key => dispatch({ type: 'column/remove', key, at: now() })}
        onOpenEvidence={(paperId, columnKey) => dispatch({ type: 'evidence/open', paperId, columnKey })}
      />

      <ExportMenu
        project={state.project}
        papers={shownPapers}
        matrix={displayMatrix ?? null}
        columns={state.project.columns}
      />

      {evidence !== null && (
        <EvidenceDrawer
          paper={evidence.paper}
          cell={evidence.cell}
          columnLabel={evidence.columnLabel}
          onClose={() => dispatch({ type: 'evidence/close' })}
        />
      )}

      <footer className="foot">
        <p>检索结果来自本站 Function；示例课题与真实结果始终分开标识。</p>
      </footer>
    </main>
  )
}
