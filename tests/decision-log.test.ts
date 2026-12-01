import { describe, expect, it } from 'vitest'
import { DECISION_RING_CAP, appendDecision, isDecisionEntry, type DecisionEntry } from '../functions/core/decision-log'
import { createProjectStore, type StorageLike } from '../src/lib/store'
import { createProject } from '../functions/core/project'

function entry(overrides: Partial<DecisionEntry> = {}): DecisionEntry {
  return { at: '2026-11-14T00:00:00.000Z', kind: 'compare', requestId: 'r1', detail: '4 篇 × 4 列', ...overrides }
}

function memoryStorage(): StorageLike & { keys(): string[]; raw(): string | null } {
  let value: string | null = null
  const writes: string[] = []
  return {
    getItem: () => value,
    setItem: (_key, next) => { value = next; writes.push(_key) },
    removeItem: () => { value = null },
    keys: () => [...new Set(writes)],
    raw: () => value,
  }
}

describe('T06 G6 decision ring', () => {
  it('pins the ring cap at 50 entries', () => {
    expect(DECISION_RING_CAP).toBe(50)
  })

  it('is idempotent for the same requestId', () => {
    const once = appendDecision([], entry())
    const twice = appendDecision(once, entry({ at: '2026-11-14T00:00:09.000Z', detail: '重复追加' }))
    expect(twice).toHaveLength(1)
    expect(twice[0].detail).toBe('4 篇 × 4 列')
  })

  it('does not append a second kind under an already recorded requestId', () => {
    const once = appendDecision([], entry())
    const twice = appendDecision(once, entry({ kind: 'failure', detail: '同一请求的后续状态' }))
    expect(twice).toEqual(once)
  })

  it('keeps distinct requestIds as separate decisions', () => {
    let list = appendDecision([], entry())
    list = appendDecision(list, entry({ requestId: 'r2', kind: 'quota' }))
    expect(list.map(decision => decision.requestId)).toEqual(['r1', 'r2'])
  })

  it('never grows past the cap and keeps the newest entries', () => {
    let list: DecisionEntry[] = []
    for (let i = 0; i < DECISION_RING_CAP + 10; i += 1) {
      list = appendDecision(list, entry({ requestId: `r${i}`, detail: `第 ${i} 次` }))
    }
    expect(list).toHaveLength(DECISION_RING_CAP)
    expect(list[list.length - 1].requestId).toBe(`r${DECISION_RING_CAP + 9}`)
    expect(list[0].requestId).toBe('r10')
  })

  it('negative control: removing the cap would let the ring grow without bound', () => {
    let list: DecisionEntry[] = []
    for (let i = 0; i < DECISION_RING_CAP + 10; i += 1) list = appendDecision(list, entry({ requestId: `r${i}` }))
    expect(list.length).toBe(DECISION_RING_CAP)
    expect(list.length).not.toBe(DECISION_RING_CAP + 10)
  })

  it('does not mutate the list it was given', () => {
    const original = appendDecision([], entry())
    const frozen = Object.freeze([...original])
    appendDecision(frozen, entry({ requestId: 'r2' }))
    expect(frozen).toHaveLength(1)
  })

  it('persists inside the single existing storage entry, adding no new key', () => {
    const storage = memoryStorage()
    const store = createProjectStore(storage)
    const project = { ...createProject('决策日志'), decisions: appendDecision([], entry()) }
    expect(store.saveProjects([project])).toEqual({ ok: true })
    expect(storage.keys()).toEqual(['yanban.projects.v1'])
    const restored = store.loadProjects()
    expect(restored[0].decisions).toHaveLength(1)
    expect(restored[0].decisions?.[0].requestId).toBe('r1')
  })

  it('still loads a project written before the decision ring existed', () => {
    const storage = memoryStorage()
    const store = createProjectStore(storage)
    const legacy = createProject('旧课题')
    store.saveProjects([legacy])
    const restored = store.loadProjects()
    expect(restored[0].decisions).toBeUndefined()
  })

  it('round-trips per-step latency and quota readings in the same storage entry', () => {
    const storage = memoryStorage()
    const store = createProjectStore(storage)
    const project = { ...createProject('轨迹读数'), decisions: [entry({ latencyMs: 0, quotaRemaining: 59 })] }
    expect(store.saveProjects([project])).toEqual({ ok: true })
    expect(storage.keys()).toEqual(['yanban.projects.v1'])
    expect(store.loadProjects()[0].decisions?.[0]).toEqual(project.decisions[0])
  })

  it('accepts explicit unknown readings and legacy decisions without them', () => {
    expect(isDecisionEntry(entry({ latencyMs: null, quotaRemaining: null }))).toBe(true)
    expect(isDecisionEntry(entry())).toBe(true)
  })

  it('round-trips real source strike observations inside the same project entry', () => {
    const storage = memoryStorage()
    const store = createProjectStore(storage)
    const decision = {
      ...entry({ kind: 'failure' }),
      sourceFailures: [{ source: 'crossref', reason: 'upstream_timeout', strikes: 2 }],
    } as DecisionEntry
    expect(isDecisionEntry(decision)).toBe(true)
    const project = { ...createProject('失败归因'), decisions: [decision] }
    expect(store.saveProjects([project])).toEqual({ ok: true })
    expect(storage.keys()).toEqual(['yanban.projects.v1'])
    expect(store.loadProjects()[0].decisions?.[0]).toEqual(decision)
  })

  it('refuses corrupt source strike observations instead of displaying them as facts', () => {
    for (const strikes of [0, 3, -1, 1.5, '2']) {
      const decision = { ...entry({ kind: 'failure' }), sourceFailures: [{ source: 'crossref', reason: 'upstream_timeout', strikes }] }
      expect(isDecisionEntry(decision)).toBe(false)
    }
  })

  it('refuses fabricated or corrupt per-step readings', () => {
    expect(isDecisionEntry(entry({ latencyMs: -1 }))).toBe(false)
    expect(isDecisionEntry(entry({ latencyMs: Number.NaN }))).toBe(false)
    expect(isDecisionEntry(entry({ quotaRemaining: 1.5 }))).toBe(false)
    expect(isDecisionEntry(entry({ quotaRemaining: '59' as never }))).toBe(false)
  })

  it('refuses a corrupt decision ring instead of silently trusting it', () => {
    const storage = memoryStorage()
    const store = createProjectStore(storage)
    const project = { ...createProject('损坏'), decisions: [{ nope: true }] }
    store.saveProjects([project as never])
    expect(() => store.loadProjects()).toThrow('corrupt_storage')
  })
})