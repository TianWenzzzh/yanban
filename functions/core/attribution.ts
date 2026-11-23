/** Deterministic span-level attribution (ALCE citation precision adapted to a string oracle, with
 *  paper-qa-style numeric boundaries). A lower bound on entailment: paraphrase and unit conversion
 *  are NOT covered, so this complements — never replaces — the model judge stage. */
export const QUANTIFIERS = ['所有', '全部', '均', '全面', '首次', '最', '都']

const norm = (text: string) => text.replace(/\s+/g, ' ').trim()

export const numericTokens = (value: string): string[] => value.match(/\d+(?:[.,]\d+)?/g) ?? []
export const latinTokens = (value: string): string[] => value.match(/[A-Za-z][A-Za-z0-9+._-]{1,}/g) ?? []
const nameTokens = (value: string): string[] => value.match(/[A-Z][A-Za-z0-9+._-]{1,}/g) ?? []

/** Thousands separators are formatting, not value: normalize them on both sides before matching. */
function stripThousands(text: string): string {
  let out = text
  for (let i = 0; i < 3; i++) out = out.replace(/(\d),(\d{3})(?!\d)/g, '$1$2')
  return out
}

/** Boundary-aware containment without lookbehind (Safari-safe): "12" must not be satisfied by
 *  "123", "12.3" or "12,345", but a sentence-final period ("…Game of 24.") is punctuation. */
export function boundaryHas(source: string, token: string): boolean {
  const s = stripThousands(source)
  const t = stripThousands(token)
  if (t === '') return false
  let i = s.indexOf(t)
  while (i >= 0) {
    const before = i > 0 ? s[i - 1] : ''
    const after = s[i + t.length] ?? ''
    const after2 = s[i + t.length + 1] ?? ''
    const beforeOk = !/[0-9.]/.test(before)
    const afterOk = !/[0-9]/.test(after) && !(after === '.' && /[0-9]/.test(after2))
    if (beforeOk && afterOk) return true
    i = s.indexOf(t, i + 1)
  }
  return false
}

export function tokensOf(value: string): string[] {
  return [...numericTokens(value), ...nameTokens(value), ...QUANTIFIERS.filter(q => value.includes(q))]
}

/* ------------------------------------------------------------------ T15 B2 extended boundary guards
 * These are an AUDIT layer surfaced in the evidence drawer; they deliberately do NOT feed
 * validateCell, so adding them cannot silently flip an already-verified cell (0 unexpected flips). */

export const chineseNumeralTokens = (value: string): string[] => value.match(/[一二三四五六七八九十百千万零两分之]+/g) ?? []
export const percentTokens = (value: string): string[] => value.match(/\d+(?:\.\d+)?\s*(?:%|percent|百分之)/g) ?? []
export const negativeTokens = (value: string): string[] => value.match(/-\d+(?:\.\d+)?/g) ?? []
export const versionTokens = (value: string): string[] => value.match(/\bv?\d+\.\d+(?:\.\d+)?\b/g) ?? []

export type GuardKind = 'chinese' | 'percent' | 'negative' | 'version'

const canonicalPercent = (text: string) => text.replace(/百分之/g, '%').replace(/\s*percent/g, '%').replace(/\s*%/g, '%')

/** Kind-aware containment: percent forms are equivalent; negatives keep their sign; versions keep the v. */
export function extendedGuardHas(source: string, token: string, kind: GuardKind): boolean {
  if (token === '') return false
  if (kind === 'chinese') return source.includes(token)
  if (kind === 'percent') return boundaryHas(canonicalPercent(source), canonicalPercent(token))
  if (kind === 'negative') {
    // The minus sign is part of the value: "5" must not satisfy "-5", nor "-55" satisfy "-5".
    let i = source.indexOf(token)
    while (i >= 0) {
      const before = i > 0 ? source[i - 1] : ''
      const after = source[i + token.length] ?? ''
      if (!/[0-9.-]/.test(before) && !/[0-9.]/.test(after)) return true
      i = source.indexOf(token, i + 1)
    }
    return false
  }
  // version: require the literal token (with its v if present) at a word boundary.
  let i = source.indexOf(token)
  while (i >= 0) {
    const before = i > 0 ? source[i - 1] : ''
    const after = source[i + token.length] ?? ''
    if (!/[0-9.]/.test(before) && !/[0-9.]/.test(after)) return true
    i = source.indexOf(token, i + 1)
  }
  return false
}

export type TokenState = 'span' | 'abstract-only' | 'missing'
export type CellAttribution = {
  pSpan: number
  rAbs: number
  perToken: { token: string; state: TokenState }[]
}

export function cellAttribution(cell: { value: string; evidence: string }, abstract: string): CellAttribution {
  const span = norm(cell.evidence)
  const abs = norm(abstract)
  const perToken = tokensOf(cell.value).map(token => {
    const inSpan = QUANTIFIERS.includes(token) ? cell.evidence.includes(token) : boundaryHas(span, token)
    const inAbs = QUANTIFIERS.includes(token) ? abstract.includes(token) : boundaryHas(abs, token)
    const state: TokenState = inSpan ? 'span' : inAbs ? 'abstract-only' : 'missing'
    return { token, state }
  })
  const total = perToken.length
  const spanCount = perToken.filter(t => t.state === 'span').length
  const absCount = perToken.filter(t => t.state !== 'missing').length
  return {
    pSpan: total === 0 ? 1 : spanCount / total,
    rAbs: total === 0 ? 1 : absCount / total,
    perToken,
  }
}

/** Macro average over filled cells; unknown/abstained cells are excluded by the caller (trulens/GaRAGe convention). */
export function macroPrecision(cells: CellAttribution[]): number {
  if (cells.length === 0) return 0
  return cells.reduce((sum, c) => sum + c.pSpan, 0) / cells.length
}