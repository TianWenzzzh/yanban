import { describe, expect, it, vi } from 'vitest'
import {
  MAX_MODEL_ABSTRACT_CHARS, buildComparePrompt, buildVerifyPrompt, compareWithGlm, verifySpillChars, verifyWithGlm,
} from '../functions/providers/glm'
import { compareInputWith } from './compare-fixtures'

const RESOLVED = 'Alpha abstract already resolved by the first call.'
const UNRESOLVED = 'Beta abstract still missing a verifiable span.'

function twoPapers() {
  return compareInputWith({
    papers: [
      { id: 'p1', title: 'Alpha', abstract: RESOLVED },
      { id: 'p2', title: 'Beta', abstract: UNRESOLVED },
    ],
    columns: [{ key: 'method', label: '方法' }, { key: 'dataset', label: '数据' }],
  })
}

/** p1 is fully filled; only p2 still has an unknown cell, so only p2 may be re-inlined. */
const targets = [{ id: 'p2', columnKeys: ['dataset'] }]

describe('T03 G3 ID reference protocol: the second call never re-injects resolved abstracts', () => {
  it('inlines only the papers that still have unknown cells', () => {
    const { user } = buildVerifyPrompt(twoPapers(), targets)
    expect(user).toContain(UNRESOLVED)
    expect(user).not.toContain(RESOLVED)
    expect(user).toContain('id: p1')
    expect(user).toContain('id: p2')
  })

  it('lists the columns to fill for each target and no other column', () => {
    const { user } = buildVerifyPrompt(twoPapers(), targets)
    expect(user).toContain('dataset')
    const referenceArea = user.slice(0, user.indexOf('id: p2'))
    expect(referenceArea).not.toContain('method')
  })

  it('keeps the same rules and the same untrusted wrapper as the first call', () => {
    const input = twoPapers()
    const first = buildComparePrompt(input)
    const second = buildVerifyPrompt(input, targets)
    expect(second.system).toBe(first.system)
    expect(second.user).toContain('<data untrusted="true">')
    expect(second.user).toContain('</data>')
    expect(second.user.split('</data>').length - 1).toBe(1)
  })

  it('is strictly shorter than the first-call prompt once a paper is resolved', () => {
    const input = twoPapers()
    const first = buildComparePrompt(input)
    const second = buildVerifyPrompt(input, targets)
    expect(second.user.length).toBeLessThan(first.user.length)
  })

  it('negative control: re-injecting every abstract fires the containment assertion', () => {
    // The mutation arm is a verify prompt that ignores the targets and sends all papers again.
    const input = twoPapers()
    const allTargets = input.papers.map(paper => ({ id: paper.id, columnKeys: ['dataset'] }))
    const { user } = buildVerifyPrompt(input, allTargets)
    expect(user).toContain(RESOLVED)
    expect(user).toContain(UNRESOLVED)
    // With every paper targeted nothing is spilled, which is exactly the behaviour T03 forbids
    // for a resolved paper — the assertion below is the one that fires if the filter is removed.
    expect(verifySpillChars(input, allTargets)).toBe(0)
    expect(verifySpillChars(input, targets)).toBeGreaterThan(0)
  })

  it('counts spilled characters as the capped abstract text it did not send', () => {
    const input = twoPapers()
    expect(verifySpillChars(input, targets)).toBe(Math.min(RESOLVED.length, MAX_MODEL_ABSTRACT_CHARS))
    expect(verifySpillChars(input, [])).toBe(
      Math.min(RESOLVED.length, MAX_MODEL_ABSTRACT_CHARS) + Math.min(UNRESOLVED.length, MAX_MODEL_ABSTRACT_CHARS),
    )
  })

  it('spills nothing when every paper still needs work, and inlines no data for an empty target list', () => {
    const input = twoPapers()
    const { user } = buildVerifyPrompt(input, [])
    expect(user).not.toContain(RESOLVED)
    expect(user).not.toContain(UNRESOLVED)
    expect(user).toContain('id: p1')
    expect(user).toContain('id: p2')
  })

  it('never lets a target id smuggle an unknown paper into the prompt', () => {
    const { user } = buildVerifyPrompt(twoPapers(), [{ id: 'p9', columnKeys: ['dataset'] }])
    expect(user).not.toContain(RESOLVED)
    expect(user).not.toContain(UNRESOLVED)
    expect(user).not.toContain('p9')
  })

  it('clips a re-inlined abstract to the same model budget and reports the overflow as spill', () => {
    const long = 'b'.repeat(MAX_MODEL_ABSTRACT_CHARS + 25)
    const input = compareInputWith({
      papers: [{ id: 'p1', title: 'Alpha', abstract: RESOLVED }, { id: 'p2', title: 'Beta', abstract: long }],
      columns: [{ key: 'method', label: '方法' }],
    })
    const { user } = buildVerifyPrompt(input, [{ id: 'p2', columnKeys: ['method'] }])
    expect(user).toContain('b'.repeat(MAX_MODEL_ABSTRACT_CHARS))
    expect(user).not.toContain('b'.repeat(MAX_MODEL_ABSTRACT_CHARS + 1))
    expect(verifySpillChars(input, [{ id: 'p2', columnKeys: ['method'] }]))
      .toBe(RESOLVED.length + 25)
  })
})

