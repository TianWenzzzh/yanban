import type { Paper, PaperSource } from './paper.ts'

/** One persisted round of the mentor conversation (user query + deterministic agent reply). */
export type ConversationTurn = {
  id: string
  query: string
  at: string
  /** Keys of the papers retrieved this round, for the "referenced N records" disclosure. */
  paperKeys: string[]
  /** Top referenced papers (key+title) so frozen turns can disclose sources without live papers. */
  refs: { key: string; title: string }[]
  summary: string
  suggestions: string[]
  failedSources: PaperSource[]
}

export const MAX_TURNS = 20

export function isConversationTurn(value: unknown): value is ConversationTurn {
  if (typeof value !== 'object' || value === null) return false
  const turn = value as Partial<ConversationTurn>
  return typeof turn.id === 'string' && turn.id !== ''
    && typeof turn.query === 'string'
    && typeof turn.at === 'string'
    && typeof turn.summary === 'string'
    && Array.isArray(turn.paperKeys) && turn.paperKeys.every(key => typeof key === 'string')
    && Array.isArray(turn.refs) && turn.refs.every(ref => typeof ref === 'object' && ref !== null && typeof ref.key === 'string' && typeof ref.title === 'string')
    && Array.isArray(turn.suggestions) && turn.suggestions.every(s => typeof s === 'string')
    && Array.isArray(turn.failedSources)
}

/**
 * Deterministic mentor-style reply: no model call, grounded only in the retrieved papers.
 * References the top papers by title and offers three actionable refinement chips.
 */
export function buildTurn(input: {
  id: string; query: string; at: string; papers: Paper[]; failedSources: PaperSource[]
}): ConversationTurn {
  const { id, query, at, papers, failedSources } = input
  const withAbstract = papers.filter(paper => paper.abstract.trim() !== '').length
  const top = papers.slice(0, 3)
  const refs = top.map((paper, index) => `[${index + 1}]《${paper.title}》`).join('、')
  const summary = papers.length === 0
    ? `本轮检索「${query}」没有返回论文，可缩短或更换检索式后重试。`
    : `本轮检索「${query}」返回 ${papers.length} 篇，其中 ${withAbstract} 篇有摘要可供比较。建议先精读 ${refs}，再围绕方法、数据与局限展开比较。`
  const suggestions = [
    `${query} 的综述与研究现状`,
    `${query} 的实验方法与基准`,
    `${query} 的局限与开放问题`,
  ]
  return { id, query, at, paperKeys: papers.map(paper => paper.key), refs: top.map(paper => ({ key: paper.key, title: paper.title })), summary, suggestions, failedSources }
}

export function appendTurn(turns: ConversationTurn[], turn: ConversationTurn): ConversationTurn[] {
  return [...turns, turn].slice(-MAX_TURNS)
}
