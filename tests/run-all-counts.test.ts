import { describe, expect, it } from 'vitest'
import { summarizeEvidence } from '../e2e/run-all.mjs'

describe('aggregate e2e evidence counts', () => {
  it('counts separate failure records once', () => {
    expect(summarizeEvidence({
      scenarios: [{ name: 'pass', status: 'PASS' }],
      failures: [{ name: 'fail' }],
    })).toEqual({ passed: 1, total: 2 })
  })

  it('does not double-count a failed scenario also copied into failures', () => {
    expect(summarizeEvidence({
      scenarios: [{ name: 'pass', status: 'PASS' }, { name: 'fail', status: 'FAIL' }],
      failures: [{ name: 'fail' }],
    })).toEqual({ passed: 1, total: 2 })
  })

  it('does not infer PASS from a missing status field', () => {
    expect(summarizeEvidence({
      scenarios: [{ name: 'legacy pass' }, { name: 'explicit pass', status: 'PASS' }],
      failures: [],
    })).toEqual({ passed: 1, total: 2 })
  })

  it('does not count a statusless scenario that is also recorded as a failure', () => {
    expect(summarizeEvidence({
      scenarios: [{ name: 'legacy fail' }],
      failures: [{ name: 'legacy fail' }],
    })).toEqual({ passed: 0, total: 1 })
  })

  it('keeps a missing evidence file at zero rather than inventing a pass', () => {
    expect(summarizeEvidence(null)).toEqual({ passed: 0, total: 0 })
  })
})