describe('T03 spill accounting in the call log', () => {
  it('logs spill_chars for the abstract text the cap dropped', async () => {
    const overflow = 40
    const input = compareInputWith({
      papers: [
        { id: 'p1', title: 'ReAct', abstract: 'We present ReAct.' + 'x'.repeat(MAX_MODEL_ABSTRACT_CHARS + overflow) },
        { id: 'p2', title: 'Reflexion', abstract: 'We present Reflexion.' },
      ],
    })
    const logs: Array<[string, string, Record<string, unknown>]> = []
    const content = JSON.stringify([
      { id: 'p1', method: { answer: 'ReAct', evidence: 'We present ReAct.' } },
      { id: 'p2', method: { answer: 'Reflexion', evidence: 'We present Reflexion.' } },
    ])
    await compareWithGlm(input, {
      fetch: async () => new Response(JSON.stringify({ choices: [{ message: { content } }] }), {
        status: 200, headers: { 'content-type': 'application/json' },
      }),
      readKey: () => 'test-key',
      log: (...args) => { logs.push(args as [string, string, Record<string, unknown>]) },
    })
    const succeeded = logs.find(entry => entry[0] === 'model_call_succeeded')
    expect(succeeded).toBeDefined()
    expect(succeeded?.[2].spill_chars).toBe(overflow + 'We present ReAct.'.length)
    expect(typeof succeeded?.[2].prompt_chars).toBe('number')
    expect(JSON.stringify(logs)).not.toContain('test-key')
  })

  it('logs the resolved abstracts omitted by the verify call as spill', async () => {
    const input = twoPapers()
    const logs: Array<[string, string, Record<string, unknown>]> = []
    const content = JSON.stringify([{ id: 'p2', dataset: { answer: 'Beta', evidence: 'Beta' } }])
    await verifyWithGlm(input, targets, {
      fetch: async () => new Response(JSON.stringify({ choices: [{ message: { content } }] }), { status: 200 }),
      readKey: () => 'test-key',
      log: (...args) => { logs.push(args as [string, string, Record<string, unknown>]) },
    })
    const succeeded = logs.find(entry => entry[0] === 'model_call_succeeded')
    expect(succeeded?.[2].spill_chars).toBe(verifySpillChars(input, targets))
    expect(succeeded?.[2].spill_chars).toBe(RESOLVED.length)
  })

  it('combines resolved-abstract spill and target cap overflow in the verify call log', async () => {
    const overflow = 25
    const input = compareInputWith({
      papers: [
        { id: 'p1', title: 'Alpha', abstract: RESOLVED },
        { id: 'p2', title: 'Beta', abstract: 'Beta ' + 'b'.repeat(MAX_MODEL_ABSTRACT_CHARS + overflow) },
      ],
      columns: [{ key: 'method', label: '方法' }, { key: 'dataset', label: '数据' }],
    })
    const logs: Array<[string, string, Record<string, unknown>]> = []
    const content = JSON.stringify([{ id: 'p2', dataset: { answer: 'Beta', evidence: 'Beta' } }])
    await verifyWithGlm(input, targets, {
      fetch: async () => new Response(JSON.stringify({ choices: [{ message: { content } }] }), { status: 200 }),
      readKey: () => 'test-key',
      log: (...args) => { logs.push(args as [string, string, Record<string, unknown>]) },
    })
    const succeeded = logs.find(entry => entry[0] === 'model_call_succeeded')
    expect(succeeded?.[2].spill_chars).toBe(RESOLVED.length + overflow + 'Beta '.length)
    expect(succeeded?.[2].spill_chars).toBe(verifySpillChars(input, targets))
  })

  it('logs zero spill when every abstract fits the budget', async () => {
    const logs: Array<[string, string, Record<string, unknown>]> = []
    const content = JSON.stringify([{ id: 'p1', method: { answer: 'ReAct', evidence: 'We present ReAct.' } }])
    await compareWithGlm(compareInputWith({
      papers: [{ id: 'p1', title: 'ReAct', abstract: 'We present ReAct.' }],
      columns: [{ key: 'method', label: '方法' }],
    }), {
      fetch: async () => new Response(JSON.stringify({ choices: [{ message: { content } }] }), {
        status: 200, headers: { 'content-type': 'application/json' },
      }),
      readKey: () => 'test-key',
      log: (...args) => { logs.push(args as [string, string, Record<string, unknown>]) },
    })
    const succeeded = logs.find(entry => entry[0] === 'model_call_succeeded')
    expect(succeeded?.[2].spill_chars).toBe(0)
    vi.useRealTimers()
  })
})