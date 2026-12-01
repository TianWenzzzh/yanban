import { useState } from 'react'

import { splitSentences, sentenceSuggestions, ANNOTATION_CATEGORIES, categoryColor } from '../../functions/core/deepread'
import type { Paper } from '../../functions/core/paper'
import type { ByoConfig } from '../lib/byo-api'
import { runCanvasInsight, runCanvasQa } from '../lib/canvas-llm'
import type { CanvasInsight, CanvasAnswer } from '../../functions/core/canvas-ai'
import EvalCard from './EvalCard'

type Props = {
  paper: Paper
  notes: Record<number, string>
  cats: Record<number, string>
  byoConfig: ByoConfig | null
  onNote(index: number, note: string): void
  onCat(index: number, cat: string): void
  onTranslate?(text: string): Promise<string>
  /** Reading window hides the journal-metric/source card; the workbench drawer keeps it. */
  showEvalCard?: boolean
}

const MIN_FONT = 13
const MAX_FONT = 22
const STATUS_LABEL = { evidence: '引句命中', speculation: '推测', unknown: '未知' } as const

/** In-page reading canvas: close-reading + local annotation + font-size + translation, plus
 *  evidence-grounded AI insight and Q&A over the abstract (BYO model, honest unknowns). */
export default function CanvasPanel({ paper, notes, cats, byoConfig, onNote, onCat, onTranslate, showEvalCard = true }: Props) {
  const [font, setFont] = useState(15)
  const [translated, setTranslated] = useState<string | null>(null)
  const [translating, setTranslating] = useState(false)
  const [showTranslation, setShowTranslation] = useState(false)
  const [translateError, setTranslateError] = useState<string | null>(null)
  const [insight, setInsight] = useState<CanvasInsight | null>(null)
  const [insightBusy, setInsightBusy] = useState(false)
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState<CanvasAnswer | null>(null)
  const [qaBusy, setQaBusy] = useState(false)
  const sentences = splitSentences(paper.abstract)

  const translate = async () => {
    if (onTranslate === undefined || paper.abstract === '') return
    if (translated !== null) { setShowTranslation(open => !open); return }
    setTranslating(true)
    setTranslateError(null)
    try {
      setTranslated(await onTranslate(paper.abstract))
      setShowTranslation(true)
    } catch (error) {
      setTranslateError(error instanceof Error ? error.message : '翻译失败，请稍后重试')
    } finally {
      setTranslating(false)
    }
  }
  const generateInsight = async () => {
    if (insightBusy) return
    setInsightBusy(true)
    try {
      setInsight(await runCanvasInsight(paper, byoConfig))
    } finally {
      setInsightBusy(false)
    }
  }
  const ask = async () => {
    const query = question.trim()
    if (query === '' || qaBusy) return
    setQaBusy(true)
    try {
      setAnswer(await runCanvasQa(paper, query, byoConfig))
    } finally {
      setQaBusy(false)
    }
  }

  return (
    <section className="canvas" aria-label={`画布：${paper.title}`}>
      <div className="canvas__bar">
        <div className="canvas__font" role="group" aria-label="字号调整">
          <button type="button" aria-label="减小字号" disabled={font <= MIN_FONT} onClick={() => setFont(f => Math.max(MIN_FONT, f - 1))}>A−</button>
          <span className="canvas__font-value" aria-live="polite">{font}px</span>
          <button type="button" aria-label="增大字号" disabled={font >= MAX_FONT} onClick={() => setFont(f => Math.min(MAX_FONT, f + 1))}>A＋</button>
        </div>
        {onTranslate !== undefined && paper.abstract !== '' && (
          <button type="button" className="canvas__translate" aria-pressed={showTranslation} disabled={translating} onClick={translate}>
            {translating ? '翻译中…' : showTranslation ? '隐藏译文' : translated !== null ? '显示译文' : '中文翻译'}
          </button>
        )}
        <button type="button" className="canvas__translate" onClick={generateInsight} disabled={insightBusy}>
          {insightBusy ? '解读中…' : '智能解读'}
        </button>
      </div>
      {translateError !== null && <p className="canvas__error" role="alert">{translateError}</p>}
      <h3 className="canvas__title">{paper.title}</h3>
      <p className="canvas__meta">
        {paper.authors.length > 0 ? paper.authors.join('、') : '作者未知'}
        {' · '}{paper.year ?? '年份未知'}{' · '}{paper.source}
        {paper.doi ? ` · DOI：${paper.doi}` : ''}
      </p>
      {showEvalCard && <EvalCard paper={paper} />}

      {insight !== null && (
        <div className="canvas__insight">
          <h4 className="canvas__subhead">智能解读（模型·引句命中，不证明语义蕴含）</h4>
          {insight.notices.map(notice => <p key={notice} className="canvas__notice" role="status">{notice}</p>)}
          {insight.tldr !== '' && <p className="canvas__tldr">{insight.tldr}</p>}
          <ul className="canvas__points">
            {insight.points.map((point, index) => (
              <li key={index} className={`canvas__point canvas__point--${point.status}`}>
                <span className="canvas__point-label">{point.label}</span>
                <span className="canvas__point-status">{STATUS_LABEL[point.status]}</span>
                <p className="canvas__point-text">{point.text}</p>
                {point.span !== '' && <p className="canvas__point-span">引句：{point.span}</p>}
              </li>
            ))}
          </ul>
          {insight.points.length === 0 && insight.notices.length === 0 && <p className="canvas__notice">摘要未给出可核验要点。</p>}
        </div>
      )}

      <div className="canvas__qa">
        <h4 className="canvas__subhead">问这篇论文（基于摘要）</h4>
        <div className="canvas__qa-field">
          <label className="visually-hidden" htmlFor="canvas-question">向这篇论文提问</label>
          <input
            id="canvas-question"
            type="text"
            value={question}
            maxLength={200}
            placeholder="例如：这篇论文的核心方法是什么？"
            onChange={event => setQuestion(event.target.value)}
            onKeyDown={event => { if (event.key === 'Enter' && !event.nativeEvent.isComposing) { event.preventDefault(); void ask() } }}
          />
          <button type="button" onClick={ask} disabled={qaBusy || question.trim() === ''}>{qaBusy ? '思考中…' : '提问'}</button>
        </div>
        {answer !== null && (
          <div className={`canvas__answer canvas__answer--${answer.status}`} role="status">
            <span className="canvas__point-status">{STATUS_LABEL[answer.status]}</span>
            {answer.status === 'unknown'
              ? (answer.notice !== undefined
                ? <p className="canvas__point-text" role="alert">{answer.notice}</p>
                : <p className="canvas__point-text">摘要未覆盖这个问题，保留未知；需查阅全文或补充来源。</p>)
              : (
                <>
                  <p className="canvas__point-text">{answer.answer}</p>
                  {answer.span !== '' && <p className="canvas__point-span">引句：{answer.span}</p>}
                </>
              )}
          </div>
        )}
      </div>

      <div className="canvas__body" style={{ fontSize: `${font}px` }}>
        <p className="canvas__abstract">{paper.abstract === '' ? '暂无摘要。' : paper.abstract}</p>
        {showTranslation && translated !== null && (
          <p className="canvas__translation" lang="zh">{translated}</p>
        )}
      </div>
      <div className="deepread__legend" role="group" aria-label="批注分类">
        {ANNOTATION_CATEGORIES.map(c => (
          <span key={c.id} className="deepread__legend-item"><i style={{ background: c.color }} />{c.label}</span>
        ))}
      </div>
      <ol className="deepread__list">
        {sentences.map((sentence, index) => {
          const suggestions = sentenceSuggestions(sentence)
          const note = notes[index] ?? ''
          const cat = cats[index] ?? 'view'
          return (
            <li key={index} className="deepread__sentence" style={{ borderLeftColor: categoryColor(cat) }}>
              <p className="deepread__text" style={{ fontSize: `${font}px` }}><span className="deepread__idx">{index + 1}</span>{sentence}</p>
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
                    <button key={s.id} type="button" className="chip" title="采纳为批注" onClick={() => onNote(index, note === '' ? s.text : `${note}\n${s.text}`)}>
                      {s.text}
                    </button>
                  ))}
                </div>
              )}
              <label className="visually-hidden" htmlFor={`canvas-note-${index}`}>第{index + 1}句批注</label>
              <textarea
                id={`canvas-note-${index}`}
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
      {paper.url !== '' && (
        <a className="canvas__source" href={paper.url} target="_blank" rel="noreferrer noopener">在原文网站打开（新标签）</a>
      )}
    </section>
  )
}