import { useEffect, useLayoutEffect, useReducer, useRef, useState, type CSSProperties, type PointerEvent as ReactPointerEvent } from 'react'

const clampWidth = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value))
const toolsMaxWidth = () => Math.max(560, Math.floor(window.innerWidth / 3))

// The Task 9 panel keeps the core `ComparisonMatrix` type name for its matrix shape, so the
// component is bound under its view name rather than shadowing that type.
import ComparisonMatrixView, {
  DEFAULT_COLUMN_KEYS, MAX_CUSTOM_COLUMNS, MAX_LABEL_CHARS, MAX_SELECTED, MIN_SELECTED,
} from './components/ComparisonMatrix'
import EvidenceDrawer from './components/EvidenceDrawer'
import ScreeningFlow from './components/ScreeningFlow'
import StorylineView from './components/StorylineView'
import MindMapView from './components/MindMapView'
import ContrastDemo from './components/ContrastDemo'
import ConversationThread from './components/ConversationThread'
import DeepReadDrawer from './components/DeepReadDrawer'
import ReadingView from './components/ReadingView'
import { REVIEW_PRESET } from '../functions/core/project'
import { recommendPapers } from '../functions/core/recommend'
import ExportCenter, { downloadProjectMarkdown } from './components/ExportCenter'
import WritingNavigator from './components/WritingNavigator'
import AssistantPanel from './components/AssistantPanel'
import FollowUp from './components/FollowUp'
import PaperLibrary, { type PendingExclusion } from './components/PaperLibrary'
import WorkbenchSidebar from './components/WorkbenchSidebar'
import TopicSearch from './components/TopicSearch'
import { LIVE_SOURCES, SEARCH_ERROR_TEXT, searchPapers, type SearchErrorCode } from './lib/api'
import { createProjectStore, isProject } from './lib/store'
import { loadSampleProject } from './demo/loadSample'
import FlowStepper from './components/FlowStepper'
import InspectorRail from './components/InspectorRail'
import CommandPalette, { type PaletteAction } from './components/CommandPalette'
import Toasts, { type Toast } from './components/Toasts'
import Icon from './components/Icon'
import { applyCheck, groupFollowUp } from '../functions/core/diff'
import { retainScreening } from '../functions/core/screening'
import { visiblePapers, type PaperFilter } from '../functions/core/export'
import {
  UNKNOWN, matrixCacheKey, validateMatrixPayload,
  type ComparisonColumn, type ComparisonMatrix, type MatrixCell,
} from '../functions/core/matrix'
import { mergePapers, isPaper, type Paper, type PaperSource, type PaperStatus } from '../functions/core/paper'
import type { ProjectPackagePayload } from '../functions/core/export'
import { citationToPaper, type CitationWork } from '../functions/core/citations'
import { isRetractedOrUpdated } from '../functions/core/evalcard'
import { createProject, type Project } from '../functions/core/project'
import { appendTurn, buildTurn } from '../functions/core/conversation'
import { dashboardStats } from '../functions/core/dashboard'
import Dashboard from './components/Dashboard'
import TransparencyView from './components/TransparencyView'
import HighlightsView from './components/HighlightsView'
import { loadPreset, PRESETS, type PresetId } from './demo/loadSample'
import { createCompareBatcher, filterCompareCandidates } from '../functions/core/compare-input'
import { appendDecision, type DecisionEntry, type DecisionKind } from '../functions/core/decision-log'
import { mergeMatrices } from '../functions/core/draft-resume'
import { failureInfo } from '../functions/core/failure-info'
import { createWorkflow } from '../functions/core/workflow'
import AgentTrace from './components/AgentTrace'
import ToolWorkspace, { type ToolKey } from './components/ToolWorkspace'
import { APP_VERSION, productName } from './config'
import SettingsDialog, { restoreAccent } from './components/SettingsDialog'
import { clearByoConfig, compareWithByo, completeWithByo, PROVIDERS, readByoConfig, saveByoConfig, type ByoConfig } from './lib/byo-api'

const EMPTY_RESULT_TEXT = '没有找到论文，可缩短检索式或打开示例课题'

type Request = { id: number; query: string }
/** Where the displayed papers come from, so the cache is never presented as a fresh result. */
type Origin = 'none' | 'search' | 'restored'
/** One compare submit: the requestId it owns, the cache slot it may write and what it sends. */
type CompareRequest = { id: string; query: string; cacheKey: string; papers: Paper[]; columns: ComparisonColumn[]; resumeFrom?: string }

type CompareState = {
  selection: string[]
  presetActive: boolean
  request: CompareRequest | null
  failure: CompareErrorCode | null
  /** Informed consent for this page session: only a first successful compare grants it. */
  privacyAccepted: boolean
  noticeOpen: boolean
  resumeKey?: string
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
  presetActive: false,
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
  result: { fresh: Paper[]; failedSources: PaperSource[]; at: string; stillVisible: number; excluded: number } | null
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
  /** Last submitted query, kept even when the search fails (project.query only commits on success). */
  lastQuery: string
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
  | { type: 'compare/submit'; projectId: string; request: CompareRequest }
  | { type: 'compare/success'; id: string; cacheKey: string; matrix: ComparisonMatrix; at: string; resumeFrom?: string }
  | { type: 'compare/failure'; id: string; code: CompareErrorCode }
  | { type: 'column/draft/open' }
  | { type: 'column/draft/change'; label: string }
  | { type: 'column/commit'; at: string }
  | { type: 'column/remove'; key: string; at: string }
  | { type: 'evidence/open'; paperId: string; columnKey: string }
  | { type: 'evidence/close' }
  | { type: 'annotation/set'; paperKey: string; index: number; note: string }
  | { type: 'annotation/cat'; paperKey: string; index: number; cat: string }
  | { type: 'followup/submit' }
  | { type: 'followup/success'; id: number; papers: Paper[]; failedSources: PaperSource[]; at: string }
  | { type: 'citation/add'; works: CitationWork[]; at: string }
  | { type: 'followup/failure'; id: number; code: SearchErrorCode }
  | { type: 'followup/stale'; id: number }
  | { type: 'project/switch'; id: string }
  | { type: 'project/import'; project: Project }
  | { type: 'project/create' }
  | { type: 'sample/open' }
  | { type: 'preset/open'; id: PresetId }
  | { type: 'project/delete'; id: string }
  | { type: 'decision/append'; entry: DecisionEntry }
  | { type: 'compare/abort'; id: string }
  | { type: 'draft/resume' }
  | { type: 'draft/confirm' }
  | { type: 'compare/preset/toggle' }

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
  | 'rate_limited'
  | 'quota_exhausted'
  | 'quota_unavailable'
  | 'llm_invalid_output'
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
  rate_limited: '比较请求过于频繁，请稍后重试',
  quota_exhausted: '今天的比较配额已用完，明天再来',
  quota_unavailable: '比较次数暂时无法记录，比较失败',
  llm_invalid_output: '模型返回的内容无法核验，比较失败',
  service_not_configured: '比较服务尚未配置',
  internal_error: '比较服务暂时不可用，比较失败',
}

/** The stable codes the compare route may answer; anything else collapses to internal_error. */
const COMPARE_STABLE_CODES = new Set<CompareErrorCode>([
  'invalid_input', 'payload_too_large', 'service_not_configured', 'quota_exhausted', 'quota_unavailable',
  'upstream_rate_limited', 'upstream_timeout', 'llm_invalid_output', 'internal_error', 'rate_limited',
])

type CompareOutcome =
  | { kind: 'ok'; matrix: ComparisonMatrix; quotaRemaining: number | null }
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

async function runCompare(request: CompareRequest, callerSignal: AbortSignal, byo: ByoConfig | null): Promise<CompareOutcome> {
  if (callerSignal.aborted) return { kind: 'stale' }
  const timeout = AbortSignal.timeout(COMPARE_TIMEOUT_MS)
  const signal = AbortSignal.any([callerSignal, timeout])
  if (byo !== null) {
    try {
      const items = await compareWithByo({
        requestId: request.id, trace_id: request.id,
        papers: request.papers.map(paper => ({ id: paper.id, title: paper.title, abstract: paper.abstract.slice(0, MAX_ABSTRACT_CHARS) })),
        columns: request.columns,
      }, byo, signal)
      if (callerSignal.aborted) return { kind: 'stale' }
      return { kind: 'ok', matrix: validateMatrixPayload(items, request.papers, request.columns), quotaRemaining: null }
    } catch (error) {
      if (callerSignal.aborted) return { kind: 'stale' }
      const code = error instanceof Error ? error.message : ''
      const allowed: CompareErrorCode[] = ['upstream_timeout', 'upstream_rate_limited', 'service_not_configured', 'llm_invalid_output', 'network', 'internal_error']
      return { kind: 'error', code: allowed.includes(code as CompareErrorCode) ? code as CompareErrorCode : 'internal_error' }
    }
  }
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
  const quotaRemaining = isRecord(payload) && isReading(payload.quotaRemaining) ? payload.quotaRemaining : null
  return { kind: 'ok', matrix: validateMatrixPayload(items, request.papers, request.columns), quotaRemaining }
}

