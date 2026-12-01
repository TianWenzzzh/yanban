import type { Paper } from './paper.ts'
import { isRetractedOrUpdated } from './evalcard.ts'
import { relevanceScore, expandQuery, extractTopic } from './rank.ts'
import { MAX_COMPARE_PAPERS } from '../shared/config/limits.ts'

export function recommendPapers(papers: Paper[], query: string): Paper[] {
  const topicQuery = expandQuery(extractTopic(query)).join(' ')
  return papers
    .filter(p => p.abstract.trim() !== '' && !isRetractedOrUpdated(p) && p.status !== 'excluded')
    .sort((a, b) => relevanceScore(b, topicQuery) - relevanceScore(a, topicQuery))
    .slice(0, MAX_COMPARE_PAPERS)
}
