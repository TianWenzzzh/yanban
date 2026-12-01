import { unsupportedReason } from './diagnose.ts'
import type { Paper } from './paper.ts'

export type DirectionSupport = { paperId: string; span: string }
export type RawDirection = { id: string; title: string; gap: string; support: DirectionSupport[] }
export type Direction = {
  id: string; title: string; gap: string; support: DirectionSupport[]
  status: 'evidence' | 'speculation'
}

const norm = (text: string) => text.replace(/\s+/g, ' ').trim()

/**
 * Evidence-or-speculation invariant: a direction is 'evidence' only if at least one support span is a
 * contiguous substring of the cited paper's abstract. Unverified spans are dropped, never fabricated;
 * a direction with no verified support is 'speculation' (a model judgment, not a fact).
 */
export function packDirections(raw: RawDirection[], papers: Paper[]): Direction[] {
  const byId = new Map(papers.map(paper => [paper.id, paper]))
  return raw.map(direction => {
    const support = direction.support.filter(item => {
      const paper = byId.get(item.paperId)
      const span = norm(item.span)
      return paper !== undefined && span !== '' && norm(paper.abstract).includes(span)
        && unsupportedReason(direction.gap, paper.abstract, span) === null
    })
    return {
      id: direction.id, title: direction.title, gap: direction.gap, support,
      status: support.length > 0 ? 'evidence' : 'speculation',
    }
  })
}