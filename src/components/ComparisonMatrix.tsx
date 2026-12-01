import { useEffect, useRef } from 'react'

import type { ComparisonColumn, ComparisonMatrix } from '../../functions/core/matrix'
import { UNKNOWN } from '../../functions/core/matrix'
import { DEFAULT_COLUMNS } from '../../functions/core/project'
import type { Paper } from '../../functions/core/paper'
import { isRetractedOrUpdated } from '../../functions/core/evalcard'
import { MAX_COMPARE_PAPERS, MIN_COMPARE_PAPERS } from '../../functions/shared/config/limits'
import Skeleton from './Skeleton'
import './ComparisonMatrix.css'

/** Wording pinned by `e2e/matrix.mjs`: these sentences are the acceptance contract. */
export const NO_ABSTRACT_NOTE = '缺少摘要，不能比较'
export const RETRACTED_NOTE = '已撤稿，不能比较'
export const MAX_SELECTED_NOTE = '最多比较 4 篇，请先取消一篇'
export const UNKNOWN_CELL_NOTE = '摘要中未找到可核验依据'
export const PRIVACY_NOTICE = '所选标题、摘要和列将发往文献 Function 与模型提供方；排除理由和完整课题不会发送。'

export const MIN_SELECTED = MIN_COMPARE_PAPERS
export const MAX_SELECTED = MAX_COMPARE_PAPERS
export const MAX_CUSTOM_COLUMNS = 2
export const MAX_LABEL_CHARS = 40
/** The four Task 3 default columns are never removable, so the custom count stays exact. */
export const DEFAULT_COLUMN_KEYS = new Set(DEFAULT_COLUMNS.map(column => column.key))

type Props = {
  /** The same visible array the library and the exports consume. */
  papers: Paper[]
  selection: string[]
  columns: ComparisonColumn[]
  matrix: ComparisonMatrix | null
  statusText: string
  alertText: string | null
  compareDisabled: boolean
  loading: boolean
  isSample: boolean
  customProvider?: string
  noticeOpen: boolean
  /** A non-null draft label is the one open custom-column editor row. */
  draftLabel: string | null
  presetActive: boolean
  onTogglePreset(): void
  retryVisible: boolean
  attributionText: string | null
  hasDraft: boolean
  canResume: boolean
  readingMode: boolean
  onToggleReading(): void
  onResume(): void
  onToggle(key: string): void
  onCompare(): void
  onRetryCompare(): void
  onConfirmNotice(): void
  onCancelNotice(): void
  onOpenDraft(): void
  onDraft(label: string): void
  onCommitDraft(): void
  onRemoveColumn(key: string): void
  onOpenEvidence(paperId: string, columnKey: string): void
}

