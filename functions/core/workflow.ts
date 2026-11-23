/** G9: the explicit workflow state machine. Pure, bounded, and it stops when there is no work left. */
export const MAX_WORKFLOW_HOPS = 2

export type WorkflowPhase = 'idle' | 'searching' | 'screening' | 'comparing' | 'verifying' | 'done' | 'failed'
export type WorkflowEvent = 'search' | 'results' | 'compare' | 'verify' | 'matrix' | 'failure' | 'idle'

const TRANSITIONS: Record<WorkflowPhase, Partial<Record<WorkflowEvent, WorkflowPhase>>> = {
  idle: { search: 'searching' },
  searching: { results: 'screening', failure: 'failed' },
  screening: { compare: 'comparing' },
  comparing: { verify: 'verifying', matrix: 'done', failure: 'failed', idle: 'done' },
  verifying: { compare: 'comparing', matrix: 'done', failure: 'failed', idle: 'done' },
  done: { search: 'searching' },
  failed: { search: 'searching' },
}

export function isLegalTransition(from: WorkflowPhase, event: WorkflowEvent): boolean {
  return TRANSITIONS[from][event] !== undefined
}

export type WorkflowStep = { phase: WorkflowPhase; event: WorkflowEvent }
export type Workflow = {
  phase: WorkflowPhase
  hops: number
  trail: readonly WorkflowStep[]
  send(event: WorkflowEvent): Workflow
}

/**
 * `hops` counts re-entries into the compare loop. Once the budget is spent the machine settles on
 * `done` instead of looping, which is the "end the turn when nothing is left to do" discipline.
 */
export function createWorkflow(phase: WorkflowPhase = 'idle', hops = 0, trail: readonly WorkflowStep[] = []): Workflow {
  return {
    phase, hops, trail,
    send(event) {
      const next = TRANSITIONS[phase][event]
      if (next === undefined) return createWorkflow(phase, hops, trail)
      const enteringLoop = event === 'compare' && next === 'comparing'
      if (enteringLoop && hops >= MAX_WORKFLOW_HOPS) {
        return createWorkflow('done', hops, [...trail, { phase: 'done', event }])
      }
      return createWorkflow(next, enteringLoop ? hops + 1 : hops, [...trail, { phase: next, event }])
    },
  }
}

export type StepperFacts = {
  papers: number
  filtered: boolean
  matrixTotal: number
  evidenceSeen: boolean
  exported: boolean
  lastCheckedAt: string | null
}

/**
 * The stepper stays a pure function of the real facts — a step flips only when the state earns it.
 * The FSM phase is carried alongside so the trace panel can show what the machine is doing now.
 */
export function deriveStepper(facts: StepperFacts, phase: WorkflowPhase): {
  done: boolean[]; current: number; phase: WorkflowPhase
} {
  const done = [
    facts.papers > 0, facts.filtered, facts.matrixTotal > 0,
    facts.evidenceSeen, facts.exported, facts.lastCheckedAt !== null,
  ]
  return { done, current: done.findIndex(flag => !flag), phase }
}