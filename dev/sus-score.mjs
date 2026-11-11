/**
 * SUS (System Usability Scale) scoring, per 07 规范 §3 卡 C.
 * 10 items, each 1..5. Odd items (1,3,5,7,9): score-1. Even items (2,4,6,8,10): 5-score.
 * SUS = (sum of adjusted) * 2.5, range 0..100.
 * Pure function, no I/O; guarded by tests/sus-score.test.ts anchor cases.
 */
export function scoreSus(answers) {
  if (!Array.isArray(answers) || answers.length !== 10) {
    throw new Error('SUS requires exactly 10 answers')
  }
  let total = 0
  for (let i = 0; i < 10; i++) {
    const v = answers[i]
    if (!Number.isInteger(v) || v < 1 || v > 5) throw new Error(`SUS item ${i + 1} must be integer 1..5`)
    total += (i % 2 === 0) ? (v - 1) : (5 - v)
  }
  return total * 2.5
}

export function meanSus(scores) {
  if (!Array.isArray(scores) || scores.length === 0) return null
  return scores.reduce((a, b) => a + b, 0) / scores.length
}