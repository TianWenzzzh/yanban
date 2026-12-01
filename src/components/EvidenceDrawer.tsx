import { useEffect, useRef, useState } from 'react'

import { cellAttribution, extendedCellAttribution, type GuardKind } from '../../functions/core/attribution'
import { evidenceSpan } from '../../functions/core/diagnose'
import EvalCard from './EvalCard'
import { extractConditions, verbatimSentence } from '../../functions/core/factcard'
import { evidenceStrength } from '../../functions/core/evidence-strength'
import type { MatrixCell } from '../../functions/core/matrix'
import type { Paper } from '../../functions/core/paper'

type Props = {
  /** The browser-side paper: its title and abstract are the only evidence the drawer may show. */
  paper: Paper
  columnLabel: string
  cell: MatrixCell
  onClose(): void
}

/**
 * Splits the abstract at the exact evidence position. `null` means the evidence is not verbatim
 * abstract text (it can only be in the title, or the payload was never validated), so nothing is
 * highlighted rather than marking a near match.
 */
function highlight(abstract: string, evidence: string): { before: string; matched: string; after: string } | null {
  if (evidence === '') return null
  const span = evidenceSpan(abstract, evidence)
  if (span === null) return null
  return { before: abstract.slice(0, span.start), matched: abstract.slice(span.start, span.end), after: abstract.slice(span.end) }
}

const SOURCE_LABEL: Record<string, string> = { crossref: 'Crossref', openalex: 'OpenAlex', arxiv: 'arXiv', sample: '冻结示例' }

export default function EvidenceDrawer({ paper, columnLabel, cell, onClose }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const originRef = useRef<HTMLElement | null>(null)
  const closeRef = useRef(onClose)
  closeRef.current = onClose

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog === null) return undefined
    // Captured before `showModal()` moves focus, so closing can hand it back to the cell.
    originRef.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
    if (!dialog.open) dialog.showModal()
    const handleClose = () => {
      const origin = originRef.current
      if (origin !== null && origin.isConnected) origin.focus()
      closeRef.current()
    }
    dialog.addEventListener('close', handleClose)
    return () => { dialog.removeEventListener('close', handleClose) }
  }, [])

  const mark = highlight(paper.abstract, cell.evidence)
  const [copyState, setCopyState] = useState<'idle' | 'ok' | 'fail'>('idle')
  const [verbatimState, setVerbatimState] = useState<'idle' | 'ok' | 'fail'>('idle')
  const citation = `${paper.title}（${paper.year ?? '无年份'}）. 结论：${cell.value}。依据：${cell.evidence === '' ? '无连续原文依据' : cell.evidence}`
  const copyCitation = () => {
    if (navigator.clipboard === undefined) { setCopyState('fail'); return }
    navigator.clipboard.writeText(citation).then(() => setCopyState('ok')).catch(() => setCopyState('fail'))
  }
  const copyVerbatim = () => {
    if (navigator.clipboard === undefined) { setVerbatimState('fail'); return }
    navigator.clipboard.writeText(verbatimSentence(cell)).then(() => setVerbatimState('ok')).catch(() => setVerbatimState('fail'))
  }
  const attribution = cellAttribution(cell, paper.abstract)
  const extended = extendedCellAttribution(cell, paper.abstract)
  const conditions = extractConditions(cell.evidence)
  const STATE_LABEL: Record<string, string> = { span: '在所引原文内', 'abstract-only': '仅摘要他句', missing: '原文未出现' }
  const KIND_LABEL: Record<GuardKind, string> = { chinese: '中文数字', percent: '百分号', negative: '负号', version: '版本号' }

  return (
    <dialog ref={dialogRef} className="drawer" aria-modal="true" aria-labelledby="drawer-title">
      <div className="drawer__head">
        <h2 id="drawer-title">证据原文</h2>
        <button type="button" onClick={() => dialogRef.current?.close()}>关闭证据</button>
      </div>
      <p className="drawer__column">比较列：{columnLabel}</p>
      <h3 className="drawer__paper">{paper.title}</h3>
      <p className="drawer__value">结论：{cell.value}</p>
      <p className="drawer__note">摘要级核对：依据为摘要连续原文，不承诺页码与全文。</p>
      {mark === null
        ? (
          <>
            <p className="drawer__abstract">{paper.abstract === '' ? '暂无摘要。' : paper.abstract}</p>
            <p className="drawer__note">这条依据不在这篇摘要的连续原文中，所以没有高亮。</p>
          </>
        )
        : <p className="drawer__abstract">{mark.before}<mark>{mark.matched}</mark>{mark.after}</p>}
      <ul className="drawer__meta">
        <li>来源：{SOURCE_LABEL[paper.source] ?? paper.source}</li>
        <li>年份：{paper.year ?? '未知'}</li>
        {paper.doi !== null && paper.doi !== '' && <li>DOI：{paper.doi}</li>}
      </ul>
      <p className="drawer__conditions">适用条件：{conditions.length > 0 ? conditions.join('；') : '原文未声明'}</p>
      <p className="drawer__strength">证据强度：{evidenceStrength(cell.evidence).label}</p>
      <section className="drawer__audit" aria-label="数字与专名核对">
        <h3>数字与专名核对</h3>
        <ul className="drawer__tokens">
          {attribution.perToken.map(t => (
            <li key={t.token} data-state={t.state}>
              <span className="drawer__token">{t.token}</span>
              <span className="drawer__token-state">{STATE_LABEL[t.state]}</span>
            </li>
          ))}
        </ul>
      </section>
      <section className="drawer__audit drawer__extended" aria-label="扩展边界核对">
        <h3>扩展边界核对</h3>
        <p className="drawer__note">仅供核对，不改变矩阵判定。</p>
        {extended.length === 0
          ? <p className="drawer__note">未检出中文数字、百分号、负号或版本号。</p>
          : (
            <ul className="drawer__tokens">
              {extended.map((t, index) => (
                <li key={`${t.kind}:${t.token}:${index}`} data-state={t.state} data-kind={t.kind}>
                  <span className="drawer__token">{t.token}</span>
                  <span className="drawer__token-state">{KIND_LABEL[t.kind]} · {STATE_LABEL[t.state]}</span>
                </li>
              ))}
            </ul>
          )}
      </section>
      <EvalCard paper={paper} grade={evidenceStrength(cell.evidence).grade} />
      <div className="drawer__tools">
        <button type="button" onClick={copyVerbatim}>复制逐字句</button>
        <button type="button" onClick={copyCitation}>复制引用</button>
        <p role="status">{verbatimState === 'ok' ? '逐字句已复制：含适用条件与原文。' : verbatimState === 'fail' ? '复制失败：浏览器未允许剪贴板。' : copyState === 'ok' ? '引用已复制到剪贴板。' : copyState === 'fail' ? '复制失败：浏览器未允许剪贴板。' : '默认复制逐字句（条件＋原文）；复制引用为改述句。'}</p>
      </div>
    </dialog>
  )
}
