import type { DecisionEntry, DecisionKind } from '../../functions/core/decision-log'
import type { WorkflowPhase } from '../../functions/core/workflow'
import './AgentTrace.css'

const KIND_LABEL: Record<DecisionKind, string> = {
  search: '检索', screen: '筛选', compare: '比较', verify: '校验', followup: '追新',
  quota: '配额', export: '导出', abort: '中断', failure: '失败',
}

const PHASE_LABEL: Record<WorkflowPhase, string> = {
  idle: '待命', searching: '检索中', screening: '筛选中', comparing: '比较中',
  verifying: '校验中', done: '本回合完成', failed: '已失败',
}

type Props = {
  decisions: readonly DecisionEntry[]
  phase: WorkflowPhase
  comparing: boolean
  latencyMs: number | null
  quotaRemaining: number | null
  open: boolean
  onToggle: () => void
  onAbort: () => void
}

function clock(at: string): string {
  const parsed = new Date(at)
  return Number.isNaN(parsed.getTime()) ? at : parsed.toISOString().slice(11, 19)
}

function quotaDelta(decisions: readonly DecisionEntry[], index: number): number | null {
  const current = decisions[index].quotaRemaining
  if (typeof current !== 'number') return null
  for (let previous = index - 1; previous >= 0; previous -= 1) {
    const baseline = decisions[previous].quotaRemaining
    if (typeof baseline === 'number') return current - baseline
  }
  return null
}

/** U1: every step the agent took, with its latency and quota reading, plus a real interrupt. */
export default function AgentTrace({ decisions, phase, comparing, latencyMs, quotaRemaining, open, onToggle, onAbort }: Props) {
  return (
    <section className="trace" aria-label="智能体执行轨迹">
      <button type="button" className="trace__toggle" aria-expanded={open} aria-controls="trace-body" onClick={onToggle}>
        执行轨迹 <span className="trace__phase" data-phase={phase}>{PHASE_LABEL[phase]}</span>
        <span className="trace__count">{decisions.length} 步</span>
      </button>
      {open && (
        <div id="trace-body" className="trace__body">
          <p className="trace__meters">
            <span className="trace__latency">时延：{latencyMs === null ? '未知' : `${latencyMs} ms`}</span>
            <span className="trace__quota">今日剩余配额：{quotaRemaining === null ? '未知' : `${quotaRemaining} 次`}</span>
          </p>
          {comparing && (
            <button type="button" className="trace__abort" onClick={onAbort}>中断本次比较</button>
          )}
          {decisions.length === 0
            ? <p className="trace__empty">还没有执行记录。检索或比较后，每一步都会记在这里（仅存本机）。</p>
            : (
              <ol className="trace__list">
                {decisions.map((decision, index) => {
                  const delta = quotaDelta(decisions, index)
                  return (
                    <li key={`${decision.requestId}-${decision.kind}-${index}`} className="trace__item" data-kind={decision.kind}>
                      <span className="trace__kind">{decision.kind === 'search' && decision.requestId.endsWith(':result') ? '结果' : KIND_LABEL[decision.kind]}</span>
                      <time className="trace__at" dateTime={decision.at}>{clock(decision.at)}</time>
                      <span className="trace__detail">{decision.detail}</span>
                      <span className="trace__observations">
                        <span className="trace__step-latency">时延：{decision.latencyMs == null ? '未知' : `${decision.latencyMs} ms`}</span>
                        <span className="trace__step-quota">
                          剩余{decision.quotaRemaining == null ? '未知' : ` ${decision.quotaRemaining} 次`} · Δ{delta === null ? '未知' : ` ${delta} 次`}
                        </span>
                      </span>
                    </li>
                  )
                })}
              </ol>
            )}
        </div>
      )}
    </section>
  )
}