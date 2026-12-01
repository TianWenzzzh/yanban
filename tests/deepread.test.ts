import { describe, expect, it } from 'vitest'
import { splitSentences, sentenceSuggestions } from '../functions/core/deepread'

describe('splitSentences', () => {
  it('splits an abstract into sentences and keeps decimals/abbreviations intact', () => {
    const text = 'We propose a method. It improves accuracy by 3.5 points. However, it fails on long inputs (et al. 2020).'
    const s = splitSentences(text)
    expect(s).toHaveLength(3)
    expect(s[1]).toContain('3.5')
    expect(s[2]).toContain('et al.')
  })
  it('handles Chinese punctuation', () => {
    expect(splitSentences('本文提出方法。实验表明有效。然而存在局限。')).toHaveLength(3)
  })
  it('returns empty for empty and single sentence for no punctuation', () => {
    expect(splitSentences('   ')).toEqual([])
    expect(splitSentences('one fragment')).toEqual(['one fragment'])
  })
})

describe('sentenceSuggestions', () => {
  it('flags numeric sentences for verification', () => {
    const s = sentenceSuggestions('It improves accuracy by 3.5 points.')
    expect(s.some(x => x.id === 'number')).toBe(true)
  })
  it('flags limitation/turn sentences for deep reading', () => {
    const s = sentenceSuggestions('However, it fails on long inputs.')
    expect(s.some(x => x.id === 'limitation')).toBe(true)
  })
  it('flags method sentences', () => {
    const s = sentenceSuggestions('We propose a new framework.')
    expect(s.some(x => x.id === 'method')).toBe(true)
  })
  it('returns no suggestions for a plain sentence', () => {
    expect(sentenceSuggestions('The sky is blue.')).toEqual([])
  })
})
