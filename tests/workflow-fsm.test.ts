import { describe, expect, it } from 'vitest'
import {
  MAX_WORKFLOW_HOPS, createWorkflow, deriveStepper, isLegalTransition,
  type WorkflowEvent, type WorkflowPhase,
} from '../functions/core/workflow'

const LEGAL: Array<[WorkflowPhase, WorkflowEvent, WorkflowPhase]> = [
  ['idle', 'search', 'searching'],
  ['searching', 'results', 'screening'],
  ['searching', 'failure', 'failed'],
  ['screening', 'compare', 'comparing'],
  ['comparing', 'matrix', 'done'],
  ['comparing', 'verify', 'verifying'],
  ['verifying', 'matrix', 'done'],
  ['comparing', 'failure', 'failed'],
  ['verifying', 'failure', 'failed'],
  ['done', 'search', 'searching'],
  ['failed', 'search', 'searching'],
]

describe('T08 G9 explicit workflow FSM', () => {
  it.each(LEGAL)('allows %s --%s--> %s', (from, event, to) => {
    expect(isLegalTransition(from, event)).toBe(true)
    expect(createWorkflow(from).send(event).phase).toBe(to)
  })

  it.each([
    ['idle', 'compare'], ['idle', 'matrix'], ['searching', 'compare'],
    ['screening', 'matrix'], ['comparing', 'search'], ['done', 'compare'], ['failed', 'matrix'],
  ] as Array<[WorkflowPhase, WorkflowEvent]>)('refuses the illegal transition %s --%s', (from, event) => {
    expect(isLegalTransition(from, event)).toBe(false)
    const workflow = createWorkflow(from)
    expect(workflow.send(event).phase).toBe(from)
  })

  it('pins the hop budget at two', () => {
    expect(MAX_WORKFLOW_HOPS).toBe(2)
  })

  it('stops looping once the hop budget is spent', () => {
    let workflow = createWorkflow('screening')
    workflow = workflow.send('compare')
    expect(workflow.phase).toBe('comparing')
    expect(workflow.hops).toBe(1)
    workflow = workflow.send('verify')
    workflow = workflow.send('compare')
    expect(workflow.hops).toBe(2)
    // A third loop hop is refused: the machine settles instead of spinning.
    workflow = workflow.send('verify')
    workflow = workflow.send('compare')
    expect(workflow.phase).toBe('done')
    expect(workflow.hops).toBe(MAX_WORKFLOW_HOPS)
  })

  it('negative control: without the hop cap the loop would continue past the budget', () => {
    let workflow = createWorkflow('screening')
    for (let i = 0; i < 6; i += 1) {
      workflow = workflow.send('compare')
      workflow = workflow.send('verify')
    }
    expect(workflow.hops).toBeLessThanOrEqual(MAX_WORKFLOW_HOPS)
    expect(workflow.phase).toBe('done')
  })

  it('stops when there is no work left to do', () => {
    const workflow = createWorkflow('comparing')
    expect(workflow.send('idle').phase).toBe('done')
  })

  it('keeps a record of every accepted transition for the trace panel', () => {
    let workflow = createWorkflow('idle')
    workflow = workflow.send('search')
    workflow = workflow.send('results')
    workflow = workflow.send('compare')
    expect(workflow.trail.map(step => step.phase)).toEqual(['searching', 'screening', 'comparing'])
    expect(workflow.trail).toHaveLength(3)
  })
})

describe('T08 stepper derivation stays a pure function of the real facts', () => {
  const facts = {
    papers: 0, filtered: false, matrixTotal: 0, evidenceSeen: false, exported: false, lastCheckedAt: null as string | null,
  }

  it('marks nothing done and the first step current for an empty project', () => {
    const progress = deriveStepper(facts, 'idle')
    expect(progress.done).toEqual([false, false, false, false, false, false])
    expect(progress.current).toBe(0)
  })

  it('marks each step done only when the real state earns it', () => {
    const progress = deriveStepper({
      papers: 12, filtered: true, matrixTotal: 16, evidenceSeen: true, exported: true,
      lastCheckedAt: '2026-11-14T00:00:00.000Z',
    }, 'done')
    expect(progress.done).toEqual([true, true, true, true, true, true])
    expect(progress.current).toBe(-1)
  })

  it('points at the first unfinished step when the FSM has no active phase', () => {
    const progress = deriveStepper({ ...facts, papers: 12, filtered: true }, 'idle')
    expect(progress.done).toEqual([true, true, false, false, false, false])
    expect(progress.current).toBe(2)
  })

  it.each([
    ['searching', 0], ['screening', 1], ['comparing', 2], ['verifying', 3],
  ] as Array<[WorkflowPhase, number]>)('derives the current step from FSM phase %s', (phase, current) => {
    const progress = deriveStepper(facts, phase)
    expect(progress.current).toBe(current)
    expect(progress.phase).toBe(phase)
  })

  it('negative control: ignoring the FSM phase would point at the wrong current step', () => {
    const progress = deriveStepper({ ...facts, papers: 12 }, 'comparing')
    expect(progress.done[0]).toBe(true)
    expect(progress.current).toBe(2)
  })

  it('negative control: a step cannot be done without its fact', () => {
    const progress = deriveStepper({ ...facts, papers: 12 }, 'searching')
    expect(progress.done[1]).toBe(false)
    expect(progress.done[2]).toBe(false)
  })
})