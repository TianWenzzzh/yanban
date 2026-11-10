import { useEffect, useReducer, useRef } from 'react'

import PaperLibrary, { type PendingExclusion } from './components/PaperLibrary'
import TopicSearch from './components/TopicSearch'
import { SEARCH_ERROR_TEXT, searchPapers, type SearchErrorCode } from './lib/api'
import { createProjectStore } from './lib/store'
import { projectToMarkdown, visiblePapers, type PaperFilter } from '../functions/core/export'
import type { Paper, PaperSource, PaperStatus } from '../functions/core/paper'
import { createProject, type Project } from '../functions/core/project'
import { APP_VERSION, productName } from './config'

const EMPTY_RESULT_TEXT = '没有找到论文，可缩短检索式或打开示例课题'

type Request = { id: number; query: string }
/** Where the displayed papers come from, so the cache is never presented as a fresh result. */
type Origin = 'none' | 'search' | 'restored'

type State = {
  project: Project
  filter: PaperFilter
  request: Request | null
  nextRequestId: number
  failure: SearchErrorCode | null
  pending: PendingExclusion
  origin: Origin
  failedSources: PaperSource[]
  saveWarning: boolean
  storageWarning: string | null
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

type Store = ReturnType<typeof createProjectStore>

function now(): string {
  return new Date().toISOString()
}

function replacePapers(project: Project, papers: Paper[], at: string): Project {
  return { ...project, papers, seenKeys: [...new Set([...project.seenKeys, ...papers.map(paper => paper.key)])], updatedAt: at }
}

/** Exported as a unit-test seam: the stale-requestId guard is invisible to the browser e2e, because abort prevents the old response from ever arriving. */
export function reducer(state: State, action: Action): State {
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
  }
}

function initialState(store: Store): State {
  const base: State = {
    project: createProject(''),
    filter: 'all',
    request: null,
    nextRequestId: 0,
    failure: null,
    pending: null,
    origin: 'none',
    failedSources: [],
    saveWarning: false,
    storageWarning: null,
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
    origin: 'restored',
    // Opening one project is Task 8's scope; a multi-project store must never be rewritten.
    storageWarning: stored.length > 1
      ? `本机存有 ${stored.length} 个课题，本版本只打开第一个，其余课题未被修改。` : null,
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

  // Single store instance, saved only after a state change that produced a new Project.
  const savedRef = useRef<Project | null>(null)
  useEffect(() => {
    if (savedRef.current === null) {
      savedRef.current = state.project
      return
    }
    if (savedRef.current === state.project) return
    savedRef.current = state.project
    if (state.storageWarning !== null) return
    const result = store.saveProjects([state.project])
    if (!result.ok) dispatch({ type: 'storage/failed' })
  }, [state, store])

  const loading = state.request !== null
  const paperCount = state.project.papers.length

  let statusText = '输入课题后点击检索，结果只保存在这台设备。'
  if (loading) statusText = `正在检索：${state.request?.query}…`
  else if (state.failure !== null) {
    statusText = paperCount === 0
      ? '检索未成功，本机没有可展示的缓存结果。'
      : `检索未成功，当前展示的是缓存结果：${state.project.query} · ${paperCount} 篇`
  }
  else if (state.origin === 'search') statusText = `检索完成：${state.project.query} · 找到 ${paperCount} 篇`
  else if (state.origin === 'restored') statusText = `已从本机缓存恢复上次结果：${state.project.query} · ${paperCount} 篇`
  if (!loading && state.failure === null && state.origin !== 'none' && state.failedSources.length > 0) {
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
  else if (state.origin === 'search') emptyText = EMPTY_RESULT_TEXT
  else if (state.origin === 'restored') emptyText = `本机缓存的课题「${state.project.query}」没有论文。`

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

      <footer className="foot">
        <p>检索结果来自本站 Function；示例课题与真实结果始终分开标识。</p>
      </footer>
    </main>
  )
}
