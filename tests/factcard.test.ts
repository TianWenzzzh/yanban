import { describe, expect, it } from 'vitest'

import { extractConditions, verbatimSentence } from '../functions/core/factcard'

describe('E4 fact card: conditions stay in the sentence the reader copies', () => {
  it('extracts deterministic condition phrases from the cited span', () => {
    const evidence = 'In this pilot, MRIF reaches 61.3% task success on ToolTalk; only some metrics improved.'
    expect(extractConditions(evidence)).toEqual(expect.arrayContaining(['In this pilot', 'on ToolTalk', 'only some metrics improved']))
  })
  it('returns no conditions when the span states none', () => {
    expect(extractConditions('Agents store reflections and retry.')).toEqual([])
  })
  it('composes the verbatim copy sentence from conditions plus the exact span', () => {
    const cell = { value: '61.3% success', evidence: 'In this pilot, MRIF reaches 61.3% task success.' }
    const sentence = verbatimSentence(cell)
    expect(sentence).toContain('原文：In this pilot, MRIF reaches 61.3% task success.')
    expect(sentence).toContain('适用条件：In this pilot')
    expect(sentence).not.toContain('61.3% success')
  })
  it('never paraphrases: the span appears byte-for-byte', () => {
    const cell = { value: 'whatever', evidence: 'We search over branches; success rises by 15 points.' }
    expect(verbatimSentence(cell)).toContain('We search over branches; success rises by 15 points.')
  })
})