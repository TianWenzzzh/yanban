/** E4 fact card (Paper Claim Auditor pattern): the sentence a reader copies must keep the experimental
 *  conditions. Conditions are extracted deterministically from the cited span; the copy sentence is
 *  conditions + the verbatim span, never a paraphrase. */
const CONDITION_PATTERNS = [
  /\b(?:In|On|Under|With|During)\s+[^,;.]{2,40}/g,
  /\bon\s+[^,;.]{2,40}/g,
  /\bonly\s+[^,;.]{2,40}/g,
  /在[^，。；]{2,30}(?:上|中|下|时)/g,
  /仅[^，。；]{2,20}/g,
]

export function extractConditions(evidence: string): string[] {
  const out: string[] = []
  for (const pattern of CONDITION_PATTERNS) {
    for (const match of evidence.matchAll(pattern)) {
      const text = match[0].trim()
      if (text !== '' && !out.includes(text)) out.push(text)
    }
  }
  return out
}

export function verbatimSentence(cell: { value: string; evidence: string }): string {
  const conditions = extractConditions(cell.evidence)
  return (conditions.length > 0 ? `适用条件：${conditions.join('；')}。` : '') + `原文：${cell.evidence}`
}