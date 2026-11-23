/** T14 G7 offline RSI-lite (development-side only, NOT runtime RSI): pure selection + leakage guard. */

export type EvolveVariant = { id: string; extra: string }
export type EvolveResult = { id: string; filled: number; total: number; fillRate: number; macroPrecision: number }
export type GoldsetItem = { query: string; papers: Array<{ id: string; title: string; abstract: string }> }

/**
 * Pre-registered winner rule: a variant is eligible only if it does not lower macroPrecision vs
 * base (honesty is a hard constraint, never traded for fill); among eligible, max fillRate wins.
 */
export function selectEvolveWinner(results: readonly EvolveResult[]): EvolveResult {
  const base = results.find(r => r.id === 'base')
  if (!base) throw new Error('evolve: missing base result')
  const eligible = results.filter(r => r.macroPrecision >= base.macroPrecision)
  const sorted = [...eligible].sort((a, b) => b.fillRate - a.fillRate)
  return sorted[0]
}

/** Tokens that must never appear in a variant prompt: goldset titles, numeric claims, benchmark names. */
export function goldsetProtectedTokens(goldset: readonly GoldsetItem[]): string[] {
  const tokens = new Set<string>()
  for (const item of goldset) {
    for (const paper of item.papers) {
      if (paper.title.trim()) tokens.add(paper.title.trim())
      for (const match of paper.abstract.matchAll(/\d+(?:\.\d+)?\s*(?:points|percent|%)/gi)) tokens.add(match[0])
      for (const match of paper.abstract.matchAll(/\b[A-Z][A-Za-z0-9]*QA\b/g)) tokens.add(match[0])
    }
  }
  return [...tokens]
}

/** Refuses a variant set whose prompt leaks any goldset answer token (eval-set contamination). */
export function assertNoGoldsetLeakage(variants: readonly EvolveVariant[], goldset: readonly GoldsetItem[]): void {
  const tokens = goldsetProtectedTokens(goldset)
  for (const variant of variants) {
    const haystack = variant.extra.toLowerCase()
    for (const token of tokens) {
      if (haystack.includes(token.toLowerCase())) {
        throw new Error(`evolve: goldset leakage in variant "${variant.id}" (token "${token}")`)
      }
    }
  }
}