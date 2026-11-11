import { describe, expect, it } from 'vitest'
// @ts-ignore -- dev/sus-score.mjs is a plain Node ESM module
import { scoreSus, meanSus } from '../dev/sus-score.mjs'

describe('SUS scoring (07 规范 §3 卡 C anchors)', () => {
  it('all-4 (neutral) scores 50', () => {
    expect(scoreSus([4, 4, 4, 4, 4, 4, 4, 4, 4, 4])).toBe(50)
  })
  it('forward all-5 + reverse all-1 scores 100', () => {
    expect(scoreSus([5, 1, 5, 1, 5, 1, 5, 1, 5, 1])).toBe(100)
  })
  it('forward all-1 + reverse all-5 scores 0', () => {
    expect(scoreSus([1, 5, 1, 5, 1, 5, 1, 5, 1, 5])).toBe(0)
  })
  it('mixed 5,1,5,2,4,1,5,1,5,1 scores 95', () => {
    expect(scoreSus([5, 1, 5, 2, 4, 1, 5, 1, 5, 1])).toBe(95)
  })
  it('rejects wrong length and out-of-range values', () => {
    expect(() => scoreSus([4, 4, 4])).toThrow()
    expect(() => scoreSus([0, 4, 4, 4, 4, 4, 4, 4, 4, 4])).toThrow()
    expect(() => scoreSus([6, 4, 4, 4, 4, 4, 4, 4, 4, 4])).toThrow()
    expect(() => scoreSus([4.5, 4, 4, 4, 4, 4, 4, 4, 4, 4])).toThrow()
  })
  it('meanSus averages and returns null for empty', () => {
    expect(meanSus([50, 100])).toBe(75)
    expect(meanSus([])).toBeNull()
  })
})