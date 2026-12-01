import { useEffect, useRef } from 'react'

import { splitSentences, sentenceSuggestions, ANNOTATION_CATEGORIES, categoryColor } from '../../functions/core/deepread'
import type { Paper } from '../../functions/core/paper'
import EvalCard from './EvalCard'

type Props = {
  paper: Paper
  notes: Record<number, string>
  cats: Record<number, string>
  onNote(index: number, note: string): void
  onCat(index: number, cat: string): void
  onClose(): void
}

/** Structured sentence-level deep reading with human-authored local annotations.
 *  Deterministic suggestions are cues to adopt or ignore; nothing is auto-applied.
 *  Annotations carry one of four anchored categories (观点/方法/数据/疑问). */
export default function DeepReadDrawer({ paper, notes, cats, onNote, onCat, onClose }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)
  const originRef = useRef<HTMLElement | null>(null)
  const closeRef = useRef(onClose)
  closeRef.current = onClose

  useEffect(() => {
    const dialog = dialogRef.current
    if (dialog === null) return undefined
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

  const sentences = splitSentences(paper.abstract)

  return (
    <dialog ref={dialogRef} className="drawer deepread" aria-modal="true" aria-labelledby="deepread-title">
      <div className="drawer__head">
        <h2 id="deepread-title">逐句精读</h2>
        <button type="button" onClick={() => dialogRef.current?.close()}>关闭精读</button>
      </div>
      <h3 className="drawer__paper">{paper.title}</h3>
      <p className="drawer__note">把深度思考留给你：下面是结构化逐句原文与确定性提示，批注只存本机、可随时修改或删除。</p>
      <EvalCard paper={paper} />
      <div className="deepread__legend" role="group" aria-label="批注分类">
        {ANNOTATION_CATEGORIES.map(c => (
          <span key={c.id} className="deepread__legend-item"><i style={{ background: c.color }} />{c.label}</span>
        ))}
      </div>
      {sentences.length === 0 && <p className="drawer__abstract">暂无摘要。</p>}
      <ol className="deepread__list">
        {sentences.map((sentence, index) => {
          const suggestions = sentenceSuggestions(sentence)
          const note = notes[index] ?? ''
          const cat = cats[index] ?? 'view'
          return (
            <li key={index} className="deepread__sentence" style={{ borderLeftColor: categoryColor(cat) }}>
              <p className="deepread__text"><span className="deepread__idx">{index + 1}</span>{sentence}</p>
              <div className="deepread__cats" role="group" aria-label={`第${index + 1}句批注分类`}>
                {ANNOTATION_CATEGORIES.map(c => (
                  <button
                    key={c.id}
                    type="button"
                    className={`deepread__cat${cat === c.id ? ' on' : ''}`}
                    style={{ ['--cat' as string]: c.color }}
                    aria-pressed={cat === c.id}
                    onClick={() => onCat(index, c.id)}
                  >
                    {c.label}
                  </button>
                ))}
              </div>
              {suggestions.length > 0 && (
                <div className="deepread__sugs" role="group" aria-label={`第${index + 1}句提示`}>
                  {suggestions.map(s => (
                    <button
                      key={s.id}
                      type="button"
                      className="chip"
                      title="采纳为批注"
                      onClick={() => onNote(index, note === '' ? s.text : `${note}\n${s.text}`)}
                    >
                      {s.text}
                    </button>
                  ))}
                </div>
              )}
              <label className="visually-hidden" htmlFor={`deepread-note-${index}`}>第{index + 1}句批注</label>
              <textarea
                id={`deepread-note-${index}`}
                className="deepread__note"
                rows={2}
                placeholder="写下你的批注（只存本机）…"
                value={note}
                onChange={event => onNote(index, event.target.value)}
              />
            </li>
          )
        })}
      </ol>
    </dialog>
  )
}
