/** T15 B3: deterministic evidence-strength calibration from design words in the cited span.
 *  Reads only what the span states; never infers causality and never invents a grade. */
export type EvidenceGrade = 'high' | 'moderate' | 'low' | 'unreviewed' | 'unstated'
export type EvidenceStrength = { grade: EvidenceGrade; label: string }

const DESIGN_GRADES: Array<{ re: RegExp; grade: EvidenceGrade; label: string }> = [
  { re: /randomized (?:controlled )?trial|\bRCT\b/i, grade: 'high', label: '随机对照试验' },
  { re: /controlled trial|cohort/i, grade: 'moderate', label: '对照／队列研究' },
  { re: /case report|case series/i, grade: 'low', label: '病例报告／系列' },
  { re: /pilot|feasibility/i, grade: 'low', label: '试点／可行性研究' },
  { re: /preprint/i, grade: 'unreviewed', label: '预印本（未同行评审）' },
]

export function evidenceStrength(span: string): EvidenceStrength {
  for (const entry of DESIGN_GRADES) {
    if (entry.re.test(span)) return { grade: entry.grade, label: entry.label }
  }
  return { grade: 'unstated', label: '未声明设计（不推断因果）' }
}