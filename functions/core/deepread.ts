/** Structured, AI-friendly sentence reading aid (borrowed from SlashSci's sentence-level
 *  interpretation and WorkBuddy's annotation-style suggestions). Deterministic, zero-model:
 *  suggestions are cues for the human to verify, never auto-applied conclusions. */

export type SentenceSuggestion = { id: 'number' | 'proper' | 'limitation' | 'method'; text: string }

/** Four anchored annotation categories (borrowed from SlashSci's 观点/方法/数据/疑问). */
export const ANNOTATION_CATEGORIES = [
  { id: 'view', label: '观点', color: '#3b82c4' },
  { id: 'method', label: '方法', color: '#3f9a5a' },
  { id: 'data', label: '数据', color: '#c9a227' },
  { id: 'question', label: '疑问', color: '#d0604c' },
] as const

export type AnnotationCategoryId = typeof ANNOTATION_CATEGORIES[number]['id']

export function categoryLabel(id: string): string {
  return ANNOTATION_CATEGORIES.find(c => c.id === id)?.label ?? '观点'
}

export function categoryColor(id: string): string {
  return ANNOTATION_CATEGORIES.find(c => c.id === id)?.color ?? ANNOTATION_CATEGORIES[0].color
}

const DOT = '@@DOT@@'

/** Split prose into sentences without breaking decimals or common abbreviations. */
export function splitSentences(text: string): string[] {
  const trimmed = text.trim()
  if (trimmed === '') return []
  const guarded = trimmed
    .replace(/\b(et al|e\.g|i\.e|vs|Fig|Eq|Dr|Prof|cf)\./gi, m => m.replace(/\./g, DOT))
    .replace(/(\d)\.(\d)/g, `$1${DOT}$2`)
  const parts = guarded
    .split(/(?<=[.!?。！？])\s*/)
    .map(s => s.split(DOT).join('.').trim())
    .filter(s => s !== '')
  return parts.length > 0 ? parts : [trimmed]
}

/** Deterministic reading cues. The human decides whether to act; nothing is auto-applied. */
export function sentenceSuggestions(sentence: string): SentenceSuggestion[] {
  const out: SentenceSuggestion[] = []
  if (/\d/.test(sentence)) out.push({ id: 'number', text: '含数字/指标：建议核对原文数值与单位。' })
  if (/\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b/.test(sentence) || /[A-Z]{2,}/.test(sentence)) {
    out.push({ id: 'proper', text: '含专名/缩写：建议核对所指对象。' })
  }
  if (/\b(however|but|although|limit|fail|whereas)\b/i.test(sentence) || /然而|但是|局限|不足/.test(sentence)) {
    out.push({ id: 'limitation', text: '转折/局限句：建议重点精读。' })
  }
  if (/\b(we propose|we present|method|framework|approach)\b/i.test(sentence) || /本文|提出|方法/.test(sentence)) {
    out.push({ id: 'method', text: '方法句：建议与比较列「方法」对照。' })
  }
  return out
}
