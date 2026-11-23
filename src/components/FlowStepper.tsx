import { deriveStepper, type WorkflowPhase } from '../../functions/core/workflow'

type Props = {
  papers: number
  filtered: boolean
  matrixTotal: number
  evidenceSeen: boolean
  exported: boolean
  lastCheckedAt: string | null
  phase?: WorkflowPhase
}

const LABELS = ['检索', '筛选', '比较', '证据', '导出', '追新'] as const

/** Live flow state, not decoration: each step flips only when the real state earns it. */
export default function FlowStepper({ papers, filtered, matrixTotal, evidenceSeen, exported, lastCheckedAt, phase = 'idle' }: Props) {
  const progress = deriveStepper({ papers, filtered, matrixTotal, evidenceSeen, exported, lastCheckedAt }, phase)
  const { done, current } = progress
  return (
    <ol className="stepper" aria-label="课题流程进度" data-phase={progress.phase}>
      {LABELS.map((label, i) => {
        const state = done[i] ? 'done' : i === current ? 'current' : 'todo'
        return (
          <li key={label} className={`stepper__step stepper__step--${state}`} aria-current={state === 'current' ? 'step' : undefined}>
            <span className="stepper__dot" aria-hidden="true">{done[i] ? '✓' : i + 1}</span>
            <span className="stepper__label">{label}</span>
          </li>
        )
      })}
    </ol>
  )
}