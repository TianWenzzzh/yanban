import type { Paper } from './paper.ts'

/** Field-weighted relevance ported from arxiv-sanity-lite serve.py search_rank (title 20 / author 10 /
 *  abstract 1 per hit capped at 3), plus year decay and an abstract-presence penalty. Reorder only. */
const words = (query: string) => tokens(query)

export function relevanceScore(paper: Pick<Paper, 'title' | 'abstract' | 'authors' | 'year'>, query: string): number {
  let score = 0
  for (const w of words(query)) {
    // CJK bigrams are weak evidence (they collide across unrelated Chinese titles); English
    // domain terms keep the arxiv-sanity-lite weights.
    const cjk = /[一-龥]/.test(w)
    if (paper.title.toLowerCase().includes(w)) score += cjk ? 6 : 20
    if (paper.authors.some(a => a.toLowerCase().includes(w))) score += cjk ? 3 : 10
    score += Math.min(cjk ? 1 : 3, paper.abstract.toLowerCase().split(w).length - 1)
  }
  if (paper.year === null) score -= 10
  else if (paper.year < 2015) score -= Math.min(40, (2015 - paper.year) * 2)
  if (paper.abstract === '') score -= 5
  return score
}

export function rankPapers<T extends Pick<Paper, 'title' | 'abstract' | 'authors' | 'year'>>(papers: T[], query: string): T[] {
  return [...papers].sort((a, b) => relevanceScore(b, query) - relevanceScore(a, query))
}

/* ------------------------------------------------------------------ G8 RAG-lite (lexical, no embeddings) */

export const tokens = (text: string): string[] => {
  const runs = text.toLowerCase().match(/[a-z0-9]+|[一-龥]+/g) ?? []
  return runs.flatMap(run => {
    if (/[a-z0-9]/.test(run[0])) return run.length > 1 ? [run] : []
    const bigrams: string[] = []
    for (let i = 0; i + 1 < run.length; i++) bigrams.push(run.slice(i, i + 2))
    return bigrams
  })
}

/**
 * Okapi BM25 over title+abstract, with idf computed on the returned candidate set. Reorder only;
 * term-frequency saturation stops a title-stuffed distractor from outranking a term-dense abstract.
 */
export function bm25Rank<T extends Pick<Paper, 'title' | 'abstract'>>(papers: T[], query: string): T[] {
  const q = [...new Set(tokens(query))]
  if (q.length === 0 || papers.length === 0) return [...papers]
  const docs = papers.map(p => tokens(`${p.title} ${p.abstract}`))
  const n = docs.length
  const avgdl = docs.reduce((sum, d) => sum + d.length, 0) / n
  const df = new Map<string, number>()
  for (const d of docs) for (const t of new Set(d)) df.set(t, (df.get(t) ?? 0) + 1)
  const k1 = 1.2
  const b = 0.75
  const score = (d: string[]): number => {
    const tf = new Map<string, number>()
    for (const t of d) tf.set(t, (tf.get(t) ?? 0) + 1)
    let total = 0
    for (const t of q) {
      const f = tf.get(t) ?? 0
      if (f === 0) continue
      const documentFrequency = df.get(t) ?? 0
      const idf = Math.log(1 + (n - documentFrequency + 0.5) / (documentFrequency + 0.5))
      total += idf * (f * (k1 + 1)) / (f + k1 * (1 - b + b * (d.length / avgdl)))
    }
    return total
  }
  return papers
    .map((paper, index) => ({ paper, score: score(docs[index]) }))
    .sort((a, b) => b.score - a.score)
    .map(entry => entry.paper)
}

/** Small fixed synonym table for dual-query expansion; unknown terms pass through unchanged. */
const SYNONYMS: Record<string, string[]> = {
  llm: ['large language model'],
  llms: ['large language models'],
  agent: ['autonomous agent'],
  agents: ['autonomous agents'],
  rl: ['reinforcement learning'],
  rag: ['retrieval augmented generation'],
  rsi: ['recursive self-improvement'],
  '智能体': ['agent'],
  '推理': ['reasoning'],
  '检索': ['retrieval'],
  '递归自我改进': ['recursive self-improvement'],
}

/**
 * Strip Chinese intent wrappers ("我想研究…相关论文") so providers receive the actual topic
 * rather than a full sentence they cannot match. Already-topical queries pass through unchanged.
 */
export function extractTopic(query: string): string {
  const trimmed = query.trim()
  let topic = trimmed
    .replace(/^(?:我想|我要|我想要|想|帮我|请|帮忙|麻烦)?(?:研究一下|研究|检索一下|检索|查找一下|查找|找一下|找|了解|搜索|看看|调查|综述)/, '')
    .replace(/(?:的)?(?:相关|有关)?(?:论文|文献|文章|研究|综述|资料)(?:吗|呢|？|\?)?$/, '')
    .trim()
  return topic === '' ? trimmed : topic
}

/** Returns [original, ...expansions], deduplicated; the original query always stays first. */
export function expandQuery(query: string): string[] {
  const out = [query]
  const seen = new Set([query.trim().toLowerCase()])
  for (const word of tokens(query)) {
    for (const synonym of SYNONYMS[word] ?? []) {
      const expanded = `${query} ${synonym}`
      const key = expanded.trim().toLowerCase()
      if (!seen.has(key)) { seen.add(key); out.push(expanded) }
    }
  }
  return out
}

/** CJK-path rerank: lexical score plus English-domain-hit and mapped-phrase boosts, so a
 *  Chinese-bigram collision cannot outrank a paper that actually carries the mapped terms. */
export function rankBilingual<T extends Pick<Paper, 'title' | 'abstract' | 'authors' | 'year'>>(
  papers: T[],
  plan: { english: string; mapped: Array<[string, string]> },
  topic: string,
): T[] {
  const query = `${plan.english} ${topic}`
  const englishTokens = tokens(plan.english)
  const phrases = plan.mapped.map(([, en]) => en).filter(en => en.includes(' '))
  const score = (paper: T): number => {
    let total = relevanceScore(paper, query)
    const title = paper.title.toLowerCase()
    const abstract = paper.abstract.toLowerCase()
    if (englishTokens.some(t => title.includes(t) || abstract.includes(t))) total += 25
    for (const phrase of phrases) {
      if (title.includes(phrase)) total += 15
      else if (abstract.includes(phrase)) total += 5
    }
    return total
  }
  return [...papers].sort((a, b) => score(b) - score(a))
}

/** Fraction of the relevant ids that appear in the top k of a ranking. */
export function recallAtK(ranked: Array<{ id: string }>, relevantIds: string[], k: number): number {
  if (k <= 0 || relevantIds.length === 0) return 0
  const top = new Set(ranked.slice(0, k).map(p => p.id))
  const hit = relevantIds.filter(id => top.has(id)).length
  return hit / relevantIds.length
}