import { useEffect, useRef } from 'react'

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
  const at = abstract.indexOf(evidence)
  if (at < 0) return null
  return { before: abstract.slice(0, at), matched: evidence, after: abstract.slice(at + evidence.length) }
}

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

  return (
    <dialog ref={dialogRef} className="drawer" aria-modal="true" aria-labelledby="drawer-title">
      <div className="drawer__head">
        <h2 id="drawer-title">证据原文</h2>
        <button type="button" onClick={() => dialogRef.current?.close()}>关闭证据</button>
      </div>
      <p className="drawer__column">比较列：{columnLabel}</p>
      <h3 className="drawer__paper">{paper.title}</h3>
      <p className="drawer__value">结论：{cell.value}</p>
      {mark === null
        ? (
          <>
            <p className="drawer__abstract">{paper.abstract === '' ? '暂无摘要。' : paper.abstract}</p>
            <p className="drawer__note">这条依据不在这篇摘要的连续原文中，所以没有高亮。</p>
          </>
        )
        : <p className="drawer__abstract">{mark.before}<mark>{mark.matched}</mark>{mark.after}</p>}
    </dialog>
  )
}
