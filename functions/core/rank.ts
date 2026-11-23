import type { Paper } from './paper.ts'

/** Field-weighted relevance ported from arxiv-sanity-lite serve.py search_rank (title 20 / author 10 /
 *  abstract 1 per hit capped at 3), plus year decay and an abstract-presence penalty. Reorder only. */
const words = (query: string) => query.toLowerCase().split(/[^a-z0-9一-龥]+/).filter(w => w.length > 1)

export function relevanceScore(paper: Pick<Paper, 'title' | 'abstract' | 'authors' | 'year'>, query: string): number {
  let score = 0
  for (const w of words(query)) {
    if (paper.title.toLowerCase().includes(w)) score += 20
    if (paper.authors.some(a => a.toLowerCase().includes(w))) score += 10
    score += Math.min(3, paper.abstract.toLowerCase().split(w).length - 1)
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

const tokens = (text: string) => text.toLowerCase().split(/[^a-z0-9一-龥]+/).filter(w => w.length > 1)

/**
 * Okapi BM25 over title+abstract, with idf computed on the returned candidate set. Reorder only;
 * term-frequency saturation stops a title-stuffed distractor from outranking a term-dense abstract.
 */
export function bm25Rank<T extends Pick<Paper, 'title' | 'abstract'>>(papers: T[], query: string): T[] {
  const q = tokens(query)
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
  '智能体': ['agent'],
  '推理': ['reasoning'],
  '检索': ['retrieval'],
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

/** Fraction of the relevant ids that appear in the top k of a ranking. */
export function recallAtK(ranked: Array<{ id: string }>, relevantIds: string[], k: number): number {
  if (k <= 0 || relevantIds.length === 0) return 0
  const top = new Set(ranked.slice(0, k).map(p => p.id))
  const hit = relevantIds.filter(id => top.has(id)).length
  return hit / relevantIds.length
}