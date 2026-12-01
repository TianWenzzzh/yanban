import { describe, expect, it } from 'vitest'
// @ts-ignore -- dev scripts are plain Node ESM modules
import { freezeGatePasses } from '../dev/freeze-gate.mjs'

const cleanInstrument = {
  bypassed: false,
  inertFrames: [],
  frameAudit: { undeclared: [] },
}

const base = {
  budget: { gateOk: true },
  verify: { overallRc: 0, steps: [{ rc: 0 }, { rc: 0 }], e2e: { instrument: cleanInstrument } },
  acceptance: { status: 'PASS' },
  publication: { status: 'PASS' },
  visualGate: {
    humanVerdict: 'approved',
    total: 2,
    counts: { pass: 2, issue: 0, skip: 0, pending: 0 },
  },
}

const currentAcceptance = {
  pass: true,
  checks: [{ pass: true }, { pass: true }],
  consoleErrors: [],
  failedRequests: [],
}

describe('freeze readiness gate', () => {
  it('passes only with all gates and an approved human verdict', () => {
    expect(freezeGatePasses(base)).toBe(true)
  })

  it('accepts the current pass/checks acceptance schema only when every check is clean', () => {
    expect(freezeGatePasses({ ...base, acceptance: currentAcceptance })).toBe(true)
  })

  it.each([
    ['current pass is false', { ...currentAcceptance, pass: false }],
    ['a current check failed', { ...currentAcceptance, checks: [{ pass: true }, { pass: false }] }],
    ['current checks are empty', { ...currentAcceptance, checks: [] }],
    ['current acceptance has console errors', { ...currentAcceptance, consoleErrors: ['boom'] }],
    ['current acceptance has failed requests', { ...currentAcceptance, failedRequests: [{ url: 'https://example.test' }] }],
    ['current schema conflicts with legacy PASS', { ...currentAcceptance, pass: false, status: 'PASS' }],
  ])('rejects %s', (_name, acceptance) => {
    expect(freezeGatePasses({ ...base, acceptance })).toBe(false)
  })

  it.each(['pending', 'issues_found', undefined])('rejects visual verdict %s', verdict => {
    expect(freezeGatePasses({ ...base, visualGate: verdict ? { humanVerdict: verdict } : null })).toBe(false)
  })

  it.each([
    ['empty approved frame set', { humanVerdict: 'approved', total: 0, counts: { pass: 0, issue: 0, skip: 0, pending: 0 } }],
    ['partial approved frame set', { humanVerdict: 'approved', total: 2, counts: { pass: 1, issue: 0, skip: 0, pending: 1 } }],
    ['approved with skipped frames', { humanVerdict: 'approved', total: 2, counts: { pass: 1, issue: 0, skip: 1, pending: 0 } }],
    ['approved with issue frames', { humanVerdict: 'approved', total: 2, counts: { pass: 1, issue: 1, skip: 0, pending: 0 } }],
    ['approved without counts', { humanVerdict: 'approved', total: 2 }],
  ])('rejects %s', (_name, visualGate) => {
    expect(freezeGatePasses({ ...base, visualGate })).toBe(false)
  })

  it.each([
    ['failed dist budget', { ...base, budget: { gateOk: false } }],
    ['nonzero verify rc', { ...base, verify: { ...base.verify, overallRc: 1 } }],
    ['nonzero verify step', { ...base, verify: { ...base.verify, steps: [{ rc: 0 }, { rc: 1 }] } }],
    ['empty verify steps', { ...base, verify: { ...base.verify, steps: [] } }],
    ['failed acceptance', { ...base, acceptance: { status: 'FAIL' } }],
    ['missing publication', { ...base, publication: null }],
  ])('rejects %s', (_name, input) => {
    expect(freezeGatePasses(input)).toBe(false)
  })

  // Reviewer F1/F4: a green chain must prove the screenshot instrument was armed and not blind.
  it.each([
    ['verify without any instrument block', (v: any) => ({ ...v, e2e: undefined })],
    ['instrument block missing', (v: any) => ({ ...v, e2e: {} })],
    ['instrument switched off by env', (v: any) => ({ ...v, e2e: { instrument: { ...cleanInstrument, bypassed: true } } })],
    ['frames the instrument could not see motion in', (v: any) => ({ ...v, e2e: { instrument: { ...cleanInstrument, inertFrames: ['capture/1440x900-hero.png'] } } })],
    ['undeclared byte-identical frames', (v: any) => ({ ...v, e2e: { instrument: { ...cleanInstrument, frameAudit: { undeclared: ['a.png == b.png'] } } } })],
  ])('rejects %s', (_name, mutate) => {
    expect(freezeGatePasses({ ...base, verify: mutate(base.verify) })).toBe(false)
  })

  it('accepts a verify manifest whose instrument block is clean', () => {
    expect(freezeGatePasses(base)).toBe(true)
  })
})