export default function ComparisonMatrix({
  papers, selection, columns, matrix, statusText, alertText, compareDisabled, loading, isSample,
  noticeOpen, draftLabel, presetActive, onTogglePreset, retryVisible, onToggle, onCompare, onRetryCompare, onConfirmNotice, onCancelNotice,
  customProvider,
  onOpenDraft, onDraft, onCommitDraft, onRemoveColumn, onOpenEvidence,
  attributionText, hasDraft, canResume, readingMode, onToggleReading, onResume,
}: Props) {
  const selectedKeys = new Set(isSample ? papers.map(paper => paper.key) : selection)
  const atMaximum = selectedKeys.size >= MAX_SELECTED
  const customColumns = columns.filter(column => !DEFAULT_COLUMN_KEYS.has(column.key))
  const canAddColumn = !isSample && customColumns.length < MAX_CUSTOM_COLUMNS && draftLabel === null
  // F5: the App status receipt is the single source of selection guidance.
  const meterTotal = matrix === null ? 0 : matrix.rows.length * columns.length
  const meterFilled = matrix === null ? 0 : matrix.rows.reduce((sum, row) => sum + columns.filter(column => {
    const cell = row.cells[column.key]
    return cell !== undefined && cell.value !== UNKNOWN
  }).length, 0)
  const meterPct = meterTotal === 0 ? 0 : Math.round((meterFilled / meterTotal) * 100)

  // F4: the inline alertdialog follows the ProjectSwitcher delete-dialog pattern without a native
  // modal — opening moves focus to the safe default action (取消), closing hands it back to whatever
  // opened the notice (the 开始比较 button). Escape is handled on the notice itself.
  const cancelRef = useRef<HTMLButtonElement>(null)
  const originRef = useRef<HTMLElement | null>(null)
  const wasNoticeOpen = useRef(false)
  useEffect(() => {
    if (noticeOpen) {
      originRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
      wasNoticeOpen.current = true
      cancelRef.current?.focus()
      return
    }
    if (wasNoticeOpen.current) {
      wasNoticeOpen.current = false
      const origin = originRef.current
      if (origin !== null && origin.isConnected) origin.focus()
    }
  }, [noticeOpen])

  return (
    <section className={readingMode ? 'matrix reading-mode' : 'matrix'} aria-labelledby="matrix-title" aria-busy={loading}>
      <h2 id="matrix-title">比较矩阵</h2>

      <fieldset className="matrix__select">
        <legend>选择比较论文（{MIN_SELECTED}–{MAX_SELECTED} 篇）</legend>
        {papers.length === 0 && <p className="matrix__hint">先检索或打开一个课题，再选择论文比较。</p>}
        <ul className="matrix__options">
          {papers.map(paper => {
            const missingAbstract = paper.abstract.trim() === ''
            const retracted = isRetractedOrUpdated(paper)
            // The maximum never hides a paper that is already selected: only the extra ones lock.
            const blocked = !isSample && !selectedKeys.has(paper.key) && atMaximum
            const checked = selectedKeys.has(paper.key)
            const note = retracted ? RETRACTED_NOTE : missingAbstract ? NO_ABSTRACT_NOTE : blocked ? MAX_SELECTED_NOTE : null
            return (
              <li key={paper.key}>
                <label className="matrix__option" htmlFor={`select-${paper.key}`}>
                  <input
                    id={`select-${paper.key}`}
                    type="checkbox"
                    checked={checked}
                    disabled={isSample || missingAbstract || blocked || retracted}
                    onChange={() => onToggle(paper.key)}
                  />
                  <span>《{paper.title}》</span>
                </label>
                {note !== null && <span className="matrix__note">{note}</span>}
              </li>
            )
          })}
        </ul>
        {isSample && <p className="matrix__hint">冻结示例的矩阵来自快照缓存，不需要也不会发起比较请求。</p>}
      </fieldset>

      <div className="matrix__columns">
        <h3>比较列</h3>
        <button type="button" aria-pressed={presetActive} onClick={onTogglePreset} disabled={isSample}>审读视角</button>
        <button type="button" aria-pressed={readingMode} onClick={onToggleReading}>阅读模式</button>
        <ul className="matrix__column-list">
          {columns.map(column => {
            const removable = !presetActive && !DEFAULT_COLUMN_KEYS.has(column.key)
            return (
              <li key={column.key}>
                <span className="matrix__column">{column.label}</span>
                {removable && (
                  <button
                    type="button"
                    className="matrix__column-remove"
                    aria-label={`移除自定义列「${column.label}」`}
                    onClick={() => onRemoveColumn(column.key)}
                  >
                    移除
                  </button>
                )}
              </li>
            )
          })}
          {draftLabel !== null && (
            <li className="matrix__draft">
              <label htmlFor="custom-column">自定义列名称</label>
              <input
                id="custom-column"
                type="text"
                value={draftLabel}
                maxLength={MAX_LABEL_CHARS}
                placeholder="例如：样本量"
                onChange={event => onDraft(event.target.value)}
              />
              <button type="button" onClick={onCommitDraft}>添加此列</button>
            </li>
          )}
        </ul>
        {canAddColumn && <button type="button" onClick={onOpenDraft}>添加自定义列</button>}
        {!canAddColumn && draftLabel === null && customColumns.length >= MAX_CUSTOM_COLUMNS && (
          <p className="matrix__hint">自定义列最多 {MAX_CUSTOM_COLUMNS} 个，添加新列需先移除一个。</p>
        )}
      </div>

      <div className="matrix__submit">
        <button type="button" className="btn--primary" onClick={onCompare} disabled={compareDisabled}>开始比较</button>
        <p role="status" aria-live="polite" data-state={loading ? 'loading' : 'idle'}>{statusText}</p>
        {alertText !== null && (
          <>
            <p role="alert" className="alert">{alertText}</p>
            {attributionText !== null && <p className="failure-attribution">{attributionText}</p>}
            {retryVisible && <button type="button" onClick={onRetryCompare}>重试</button>}
          </>
        )}
        {hasDraft && (canResume
          ? <button type="button" className="draft-resume" onClick={onResume}>继续上次未完成的比较</button>
          : <p className="matrix__hint">课题、文献或比较列已变更，请重新选择后开始比较。</p>)}
      </div>

      {noticeOpen && (
        <div
          className="matrix__privacy"
          role="alertdialog"
          aria-labelledby="privacy-title"
          onKeyDown={event => {
            if (event.key === 'Escape') {
              event.preventDefault()
              onCancelNotice()
              return
            }
            if (event.key === 'Tab') {
              // A modal alertdialog must not let Tab walk into the background shell behind it.
              const focusable = [...event.currentTarget.querySelectorAll<HTMLButtonElement>('button')]
              if (focusable.length === 0) return
              event.preventDefault()
              const index = focusable.indexOf(document.activeElement as HTMLButtonElement)
              const step = event.shiftKey ? -1 : 1
              focusable[(index + step + focusable.length) % focusable.length]?.focus()
            }
          }}
        >
          <h3 id="privacy-title">发送前请确认</h3>
          <p>{customProvider === undefined ? PRIVACY_NOTICE : `所选标题、摘要和列将从浏览器直接发往 ${customProvider}；API Key 只用于该提供方，排除理由和完整课题不会发送。`}</p>
          <button type="button" className="btn--primary" onClick={onConfirmNotice}>确认发送并比较</button>
          <button ref={cancelRef} type="button" onClick={onCancelNotice}>取消</button>
        </div>
      )}

      {loading && matrix === null && (
        <div className="matrix__skeleton" aria-hidden="true">
          {[0, 1, 2, 3, 4, 5].map(i => <Skeleton key={i} className="skeleton--cell" />)}
        </div>
      )}

      {matrix !== null && (
          <>
            <p className="matrix__meter">
              <span>引句填格（逐字命中，不证明语义蕴含）</span>
              <span className="matrix__meter-bar" aria-hidden="true">
                <span className="matrix__meter-fill" style={{ width: `${meterPct}%` }} />
              </span>
              <span>{meterFilled}/{meterTotal}</span>
            </p>
            <div className="matrix__scroll">
            <table className="matrix__table">
              <caption className="visually-hidden">
                比较矩阵：{matrix.rows.length} 篇论文 × {columns.length} 个比较列
              </caption>
              <thead>
                <tr>
                  <th scope="col">论文</th>
                  {columns.map(column => <th key={column.key} scope="col">{column.label}</th>)}
                </tr>
              </thead>
              <tbody>
                {matrix.rows.map(row => (
                  <tr key={row.id}>
                    <th scope="row">{row.title}</th>
                    {columns.map(column => {
                      const cell = row.cells[column.key]
                      if (cell === undefined || cell.value === UNKNOWN) {
                        return <td key={column.key}>{UNKNOWN_CELL_NOTE}</td>
                      }
                      return (
                        <td key={column.key}>
                          <button
                            type="button"
                            className="matrix__cell"
                            aria-label={`查看证据：《${row.title}》的「${column.label}」，${cell.value}`}
                            onClick={() => onOpenEvidence(row.id, column.key)}
                          >
                            {cell.value}
                          </button>
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
            </div>
          </>
        )}
    </section>
  )
}