function isReading(value: unknown): value is number | null {
  return value === null || (typeof value === 'number' && Number.isSafeInteger(value) && value >= 0)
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

function compareColumns(project: Project, presetActive: boolean) {
  return presetActive && project.mode === 'live' ? REVIEW_PRESET : project.columns
}

function sameColumns(a: ComparisonColumn[], b: ComparisonColumn[]) {
  return a.length === b.length && a.every(({ key, label }, index) => b[index].key === key && b[index].label === label)
}

function requestStillValid(project: Project, request: CompareRequest) {
  if (project.mode !== 'live' || project.query !== request.query) return false
  if (![project.columns, REVIEW_PRESET].some(columns => sameColumns(columns, request.columns))) return false
  const byKey = new Map(project.papers.map(paper => [paper.key, paper]))
  const current = request.papers.flatMap(({ key }) => {
    const paper = byKey.get(key)
    return paper === undefined ? [] : [paper]
  })
  return current.length === request.papers.length && current.length >= MIN_SELECTED
    && filterCompareCandidates(current).papers.length === current.length
    && matrixCacheKey(current, request.columns) === request.cacheKey
}

function resolveDraft(project: Project) {
  const draft = project.draft
  if (project.mode !== 'live' || draft === undefined || draft.query !== project.query) return null
  const papers = project.papers.filter(paper => draft.selection.includes(paper.key))
  if (papers.length < MIN_SELECTED || papers.length !== draft.selection.length
    || filterCompareCandidates(papers).papers.length !== papers.length) return null
  const matches = (columns: ComparisonColumn[]) => columns.length > 0 && columns.length === draft.columnKeys.length
    && columns.every((column, index) => column.key === draft.columnKeys[index]
      && (draft.columnLabels === undefined || column.label === draft.columnLabels[index]))
  const presetActive = matches(REVIEW_PRESET)
  const columns = compareColumns(project, presetActive)
  return matches(columns) ? { papers, columns, presetActive, cacheKey: matrixCacheKey(papers, columns) } : null
}

function compatibleCache(
  cache: Project['matrixCache'], papers: Paper[], columnSets: ComparisonColumn[][], exactSelection = false,
) {
  const byId = new Map(papers.map(paper => [paper.id, paper]))
  // Cache keys include the validator version, exact source text and column labels.
  for (const [key, matrix] of Object.entries(cache).reverse()) {
    if (matrix.rows.length < MIN_SELECTED || matrix.rows.length > MAX_SELECTED
      || (exactSelection && matrix.rows.length !== papers.length)) continue
    const columns = columnSets.find(set => sameColumns(set, matrix.columns))
    if (columns === undefined) continue
    const ordered = matrix.rows.flatMap(row => {
      const paper = byId.get(row.id)
      return paper === undefined ? [] : [paper]
    })
    if (ordered.length !== matrix.rows.length || filterCompareCandidates(ordered).papers.length !== ordered.length) continue
    if (matrixCacheKey(ordered, columns) === key) return { key, papers: ordered, columns }
  }
  return null
}

function restoreCompare(project: Project, privacyAccepted = false): CompareState {
  const last = project.mode === 'live'
    ? compatibleCache(project.matrixCache, project.papers, [project.columns, REVIEW_PRESET])
    : null
  return {
    ...EMPTY_COMPARE, privacyAccepted, nextColumnIndex: nextColumnIndex(project.columns),
    selection: last?.papers.map(paper => paper.key) ?? [], presetActive: last?.columns === REVIEW_PRESET,
  }
}

/** The drawer only ever opens for a cell that survived validation in the matrix on screen. */
function resolveEvidence(project: Project, matrix: ComparisonMatrix, open: { paperId: string; columnKey: string }) {
  const paper = project.papers.find(candidate => candidate.id === open.paperId)
  const column = matrix.columns.find(candidate => candidate.key === open.columnKey)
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
      return {
        ...state, nextRequestId: id, request: { id, query: action.query }, failure: null, lastQuery: action.query,
        project: state.project.mode === 'live' ? {
          ...state.project,
          title: state.project.title === '' ? action.query : state.project.title,
          pendingQuery: action.query,
        } : state.project,
      }
    }

    case 'search/success': {
      if (state.request === null || state.request.id !== action.id) return state
      const { project } = state
      const fromSample = project.mode === 'sample'
      const active = fromSample ? createProject(action.query, action.at) : project
      const nextProject: Project = {
        ...active,
        title: active.title === '' ? action.query : active.title,
        query: action.query,
        ...retainScreening(active, action.papers),
        seenKeys: [...new Set([...active.seenKeys, ...action.papers.map(paper => paper.key)])],
        lastCheckedAt: action.at,
        lastCheckFailedSources: action.failedSources,
        updatedAt: action.at,
        pendingQuery: undefined,
        turns: appendTurn(active.turns ?? [], buildTurn({
          id: `${action.at}#${action.id}`, query: action.query, at: action.at,
          papers: action.papers, failedSources: action.failedSources,
        })),
      }
      const selected = nextProject.papers.filter(paper => cmp.selection.includes(paper.key))
      const selection = filterCompareCandidates(selected).papers.map(paper => paper.key)
      const request = cmp.request !== null && requestStillValid(nextProject, cmp.request) ? cmp.request : null
      return {
        ...state,
        project: nextProject,
        projects: fromSample ? [project, ...closed] : state.projects,
        compare: fromSample
          ? restoreCompare(nextProject, cmp.privacyAccepted)
          : { ...cmp, request, selection, lastCommittedKey: null },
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
      // A paper without an abstract, or a retracted paper, can never enter a comparison.
      if (paper === undefined || paper.abstract.trim() === '' || isRetractedOrUpdated(paper)) return state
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
      return { ...state, compare: { ...cmp, noticeOpen: true, resumeKey: undefined } }

    case 'compare/notice/cancel':
      return cmp.noticeOpen ? { ...state, compare: { ...cmp, noticeOpen: false, resumeKey: undefined } } : state

    case 'compare/preset/toggle':
      if (state.project.mode !== 'live') return state
      return { ...state, compare: { ...cmp, presetActive: !cmp.presetActive, lastCommittedKey: null } }

    case 'compare/submit': {
      if (state.project.id !== action.projectId || !requestStillValid(state.project, action.request)) return state
      if (cmp.request?.cacheKey === action.request.cacheKey) return state
      if (action.request.resumeFrom === undefined && state.project.matrixCache[action.request.cacheKey] !== undefined) return state
      return {
        ...state,
        compare: {
          ...cmp, noticeOpen: false, resumeKey: undefined, request: action.request,
          failure: null, columnFailure: null, evidence: null,
        },
      }
    }

    case 'compare/success': {
      // Only the requestId still on screen may write the matrix, the cache or the receipt.
      if (cmp.request === null || cmp.request.id !== action.id) return state
      const previous = action.resumeFrom === undefined ? undefined : state.project.matrixCache[action.resumeFrom]
      const matrix = mergeMatrices(
        previous === undefined ? undefined : revalidateCachedMatrix(previous, cmp.request.papers, cmp.request.columns),
        action.matrix,
      )
      const matrixCache = { ...state.project.matrixCache }
      delete matrixCache[action.cacheKey]
      matrixCache[action.cacheKey] = matrix
      const completedDraft = cmp.request.query === state.project.query
        && resolveDraft(state.project)?.cacheKey === action.cacheKey
      return {
        ...state,
        project: {
          ...state.project,
          matrixCache,
          draft: completedDraft ? undefined : state.project.draft,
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
      // U2: an exhausted quota leaves a draft so the next day can continue the same comparison.
      const project = action.code === 'quota_exhausted' && requestStillValid(state.project, cmp.request)
        ? {
          ...state.project,
          draft: {
            query: cmp.request.query,
            selection: cmp.request.papers.map(paper => paper.key),
            columnKeys: cmp.request.columns.map(column => column.key),
            columnLabels: cmp.request.columns.map(column => column.label),
            at: now(),
          },
        }
        : state.project
      // Selection, columns and any earlier cached matrix all survive a failure; nothing retries.
      return { ...state, project, compare: { ...cmp, request: null, failure: action.code } }
    }

    case 'draft/resume': {
      if (cmp.request !== null || cmp.noticeOpen) return state
      const draft = resolveDraft(state.project)
      if (draft === null) return state
      return {
        ...state,
        compare: {
          ...cmp, selection: draft.papers.map(paper => paper.key), presetActive: draft.presetActive,
          noticeOpen: true, resumeKey: draft.cacheKey, evidence: null, lastCommittedKey: null,
        },
      }
    }

    case 'draft/confirm': {
      if (!cmp.noticeOpen || cmp.resumeKey === undefined || cmp.request !== null) return state
      const draft = resolveDraft(state.project)
      const papers = state.project.papers.filter(paper => cmp.selection.includes(paper.key))
      const columns = compareColumns(state.project, cmp.presetActive)
      if (draft === null || cmp.resumeKey !== draft.cacheKey || matrixCacheKey(papers, columns) !== draft.cacheKey) {
        return {
          ...state,
          compare: { ...cmp, noticeOpen: false, resumeKey: undefined, columnFailure: '比较选项已变更，请重新打开草稿后确认。' },
        }
      }
      const cached = compatibleCache(state.project.matrixCache, draft.papers, [draft.columns], true)
      return reducer(state, {
        type: 'compare/submit', projectId: state.project.id,
        request: { id: crypto.randomUUID(), query: state.project.query, cacheKey: draft.cacheKey,
          papers: draft.papers, columns: draft.columns, resumeFrom: cached?.key ?? draft.cacheKey },
      })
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

    case 'annotation/set': {
      const annotations = state.project.annotations ?? {}
      const byPaper = { ...(annotations[action.paperKey] ?? {}), [action.index]: action.note }
      return {
        ...state,
        project: { ...state.project, annotations: { ...annotations, [action.paperKey]: byPaper } },
      }
    }

    case 'annotation/cat': {
      const cats = state.project.annotationCats ?? {}
      const byPaper = { ...(cats[action.paperKey] ?? {}), [action.index]: action.cat }
      return {
        ...state,
        project: { ...state.project, annotationCats: { ...cats, [action.paperKey]: byPaper } },
      }
    }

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
      const groups = groupFollowUp(state.project, action.papers)
      return {
        ...state,
        project: applied.project,
        // The warning describes the latest successful library update, so a check owns the top-level
        // failedSources too; otherwise a later failed check would fall back to the old search's list.
        failedSources: action.failedSources,
        followUp: {
          ...fu, request: null, failure: null,
          result: {
            fresh: applied.fresh, failedSources: action.failedSources, at: action.at,
            stillVisible: groups.stillVisible.length, excluded: groups.excluded.length,
          },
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

    case 'citation/add': {
      // T17 W1: lift referenced works into the library, then select the eligible ones up to the
      // same cap as manual picking. A work with no abstract is stored but never selected.
      const incoming = action.works.map(citationToPaper)
      const screened = retainScreening(state.project, mergePapers([...state.project.papers, ...incoming]))
      const selection = new Set(cmp.selection)
      for (const paper of incoming) {
        const stored = screened.papers.find(candidate => candidate.id === paper.id)
          ?? screened.papers.find(candidate => candidate.key === paper.key)
        if (stored === undefined || stored.abstract === '' || isRetractedOrUpdated(stored)) continue
        if (selection.has(stored.key)) continue
        if (selection.size >= MAX_SELECTED) break
        selection.add(stored.key)
      }
      return {
        ...state,
        project: {
          ...state.project,
          ...screened,
          seenKeys: [...new Set([...state.project.seenKeys, ...screened.papers.map(paper => paper.key)])],
          updatedAt: action.at,
        },
        compare: { ...cmp, selection: [...selection], lastCommittedKey: null },
      }
    }

    case 'project/switch': {
      const target = closed.find(project => project.id === action.id)
      if (target === undefined) return state
      return {
        ...state,
        project: target,
        projects: [state.project, ...closed.filter(project => project.id !== action.id)],
        filter: 'all', request: null, failure: null, pending: null,
        lastQuery: target.pendingQuery ?? '',
        origin: 'restored', failedSources: target.lastCheckFailedSources,
        compare: restoreCompare(target, cmp.privacyAccepted),
        followUp: { ...EMPTY_FOLLOWUP },
      }
    }

    case 'project/import': {
      const imported = action.project
      return {
        ...state,
        project: imported,
        projects: [...(state.project.id === imported.id ? [] : [state.project]), ...closed.filter(project => project.id !== imported.id)],
        filter: 'all', request: null, failure: null, pending: null,
        lastQuery: imported.pendingQuery ?? '',
        origin: 'restored', failedSources: imported.lastCheckFailedSources,
        compare: restoreCompare(imported, cmp.privacyAccepted),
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

    case 'sample/open':
    case 'preset/open': {
      if (action.type === 'sample/open' && state.project.mode === 'sample') return state
      const sample = action.type === 'sample/open' ? loadSampleProject() : loadPreset(action.id)
      const projects = [state.project, ...closed].flatMap(project => {
        if (project.id !== sample.id) return [project]
        // Older builds could turn the preset into a live project without changing its ID.
        return project.mode === 'live' ? [{ ...project, id: crypto.randomUUID() }] : []
      })
      return {
        ...state,
        project: sample,
        projects,
        filter: 'all', request: null, failure: null, pending: null,
        origin: 'restored', failedSources: [],
        compare: restoreCompare(sample, cmp.privacyAccepted),
        followUp: { ...EMPTY_FOLLOWUP },
      }
    }

    case 'decision/append':
      return {
        ...state,
        project: { ...state.project, decisions: appendDecision(state.project.decisions ?? [], action.entry) },
      }

    case 'compare/abort': {
      if (cmp.request === null || cmp.request.id !== action.id) return state
      // An interrupt is not a failure: the selection, columns and cache all survive it.
      return { ...state, compare: { ...cmp, request: null, failure: null } }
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
        compare: restoreCompare(nextProject, cmp.privacyAccepted),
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
    lastQuery: '',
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
    lastQuery: project.pendingQuery ?? '',
    failedSources: project.lastCheckFailedSources,
    compare: restoreCompare(project),
  }
}

export default function App() {
  const storeRef = useRef<Store | null>(null)
  if (storeRef.current === null) storeRef.current = createProjectStore(window.localStorage)
  const store = storeRef.current

  const [state, dispatch] = useReducer(reducer, store, initialState)
  const [byoConfig, setByoConfig] = useState<ByoConfig | null>(() => readByoConfig(window.sessionStorage))
  const shownPapers = visiblePapers(state.project, state.filter)
  const recommendations = recommendPapers(state.project.papers, state.project.query)

  // G6/U1: the decision ring and the FSM phase are session state; the ring itself persists inside
  // the project, so no new storage key is introduced.
  const [workflow, setWorkflow] = useState(() => createWorkflow('idle'))
  const [traceOpen, setTraceOpen] = useState(false)
  const [latencyMs, setLatencyMs] = useState<number | null>(null)
  const compareAbortRef = useRef<AbortController | null>(null)
  const record = (
    kind: DecisionKind,
    requestId: string,
    detail: string,
    observation: Partial<Pick<DecisionEntry, 'latencyMs' | 'quotaRemaining' | 'sourceFailures'>> = {},
  ) => {
    dispatch({ type: 'decision/append', entry: { at: now(), kind, requestId, detail, ...observation } })
  }

  // G2 batching: one merge window per burst of submits, so a double click — or a bulk pick followed
  // by a click — cannot spend two quota slots on the same candidate set.
  const compareContextRef = useRef<{ projectId: string; query: string; columns: ComparisonColumn[] } | null>(null)
  const batcherRef = useRef<ReturnType<typeof createCompareBatcher> | null>(null)
  if (batcherRef.current === null) {
    batcherRef.current = createCompareBatcher(papers => {
      const context = compareContextRef.current
      if (context === null || papers.length < MIN_SELECTED) return
      const { projectId, query, columns } = context
      dispatch({
        type: 'compare/submit', projectId,
        request: { id: crypto.randomUUID(), query, cacheKey: matrixCacheKey(papers, columns), papers, columns },
      })
    })
  }

  // One effect per request identity: replacing the request aborts the previous fetch.
  const { request } = state
  useEffect(() => {
    if (request === null) return
    const controller = new AbortController()
    let cancelled = false
    const startedAt = Date.now()
    setWorkflow(machine => machine.send('search'))
    record('search', `s${request.id}:start`, `检索：${request.query}`)
    void searchPapers(request.query, controller.signal).then(outcome => {
      if (cancelled) return
      const elapsedMs = Date.now() - startedAt
      setLatencyMs(elapsedMs)
      if (outcome.kind === 'stale') dispatch({ type: 'search/stale', id: request.id })
      else if (outcome.kind === 'error') {
        setWorkflow(machine => machine.send('failure'))
        record('failure', `s${request.id}:failure`, `检索失败：${outcome.code}`, {
          latencyMs: elapsedMs, sourceFailures: outcome.failureDetails,
        })
        dispatch({ type: 'search/failure', id: request.id, code: outcome.code })
      } else {
        setWorkflow(machine => machine.send('results'))
        record('search', `s${request.id}:result`, `返回 ${outcome.result.papers.length} 篇 · 未返回来源 ${outcome.result.failedSources.length} 个`, { latencyMs: elapsedMs })
        dispatch({
          type: 'search/success', id: request.id, query: request.query,
          papers: outcome.result.papers, failedSources: outcome.result.failedSources, at: now(),
        })
      }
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
    compareAbortRef.current = controller
    let cancelled = false
    const startedAt = Date.now()
    setWorkflow(machine => machine.send('compare'))
    record('compare', `${compare.id}:submit`, `发送 ${compare.papers.length} 篇 × ${compare.columns.length} 列`)
    void runCompare(compare, controller.signal, byoConfig).then(outcome => {
      // A superseded or cancelled answer is dropped here and refused again by the reducer guard.
      if (cancelled || outcome.kind === 'stale') return
      const elapsedMs = Date.now() - startedAt
      setLatencyMs(elapsedMs)
      if (outcome.kind === 'error') {
        setWorkflow(machine => machine.send('failure'))
        if (outcome.code === 'quota_exhausted') {
          setQuotaRemaining(0)
          record('quota', `${compare.id}:quota`, '今日配额已用完（服务端 fail-closed）', { latencyMs: elapsedMs, quotaRemaining: 0 })
        } else if (outcome.code === 'quota_unavailable') {
          setQuotaRemaining(null)
          record('quota', `${compare.id}:quota`, '配额基线无法读取，剩余未知', { latencyMs: elapsedMs, quotaRemaining: null })
        }
        record('failure', `${compare.id}:failure`, `比较失败：${outcome.code}`, { latencyMs: elapsedMs })
        dispatch({ type: 'compare/failure', id: compare.id, code: outcome.code })
      } else {
        setWorkflow(machine => machine.send('matrix'))
        setQuotaRemaining(outcome.quotaRemaining)
        record('compare', `${compare.id}:result`, `填入 ${outcome.matrix.filled}/${outcome.matrix.total} 格 · 未知 ${outcome.matrix.unknown} 格`, {
          latencyMs: elapsedMs, quotaRemaining: outcome.quotaRemaining,
        })
        dispatch({
          type: 'compare/success', id: compare.id, cacheKey: compare.cacheKey, matrix: outcome.matrix, at: now(),
          resumeFrom: compare.resumeFrom,
        })
      }
    })
    return () => {
      cancelled = true
      compareAbortRef.current = null
      controller.abort()
    }
  }, [compare, byoConfig])

  // Same shape for follow-up: a new check supersedes the running one, and switching projects
  // (which clears followUp.request) aborts the in-flight fetch so its stale answer never renders.
  const followRequest = state.followUp?.request ?? null
  useEffect(() => {
    if (followRequest === null) return
    const controller = new AbortController()
    const startedAt = Date.now()
    let cancelled = false
    void searchPapers(followRequest.query, controller.signal).then(outcome => {
      if (cancelled) return
      if (outcome.kind === 'stale') dispatch({ type: 'followup/stale', id: followRequest.id })
      else if (outcome.kind === 'error') {
        record('failure', `f${followRequest.id}:failure`, `追新失败：${outcome.code}`, {
          latencyMs: Date.now() - startedAt, sourceFailures: outcome.failureDetails,
        })
        dispatch({ type: 'followup/failure', id: followRequest.id, code: outcome.code })
      } else if (outcome.result.papers.length === 0
        && LIVE_SOURCES.every(source => outcome.result.failedSources.includes(source))) {
        // I1: the server's reachable complete-failure shape is HTTP 200 + zero papers + every live
        // source failed. It must stay atomic instead of stamping a false 「没有新文献」 receipt.
        record('failure', `f${followRequest.id}:failure`, '追新失败：all_sources_failed', {
          latencyMs: Date.now() - startedAt, sourceFailures: outcome.result.failureDetails,
        })
        dispatch({ type: 'followup/failure', id: followRequest.id, code: 'all_sources_failed' })
      } else {
        dispatch({
          type: 'followup/success', id: followRequest.id,
          papers: outcome.result.papers, failedSources: outcome.result.failedSources, at: now(),
        })
        record('followup', `f${followRequest.id}:result`, `复查完成 · 新文献 ${outcome.result.papers.length} 篇`)
      }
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
    if (!result.ok && result.code === 'budget_exceeded') { pushToast('本地存储超预算：未写入。请先导出项目包，再清理批注或旧课题。'); return }
    if (!result.ok) dispatch({ type: 'storage/failed' })
  }, [state, store])

  const [narrow, setNarrow] = useState(() => window.matchMedia('(max-width: 640px)').matches)
  useEffect(() => {
    const mq = window.matchMedia('(max-width: 640px)')
    const onChange = () => setNarrow(mq.matches)
    mq.addEventListener('change', onChange)
    return () => mq.removeEventListener('change', onChange)
  }, [])
  const [readingMode, setReadingMode] = useState(false)
  const [activeTool, setActiveTool] = useState<ToolKey>(() => {
    try {
      const saved = sessionStorage.getItem('yanban-tool')
      const keys: ToolKey[] = ['screening', 'matrix', 'followup', 'writing', 'trace', 'dashboard', 'storyline', 'mindmap', 'contrast', 'overview', 'assistant']
      return keys.includes(saved as ToolKey) ? (saved as ToolKey) : 'screening'
    } catch { return 'screening' }
  })
  useEffect(() => {
    try { sessionStorage.setItem('yanban-tool', activeTool) } catch { /* session-only */ }
  }, [activeTool])
  const [route, setRoute] = useState(() => window.location.hash)
  useEffect(() => {
    const onHash = () => setRoute(window.location.hash)
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  const loading = state.request !== null
  const attemptQuery = state.request?.query
    ?? (state.failure !== null ? state.lastQuery : undefined)
    ?? state.project.pendingQuery
    ?? state.project.query
  const paperCount = state.project.papers.length
  // Item 10: the server's reachable complete-failure shape is HTTP 200 + zero papers + every live
  // source failed. The search still legally replaces the library and stamps it (the atomicity
  // contract differs from follow-up), but the receipt must not claim a completed search.
  const searchAllSourcesFailed = state.origin === 'search' && paperCount === 0
    && LIVE_SOURCES.every(source => state.failedSources.includes(source))

  let statusText = ''
  if (loading) statusText = `正在检索：${state.request?.query}…`
  else if (state.failure !== null) {
    statusText = paperCount === 0
      ? '检索未成功，本机没有可展示的缓存结果。'
      : `检索未成功，当前展示的是缓存结果：${state.project.query} · ${paperCount} 篇`
  }
  else if (state.origin === 'restored' && state.project.pendingQuery !== undefined) {
    statusText = paperCount === 0
      ? '上次检索未完成，未自动重试'
      : `上次检索未完成，未自动重试；当前展示的是旧课题「${state.project.query}」的本机缓存 · ${paperCount} 篇`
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
    if (loading || state.failure !== null) sourceNote = `当前展示的是缓存结果 · 上次成功：${state.project.query}`
    else if (state.origin === 'restored') sourceNote = `来自本机缓存 · 上次成功：${state.project.query}`
  }

  let emptyText = '输入课题后发送，结果仅存本机。'
  if (state.project.papers.length > 0) emptyText = '这个筛选下暂时没有论文，可切换上方筛选。'
  else if (state.failure !== null) emptyText = '检索失败，且本机没有可展示的缓存结果。'
  else if (state.origin === 'search') emptyText = searchAllSourcesFailed
    ? '返回的来源中没有结果，可稍后重试或打开示例课题。'
    : EMPTY_RESULT_TEXT
  else if (state.origin === 'restored') emptyText = `本机缓存的课题「${state.project.query}」没有论文。`
  const hasConversation = (state.project.turns ?? []).length > 0 || state.project.query.trim() !== '' || attemptQuery.trim() !== ''

  /* ------------------------------------------------------------ compare view */

  const cmp = state.compare ?? EMPTY_COMPARE
  const isSample = state.project.mode === 'sample'
  const selectedPapers = state.project.papers.filter(paper => cmp.selection.includes(paper.key))
  const candidates = filterCompareCandidates(selectedPapers).papers
  const selectionValid = candidates.length >= MIN_SELECTED && candidates.length === selectedPapers.length
  const viewColumns = compareColumns(state.project, cmp.presetActive)
  const sourcePapers = isSample ? state.project.papers : candidates
  const requestKey = isSample || selectionValid ? matrixCacheKey(sourcePapers, viewColumns) : null
  const cache = state.project.matrixCache
  const latest = !isSample && selectionValid ? compatibleCache(cache, candidates, [viewColumns], true) : null
  const viewKey = isSample ? requestKey : latest?.key ?? null
  const cachedMatrix = viewKey === null ? undefined : cache[viewKey]
  const matrixPapers = latest?.papers ?? sourcePapers
  const displayMatrix = cachedMatrix === undefined
    ? undefined
    : revalidateCachedMatrix(cachedMatrix, matrixPapers, viewColumns)
  const comparing = cmp.request !== null
  const hasDraft = state.project.draft !== undefined && !comparing && !isSample
  const canResume = hasDraft && resolveDraft(state.project) !== null
  /**
   * While a compare runs the button refuses the identical request; a changed paper set or column
   * set is a different identity and may supersede it, which is what aborts the older fetch.
   */
  const compareDisabled = isSample || !selectionValid || cmp.request?.cacheKey === requestKey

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
    ? `${COMPARE_ERROR_TEXT[cmp.failure]}。已保留你的选择与比较列，未自动重新提交。`
    : cmp.columnFailure

  function offerCompare() {
    if (isSample || !selectionValid || cachedMatrix !== undefined) return
    compareContextRef.current = { projectId: state.project.id, query: state.project.query, columns: viewColumns }
    batcherRef.current?.offer(candidates)
  }

  function handleCompare() {
    if (isSample || !selectionValid || cachedMatrix !== undefined || cmp.noticeOpen) return
    if (!cmp.privacyAccepted) dispatch({ type: 'compare/notice/open' })
    else offerCompare()
  }

  function openMatrixCard() {
    // The tools column is display:none while the inspector is collapsed, and an off-canvas drawer
    // below 1280px; reveal the container that holds the card before opening it.
    if (window.matchMedia('(max-width: 1279px)').matches) setToolsOpen(true)
    setInspectorOpen(true)
    setActiveTool('matrix')
    // Scrolling only works once the revealed container has laid out, i.e. after the state commits.
    window.setTimeout(() => document.getElementById('matrix')?.scrollIntoView({ block: 'nearest' }), 0)
  }

  function adoptRecommendations(keys: string[]) {
    if (isSample || keys.length < MIN_SELECTED) return
    for (const key of cmp.selection) if (!keys.includes(key)) dispatch({ type: 'selection/toggle', key })
    for (const key of keys) if (!cmp.selection.includes(key)) dispatch({ type: 'selection/toggle', key })
    openMatrixCard()
    // Next tick so the reducer's new selection is rendered before handleCompare reads it.
    window.setTimeout(() => shortcutsRef.current.compare(), 0)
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
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [navOpen, setNavOpen] = useState(false)
  const [toolsOpen, setToolsOpen] = useState(false)
  const [navDrawer, setNavDrawer] = useState(() => window.matchMedia('(max-width: 900px)').matches)
  const [toolsDrawer, setToolsDrawer] = useState(() => window.matchMedia('(max-width: 1279px)').matches)
  const navTriggerRef = useRef<HTMLButtonElement | null>(null)
  const toolsTriggerRef = useRef<HTMLButtonElement | null>(null)
  const toolsCloseRef = useRef<HTMLButtonElement | null>(null)
  const navWasOpenRef = useRef(false)
  const toolsWasOpenRef = useRef(false)
  const navFocusRef = useRef(false)
  const toolsFocusRef = useRef(false)
  const toolsOpenRef = useRef(toolsOpen)
  toolsOpenRef.current = toolsOpen
  const closeNav = () => { navFocusRef.current = false; setNavOpen(false) }
  const closeTools = () => { toolsFocusRef.current = false; setToolsOpen(false) }
  useEffect(() => {
    const navQuery = window.matchMedia('(max-width: 900px)')
    const toolsQuery = window.matchMedia('(max-width: 1279px)')
    const update = () => { setNavDrawer(navQuery.matches); setToolsDrawer(toolsQuery.matches) }
    update()
    navQuery.addEventListener('change', update)
    toolsQuery.addEventListener('change', update)
    return () => {
      navQuery.removeEventListener('change', update)
      toolsQuery.removeEventListener('change', update)
    }
  }, [])
  useEffect(() => {
    const onFocus = (event: FocusEvent) => {
      const target = event.target
      if (!(target instanceof Element) || target === document.body || target === document.documentElement) return
      navFocusRef.current = target.closest('.shell__nav') !== null
      toolsFocusRef.current = target.closest('.shell__tools') !== null
    }
    document.addEventListener('focusin', onFocus)
    return () => document.removeEventListener('focusin', onFocus)
  }, [])
  useLayoutEffect(() => {
    if (!navOpen && navWasOpenRef.current && navDrawer && !toolsOpenRef.current && !toolsWasOpenRef.current) {
      navTriggerRef.current?.focus()
      navFocusRef.current = false
    }
    navWasOpenRef.current = navOpen && navDrawer
  }, [navOpen])
  useLayoutEffect(() => {
    if (toolsOpen && toolsDrawer) toolsCloseRef.current?.focus()
    else if (!toolsOpen && toolsWasOpenRef.current && toolsDrawer) {
      toolsTriggerRef.current?.focus()
      toolsFocusRef.current = false
    }
    toolsWasOpenRef.current = toolsOpen && toolsDrawer
  }, [toolsOpen])
  useLayoutEffect(() => {
    if (navDrawer && !navOpen && navFocusRef.current) {
      navTriggerRef.current?.focus()
      navFocusRef.current = false
    }
  }, [navDrawer])
  useLayoutEffect(() => {
    if (toolsDrawer && !toolsOpen && toolsFocusRef.current) {
      toolsTriggerRef.current?.focus()
      toolsFocusRef.current = false
    }
  }, [toolsDrawer])
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [inspectorOpen, setInspectorOpen] = useState(() => { try { return sessionStorage.getItem('yanban-inspector') === 'on' } catch { return false } })
  const [navW, setNavW] = useState(() => { try { return clampWidth(Number(sessionStorage.getItem('yanban-nav-w')) || 248, 200, 400) } catch { return 248 } })
  const [toolsW, setToolsW] = useState(() => { try { return clampWidth(Number(sessionStorage.getItem('yanban-tools-w')) || 460, 280, toolsMaxWidth()) } catch { return 460 } })
  useEffect(() => { try { sessionStorage.setItem('yanban-nav-w', String(navW)) } catch { /* session-only */ } }, [navW])
  useEffect(() => { try { sessionStorage.setItem('yanban-tools-w', String(toolsW)) } catch { /* session-only */ } }, [toolsW])
  const [density, setDensity] = useState<'comfortable' | 'compact'>(() => { try { return sessionStorage.getItem('yanban-density') === 'compact' ? 'compact' : 'comfortable' } catch { return 'comfortable' } })
  const [toasts, setToasts] = useState<Toast[]>([])
  const [evidenceSeen, setEvidenceSeen] = useState(false)
  const [exported, setExported] = useState(false)
  const [deepRead, setDeepRead] = useState<Paper | null>(null)
  const openReading = (paper: Paper) => {
    window.location.hash = `#/read/${encodeURIComponent(paper.key)}`
  }
  const translateAbstract = async (text: string): Promise<string> => {
    if (!byoConfig) throw new Error('未配置模型渠道：请先在「科研助手」配置你的 API Key，再使用中英翻译')
    const controller = new AbortController()
    return completeWithByo([
      { role: 'system', content: '你是学术翻译助手。把用户文本翻译成中文；若原文已是中文则翻译成英文。只输出译文本身，不要解释、不要加引号。' },
      { role: 'user', content: text },
    ], byoConfig, controller.signal)
  }
  // G5: today's remaining budget as the server reported it; null means unknown, never zero.
  const [quotaRemaining, setQuotaRemaining] = useState<number | null>(null)
  const [activeSection, setActiveSection] = useState('topic')
  const toastId = useRef(0)
  const pushToast = (text: string, tone: Toast['tone'] = 'ok') => {
    const id = ++toastId.current
    setToasts(list => [...list, { id, text, tone }])
  }
  const onBulkPick = (keys: string[]) => {
    const eligible = keys.filter(key => {
      const paper = state.project.papers.find(candidate => candidate.key === key)
      return paper !== undefined && paper.abstract !== '' && !cmp.selection.includes(key)
    })
    const room = Math.max(0, MAX_SELECTED - cmp.selection.length)
    const added = Math.min(eligible.length, room)
    for (const key of eligible.slice(0, added)) dispatch({ type: 'selection/toggle', key })
    if (eligible.length > added) pushToast('最多比较 4 篇，请先取消一篇', 'warn')
    if (added > 0) pushToast(`已加入 ${added} 篇比较`)
  }
  const onAddCitation = (work: CitationWork) => {
    dispatch({ type: 'citation/add', works: [work], at: now() })
    pushToast(`已把《${work.title}》加入文献库`)
  }
  const handleExportMarkdown = () => {
    const comparison = route !== '#/evidence' && displayMatrix !== undefined
      ? { matrix: displayMatrix, papers: matrixPapers }
      : null
    downloadProjectMarkdown(state.project, shownPapers, comparison)
    setExported(true)
    pushToast('已导出课题 Markdown')
  }
  // U3: the shortcut table is refreshed every render so the keys always call the current closures.
  const shortcutsRef = useRef({ compare: handleCompare, exportMarkdown: handleExportMarkdown, follow: () => {} })
  shortcutsRef.current = {
    compare: handleCompare,
    exportMarkdown: handleExportMarkdown,
    follow: () => dispatch({ type: 'followup/submit' }),
  }
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    try { return sessionStorage.getItem('yanban-theme') === 'dark' ? 'dark' : 'light' } catch { return 'light' }
  })
  useLayoutEffect(() => {
    document.documentElement.dataset.theme = theme
    try { sessionStorage.setItem('yanban-theme', theme) } catch { /* storage unavailable: theme stays session-only */ }
  }, [theme])
  useEffect(() => {
    const nodes = Array.from(document.querySelectorAll('.reveal'))
    if (!('IntersectionObserver' in window)) { nodes.forEach(node => node.classList.add('is-in')); return undefined }
    const io = new IntersectionObserver(entries => {
      for (const entry of entries) if (entry.isIntersecting) { entry.target.classList.add('is-in'); io.unobserve(entry.target) }
    }, { threshold: 0.08 })
    nodes.forEach(node => io.observe(node))
    return () => io.disconnect()
  }, [])
  useEffect(() => {
    document.documentElement.dataset.density = density
    try { sessionStorage.setItem('yanban-density', density) } catch { /* session-only */ }
  }, [density])
  useLayoutEffect(() => { restoreAccent() }, [])
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && document.querySelector('dialog[open]')) return
      if (event.key === 'Escape' && navOpen) { closeNav(); return }
      if (event.key === 'Escape' && toolsOpen) { closeTools(); return }
      if (event.defaultPrevented) return
      if (!(event.ctrlKey || event.metaKey)) return
      const key = event.key.toLowerCase()
      const target = event.target
      const editable = target instanceof HTMLElement && (target.isContentEditable || ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName))
      if (editable && key === 'k') return
      if (document.querySelector('dialog[open]') && key !== 'enter') return
      if (key === 'k') { event.preventDefault(); setPaletteOpen(o => !o); return }
      if (key === 'enter') { event.preventDefault(); shortcutsRef.current.compare(); return }
      if (key === 'e') { event.preventDefault(); shortcutsRef.current.exportMarkdown(); return }
      if (key === 'j') { event.preventDefault(); shortcutsRef.current.follow() }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [navOpen, toolsOpen, navDrawer, toolsDrawer])
  useEffect(() => {
    const ids = ['topic', 'library', 'matrix', 'followup', 'export']
    const els = ids.map(id => document.getElementById(id)).filter((e): e is HTMLElement => e !== null)
    if (!('IntersectionObserver' in window)) return undefined
    const spy = new IntersectionObserver(entries => {
      for (const en of entries) if (en.isIntersecting) setActiveSection(en.target.id)
    }, { root: document.querySelector('.conversation'), rootMargin: '-40% 0px -55% 0px' })
    els.forEach(e => spy.observe(e))
    return () => spy.disconnect()
  }, [])

  const mx = displayMatrix ?? null
  const heroNode = (
    <div className="hero">
      <p className="hero__mark" aria-hidden="true">研</p>
      <h1>{state.project.title === '' ? '不只找到论文，更让课题接着走。' : state.project.title}</h1>
    </div>
  )
  const flowNode = (
    <FlowStepper
      papers={shownPapers.length}
      filtered={shownPapers.some(p => p.status !== 'unread' || p.exclusionReason !== '')}
      matrixTotal={mx === null ? 0 : mx.rows.length * state.project.columns.length}
      evidenceSeen={evidenceSeen}
      exported={exported}
      lastCheckedAt={state.project.lastCheckedAt}
      phase={workflow.phase}
    />
  )
  const columnStats = mx === null ? [] : viewColumns.map(column => {
    let filled = 0
    let unknown = 0
    for (const row of mx.rows) {
      const cell = row.cells[column.key]
      if (cell === undefined || cell.value === UNKNOWN) unknown += 1
      else filled += 1
    }
    return { key: column.key, label: column.label, filled, unknown }
  })
  const sourceStats = (['crossref', 'openalex', 'arxiv'] as const).map(name => ({
    name: name === 'crossref' ? 'Crossref' : name === 'openalex' ? 'OpenAlex' : 'arXiv',
    ok: isSample || shownPapers.length === 0 ? null : !state.project.lastCheckFailedSources.includes(name),
  }))
  const startDrag = (side: 'nav' | 'tools') => (event: ReactPointerEvent<HTMLDivElement>) => {
    event.preventDefault()
    const startX = event.clientX
    const startW = side === 'nav' ? navW : toolsW
    const move = (e: PointerEvent) => {
      const delta = e.clientX - startX
      if (side === 'nav') setNavW(clampWidth(startW + delta, 200, 400))
      else {
        setToolsW(clampWidth(startW - delta, 280, toolsMaxWidth()))
        if (!toolsDrawer) setInspectorOpen(true)
      }
    }
    const cleanup = () => {
      window.removeEventListener('pointermove', move)
      window.removeEventListener('pointerup', cleanup)
      window.removeEventListener('pointercancel', cleanup)
      window.removeEventListener('blur', cleanup)
    }
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', cleanup)
    window.addEventListener('pointercancel', cleanup)
    window.addEventListener('blur', cleanup)
  }
  const openTool = (key: ToolKey) => {
    setActiveTool(key)
    setInspectorOpen(true)
    if (toolsDrawer) {
      closeNav()
      setToolsOpen(true)
    }
  }
  const paletteActions: PaletteAction[] = [
    { id: 'sample', label: '打开示例课题', hint: '零请求冻结示例', run: () => { dispatch({ type: 'sample/open' }); pushToast('已打开冻结示例') } },
    { id: 'search', label: '检索当前关键词', hint: state.project.query || '先输入关键词', run: () => { if (state.project.query.trim() !== '') dispatch({ type: 'search/submit', query: state.project.query }); else pushToast('请先输入课题关键词', 'warn') } },
    { id: 'compare', label: '开始比较', hint: '选 2–4 篇有摘要论文', run: () => handleCompare() },
    { id: 'follow', label: '检查新文献', hint: '手动追新', run: () => dispatch({ type: 'followup/submit' }) },
    { id: 'export', label: '导出课题 Markdown', hint: '导出中心选择内容', run: () => { window.location.hash = '#/export' } },
    { id: 'theme', label: theme === 'dark' ? '切换浅色模式' : '切换暗色模式', hint: '主题', run: () => setTheme(theme === 'dark' ? 'light' : 'dark') },
    { id: 'density', label: density === 'compact' ? '恢复舒适密度' : '切换紧凑密度', hint: '排版密度', run: () => setDensity(density === 'compact' ? 'comfortable' : 'compact') },
    { id: 'inspector', label: inspectorOpen ? '收起课题概览' : '展开课题概览', hint: '右栏', run: () => setInspectorOpen(o => !o) },
  ]
  if (route === '#/evidence') return <TransparencyView />
  if (route === '#/highlights') return <HighlightsView />
  if (route.startsWith('#/read/')) {
    const readingKey = decodeURIComponent(route.slice('#/read/'.length))
    const readingProject = allProjects.find(project => project.papers.some(paper => paper.key === readingKey)) ?? state.project
    const readingPaper = readingProject.papers.find(paper => paper.key === readingKey) ?? null
    return (
      <ReadingView
        paper={readingPaper}
        notes={readingProject.annotations?.[readingKey] ?? {}}
        cats={readingProject.annotationCats?.[readingKey] ?? {}}
        byoConfig={byoConfig}
        onNote={(index, note) => dispatch({ type: 'annotation/set', paperKey: readingKey, index, note })}
        onCat={(index, cat) => dispatch({ type: 'annotation/cat', paperKey: readingKey, index, cat })}
        onTranslate={translateAbstract}
        onBack={() => { window.location.hash = '' }}
      />
    )
  }

  return (
    <div className={inspectorOpen ? 'shell shell--inspector' : 'shell'} style={{ '--nav-w': `${navW}px`, '--tools-w': `${inspectorOpen || toolsDrawer ? toolsW : 56}px` } as CSSProperties}>
      <WorkbenchSidebar
        productName={productName}
        version={APP_VERSION}
        projects={allProjects.map(project => {
          const latestMatrix = Object.values(project.matrixCache).at(-1) ?? null
          return {
            id: project.id,
            title: project.title || project.pendingQuery || project.query,
            pending: project.pendingQuery !== undefined || (project.id === state.project.id && loading),
            paperCount: project.papers.length,
            filled: latestMatrix?.filled ?? null,
            total: latestMatrix?.total ?? null,
          }
        })}
        currentProjectId={state.project.id}
        onSwitchProject={id => dispatch({ type: 'project/switch', id })}
        onCreateProject={() => dispatch({ type: 'project/create' })}
        onDeleteProject={id => dispatch({ type: 'project/delete', id })}
        activeSection={activeSection}
        activeTool={activeTool}
        onOpenTool={openTool}
        onOpenExport={() => { closeNav(); window.location.hash = '#/export' }}
        theme={theme}
        onToggleTheme={() => { setTheme(theme === 'dark' ? 'light' : 'dark'); pushToast(theme === 'dark' ? '已切换浅色模式' : '已切换暗色模式', 'info') }}
        density={density}
        onToggleDensity={() => { setDensity(density === 'compact' ? 'comfortable' : 'compact'); pushToast(density === 'compact' ? '已恢复舒适密度' : '已切换紧凑密度', 'info') }}
        onOpenPalette={() => setPaletteOpen(true)}
        onOpenSettings={() => setSettingsOpen(true)}
        navOpen={navOpen}
        navDrawer={navDrawer}
        onCloseNav={closeNav}
      />
      {navOpen && <button type="button" className="shell__scrim" aria-label="关闭导航" tabIndex={-1} onClick={closeNav} />}
      <div
        role="separator"
        aria-orientation="vertical"
        aria-label="调整左栏宽度"
        aria-valuenow={navW}
        tabIndex={0}
        className="shell__resizer shell__resizer--left"
        onPointerDown={startDrag('nav')}
        onKeyDown={event => {
          if (event.key === 'ArrowLeft') { event.preventDefault(); setNavW(w => clampWidth(w - 16, 200, 400)) }
          if (event.key === 'ArrowRight') { event.preventDefault(); setNavW(w => clampWidth(w + 16, 200, 400)) }
        }}
      />
      <div className="shell__main" inert={navDrawer && navOpen}>
    <main className="workbench">
      {route === '#/export' ? (
        <ExportCenter
          project={state.project}
          papers={shownPapers}
          matrix={displayMatrix ?? null}
          columns={viewColumns}
          onExportMarkdown={handleExportMarkdown}
          onImportPackage={(payload: ProjectPackagePayload) => {
            if (!isProject(payload.project) || !payload.papers.every(isPaper)) { pushToast('项目包结构校验失败，未导入'); return }
            dispatch({ type: 'project/import', project: payload.project })
            pushToast('已导入项目包并重建课题')
          }}
          onExported={kind => { setExported(true); pushToast(kind === 'matrix' ? '已导出比较矩阵 CSV' : kind === 'writing' ? '已导出写作工作稿' : '已导出当前文献 CSV') }}
          onBack={() => { window.location.hash = '' }}
        />
      ) : (
      <>
      <header className="topbar">
        <p className="topbar__crumb">
          <span>{state.project.title === '' ? '未命名课题' : state.project.title}</span>
        </p>
        <div className="topbar__tools">
          <button ref={navTriggerRef} type="button" className="topbar__menu" aria-expanded={navOpen} onClick={() => navOpen ? closeNav() : setNavOpen(true)}>{navOpen ? '收起导航' : '打开导航'}</button>
          <button type="button" aria-label="命令 Ctrl K：打开命令面板" onClick={() => setPaletteOpen(true)}>命令 <span className="kbd">Ctrl K</span></button>
          <button ref={toolsTriggerRef} type="button" aria-pressed={toolsDrawer ? toolsOpen : inspectorOpen} aria-label={`${(toolsDrawer ? toolsOpen : inspectorOpen) ? '收起工具' : '展开工具'}：切换课题工具栏`} onClick={() => {
          if (toolsDrawer) {
            if (toolsOpen) closeTools()
            else {
              closeNav()
              setToolsOpen(true)
              setInspectorOpen(true)
            }
          } else {
            if (inspectorOpen) setToolsOpen(false)
            setInspectorOpen(open => !open)
          }
          }}>{(toolsDrawer ? toolsOpen : inspectorOpen) ? '收起工具' : '展开工具'}</button>
        </div>
      </header>
      <div className="conversation" aria-label="课题对话">
        <div className="conversation__thread">
        {!hasConversation && (
          <>
            {heroNode}
            <div className="flow-strip flow-strip--wide">{flowNode}</div>
          </>
        )}

      {state.storageWarning !== null && (
        <p role="status" className="notice">
          {state.storageWarning}
          <button type="button" onClick={handleExportMarkdown}>导出当前课题</button>
        </p>
      )}
      {state.saveWarning && (
        <p role="status" className="notice notice--warn">
          本机保存失败，最近的改动只存在于当前页面。
          <button type="button" onClick={handleExportMarkdown}>导出当前课题</button>
        </p>
      )}

      <ConversationThread
        project={state.project}
        attemptQuery={attemptQuery}
        loading={loading}
        statusText={statusText}
        failureContent={state.failure === null ? null : (
          <>
            <p role="alert" className="alert">
              {SEARCH_ERROR_TEXT[state.failure]}。
              {paperCount === 0
                ? '本次没有可展示的缓存结果，重新检索即可。'
                : `已保留上次成功的 ${paperCount} 篇结果，未覆盖你的论文库。`}
            </p>
            <p className="failure-attribution">{failureInfo(state.failure, state.project.decisions ?? []).text}</p>
            <button type="button" onClick={() => { if (state.lastQuery !== '') dispatch({ type: 'search/submit', query: state.lastQuery }) }}>重试</button>
          </>
        )}
        recommendations={recommendations}
        matrix={displayMatrix ?? null}
        matrixStatus={matrixStatus}
        failedSources={state.failedSources}
        onAdopt={adoptRecommendations}
        onOpenMatrix={openMatrixCard}
        onSuggestion={query => dispatch({ type: 'search/submit', query })}
        onOpenReading={openReading}
        library={(
          <PaperLibrary
            papers={shownPapers}
            filter={state.filter}
            pending={state.pending}
            emptyText={emptyText}
            loading={loading}
            sourceNote={sourceNote}
            query={state.project.query}
            showSampleCta={state.project.papers.length === 0}
            onOpenSample={() => dispatch({ type: 'sample/open' })}
            onDeepRead={paper => setDeepRead(paper)}
            onOpenReading={openReading}
            onBulkPick={onBulkPick}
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
            onAddCitation={onAddCitation}
            selectedIds={selectedPapers.map(paper => paper.id)}
            selectedCount={cmp.selection.length}
          />
        )}
      />
        </div>

      <div className={`composer${hasConversation ? ' composer--compact' : ''}`}>
        {!hasConversation && <p className="composer__pipeline">读题 → 检索三源 → 组织回复。</p>}
        <TopicSearch key={state.project.id} initialQuery={state.project.pendingQuery ?? ''} loading={loading} statusText={statusText} compact={hasConversation} onSubmit={query => dispatch({ type: 'search/submit', query })} />
        {!hasConversation && <div id="topic" className="ask__hints" tabIndex={0}>
          <span className="ask__hints-label">提示</span>
          {state.project.mode !== 'sample' && (
            <button type="button" className="ask__hint" onClick={() => dispatch({ type: 'sample/open' })}>打开示例课题</button>
          )}
          {PRESETS.map(preset => (
            <button key={preset.id} type="button" className="ask__hint" onClick={() => dispatch({ type: 'preset/open', id: preset.id })}>
              {preset.label}
            </button>
          ))}
          <button type="button" className="ask__hint" disabled={loading} onClick={() => dispatch({ type: 'search/submit', query: 'reasoning agents and tool use' })}>
            试检索：reasoning agents and tool use
          </button>
          <button type="button" className="ask__hint" disabled={loading} onClick={() => dispatch({ type: 'search/submit', query: 'phishing detection TLS certificates' })}>
            试检索：phishing detection TLS
          </button>
          <span className="ask__hints-note">预设零请求；试检索查三源。</span>
        </div>}
      </div>

      <footer className="foot">
        <p className="foot__mode">
          <span className="badge badge--mode" title={state.project.mode === 'sample' ? '冻结示例' : '真实检索'}>
            {state.project.mode === 'sample' ? '冻结示例' : '真实检索'}
          </span>
          示例课题与真实结果始终分开标识。
        </p>
        <p>零模型调用 · 仅存本机 · 检索词仅发往本站 Function · Enter 发送 / Shift+Enter 换行。</p>
      </footer>
      </div>
      </>
      )}
    </main>
      </div>
      <div
        role="separator"
        aria-orientation="vertical"
        aria-label="调整右栏宽度"
        aria-valuemin={280}
        aria-valuemax={toolsMaxWidth()}
        aria-valuenow={toolsW}
        title="拖动调整右栏宽度，最大为屏幕宽度的 1/3"
        tabIndex={0}
        className="shell__resizer shell__resizer--right"
        onPointerDown={startDrag('tools')}
        onKeyDown={event => {
          if (event.key === 'ArrowLeft') { event.preventDefault(); setToolsW(w => clampWidth(w + 16, 280, toolsMaxWidth())); if (!toolsDrawer) setInspectorOpen(true) }
          if (event.key === 'ArrowRight') { event.preventDefault(); setToolsW(w => clampWidth(w - 16, 280, toolsMaxWidth())); if (!toolsDrawer) setInspectorOpen(true) }
        }}
      />
      <aside ref={node => { toolsCloseRef.current = node?.querySelector<HTMLButtonElement>('.shell__tools-close') ?? null }} className="shell__tools" aria-label="课题工具" aria-hidden={toolsDrawer && !toolsOpen ? true : undefined} inert={toolsDrawer && !toolsOpen} data-open={toolsOpen ? 'true' : 'false'}>
        <button type="button" className="shell__tools-close" onClick={closeTools}>关闭工具</button>
        <ToolWorkspace
          active={activeTool}
          expanded={toolsDrawer ? toolsOpen : inspectorOpen}
          onSelect={key => {
            const isOpen = toolsDrawer ? toolsOpen : inspectorOpen
            if (isOpen && activeTool === key) {
              if (toolsDrawer) closeTools()
              else setInspectorOpen(false)
              return
            }
            setActiveTool(key)
            if (toolsDrawer) {
              closeNav()
              setToolsOpen(true)
            } else setInspectorOpen(true)
          }}
          tools={[
            {
              key: 'screening', label: '筛选流程', hint: `当前 ${shownPapers.length} 篇 · 纳入与排除计数`, showTitle: false,
              node: <ScreeningFlow papers={shownPapers} />,
            },
            {
              key: 'matrix', label: '比较矩阵', hint: mx === null ? `已选 ${cmp.selection.length} 篇 · 选择论文与比较列` : `填入 ${mx.filled}/${mx.total} 格 · 未知 ${mx.unknown}`, showTitle: false,
              node: (
                <ComparisonMatrixView
                  papers={shownPapers}
                  selection={cmp.selection}
                  columns={viewColumns}
                  presetActive={cmp.presetActive && !isSample}
                  onTogglePreset={() => dispatch({ type: 'compare/preset/toggle' })}
                  matrix={displayMatrix ?? null}
                  statusText={matrixStatus}
                  alertText={matrixAlert}
                  compareDisabled={compareDisabled}
                  loading={comparing}
                  isSample={isSample}
                  customProvider={byoConfig === null ? undefined : PROVIDERS[byoConfig.provider].label}
                  noticeOpen={cmp.noticeOpen}
                  draftLabel={cmp.draftLabel}
                  onToggle={key => dispatch({ type: 'selection/toggle', key })}
                  onCompare={handleCompare}
                  onRetryCompare={handleCompare}
                  retryVisible={cmp.failure !== null}
                  attributionText={cmp.failure === null ? null : failureInfo(cmp.failure, state.project.decisions ?? []).text}
                  hasDraft={hasDraft}
                  canResume={canResume}
                  readingMode={readingMode}
                  onToggleReading={() => setReadingMode(mode => !mode)}
                  onResume={() => {
                    if (!canResume || cmp.noticeOpen) return
                    batcherRef.current?.cancel()
                    dispatch({ type: 'draft/resume' })
                  }}
                  onConfirmNotice={() => {
                    if (cmp.resumeKey !== undefined) { dispatch({ type: 'draft/confirm' }); return }
                    if (isSample || !selectionValid) return
                    dispatch({ type: 'compare/notice/cancel' })
                    offerCompare()
                  }}
                  onCancelNotice={() => dispatch({ type: 'compare/notice/cancel' })}
                  onOpenDraft={() => dispatch({ type: 'column/draft/open' })}
                  onDraft={label => dispatch({ type: 'column/draft/change', label })}
                  onCommitDraft={() => dispatch({ type: 'column/commit', at: now() })}
                  onRemoveColumn={key => dispatch({ type: 'column/remove', key, at: now() })}
                  onOpenEvidence={(paperId, columnKey) => { setEvidenceSeen(true); dispatch({ type: 'evidence/open', paperId, columnKey }) }}
                />
              ),
            },
            {
              key: 'followup', label: '追新', hint: state.project.lastCheckedAt === null ? '仅手动触发 · 检查新文献' : '已有检查记录 · 仅手动复查', showTitle: false,
              node: (
                <FollowUp
                  disabled={followDisabled}
                  loading={followLoading}
                  statusText={followStatus}
                  failureText={fu.failure === null ? null : `${SEARCH_ERROR_TEXT[fu.failure]}。`}
                  attributionText={fu.failure === null ? null : failureInfo(fu.failure, state.project.decisions ?? []).text}
                  fresh={fu.result?.fresh ?? []}
                  failedSources={fu.failure !== null ? [] : (fu.result?.failedSources ?? state.failedSources)}
                  lastCheckedAt={state.project.lastCheckedAt}
                  diffSummary={fu.result === null ? null : { stillVisible: fu.result.stillVisible, excluded: fu.result.excluded }}
                  onCheck={() => dispatch({ type: 'followup/submit' })}
                />
              ),
            },
            {
              key: 'writing', label: '写作导航', hint: '六步证据到写作 · 不调用模型',
              node: <WritingNavigator project={state.project} papers={shownPapers} matrix={displayMatrix ?? null} />,
            },
            {
              key: 'assistant', label: '科研助手', hint: '证据 grounded 综述草稿与研究方向 · 未知诚实',
              node: <AssistantPanel key={state.project.id} project={state.project} papers={shownPapers} matrix={displayMatrix ?? null} byoConfig={byoConfig} />,
            },
            {
              key: 'trace', label: '执行轨迹', hint: '决策、延迟与配额余量',
              node: (
                <AgentTrace
                  decisions={state.project.decisions ?? []}
                  phase={workflow.phase}
                  comparing={comparing}
                  latencyMs={latencyMs}
                  quotaRemaining={quotaRemaining}
                  open={traceOpen}
                  onToggle={() => setTraceOpen(open => !open)}
                  onAbort={() => {
                    const running = state.compare?.request
                    if (running === null || running === undefined) return
                    compareAbortRef.current?.abort()
                    record('abort', `${running.id}:abort`, '用户中断本次比较')
                    setWorkflow(machine => machine.send('idle'))
                    dispatch({ type: 'compare/abort', id: running.id })
                  }}
                />
              ),
            },
            {
              key: 'dashboard', label: '课题看板', hint: '课题、论文与证据汇总', showTitle: false,
              node: <Dashboard stats={dashboardStats(state.project, displayMatrix ?? null)} />,
            },
            {
              key: 'storyline', label: '故事线', hint: '按当前矩阵梳理论文角色与关系', showTitle: false,
              node: displayMatrix !== undefined
                ? <StorylineView matrix={displayMatrix} />
                : <p className="tool-workspace__empty">先完成一次比较，故事线才有角色与关系。</p>,
            },
            {
              key: 'mindmap', label: '文献导图', hint: '按来源分组的确定性思维导图，可导出 SVG',
              node: <MindMapView papers={shownPapers} center={state.project.query} />,
            },
            {
              key: 'contrast', label: '对照演示', hint: '构造示例 · 裸模型与证据闸差异', showTitle: false,
              node: <ContrastDemo />,
            },
            {
              key: 'overview', label: '课题概览', hint: mx === null ? `${shownPapers.length} 篇文献 · 尚无矩阵` : `${shownPapers.length} 篇 · 证据 ${mx.filled}/${mx.total} 格`, showTitle: false,
              node: (
                <InspectorRail
                  projectCount={allProjects.length}
                  paperCount={shownPapers.length}
                  filled={columnStats.reduce((s, c) => s + c.filled, 0)}
                  total={columnStats.reduce((s, c) => s + c.filled + c.unknown, 0)}
                  columns={columnStats}
                  sources={sourceStats}
                  lastCheckedAt={state.project.lastCheckedAt}
                  quotaLimit={60}
                  quotaRemaining={quotaRemaining}
                  customProvider={byoConfig === null ? undefined : PROVIDERS[byoConfig.provider].label}
                />
              ),
            },
          ]}
        />
      </aside>
      {toolsOpen && <button type="button" className="shell__tools-scrim" aria-label="关闭工具" onClick={closeTools} />}
      {settingsOpen && (
        <SettingsDialog
          config={byoConfig}
          onSave={config => {
            saveByoConfig(window.sessionStorage, config)
            setByoConfig(config)
            setSettingsOpen(false)
            pushToast('已启用自定义模型 API；Key 仅保留在当前标签页')
          }}
          onClear={() => {
            clearByoConfig(window.sessionStorage)
            setByoConfig(null)
            setSettingsOpen(false)
            pushToast('已停用自定义 API 并清除当前标签页中的 Key')
          }}
          onClose={() => setSettingsOpen(false)}
        />
      )}
      {evidence !== null && (
        <EvidenceDrawer
          paper={evidence.paper}
          cell={evidence.cell}
          columnLabel={evidence.columnLabel}
          onClose={() => dispatch({ type: 'evidence/close' })}
        />
      )}
      {deepRead !== null && (
        <DeepReadDrawer
          paper={deepRead}
          notes={state.project.annotations?.[deepRead.key] ?? {}}
          cats={state.project.annotationCats?.[deepRead.key] ?? {}}
          onNote={(index, note) => dispatch({ type: 'annotation/set', paperKey: deepRead.key, index, note })}
          onCat={(index, cat) => dispatch({ type: 'annotation/cat', paperKey: deepRead.key, index, cat })}
          onClose={() => setDeepRead(null)}
        />
      )}
      {toasts.length > 0 && <Toasts items={toasts} onDismiss={id => setToasts(list => list.filter(t => t.id !== id))} />}
      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} actions={paletteActions} />
    </div>
  )
}
