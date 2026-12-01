import CanvasPanel from './CanvasPanel'
import type { ByoConfig } from '../lib/byo-api'
import type { Paper } from '../../functions/core/paper'

type Props = {
  paper: Paper | null
  notes: Record<number, string>
  cats: Record<number, string>
  byoConfig: ByoConfig | null
  onNote(index: number, note: string): void
  onCat(index: number, cat: string): void
  onTranslate?(text: string): Promise<string>
  onBack(): void
}

/** Dedicated full-screen reading window opened by clicking a paper title; the workbench rail no
 *  longer hosts the canvas. Journal-metric/source cards are intentionally omitted here so the
 *  reading surface stays focused on the abstract, translation and annotations. */
export default function ReadingView({ paper, notes, cats, byoConfig, onNote, onCat, onTranslate, onBack }: Props) {
  return (
    <div className="reading">
      <header className="reading__bar">
        <button type="button" className="reading__back" onClick={onBack}>返回工作台</button>
        <p className="reading__hint">专用阅读窗 · 原文精读 · 字号调节 · 中英翻译 · 本地批注</p>
      </header>
      {paper === null ? (
        <p className="canvas__empty">未找到该文献；请返回工作台从对话或文献库重新打开。</p>
      ) : (
        <CanvasPanel
          key={paper.key}
          paper={paper}
          notes={notes}
          cats={cats}
          byoConfig={byoConfig}
          onNote={onNote}
          onCat={onCat}
          onTranslate={onTranslate}
          showEvalCard={false}
        />
      )}
    </div>
  )
}