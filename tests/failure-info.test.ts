import { describe, expect, it } from 'vitest'
import { failureInfo } from '../functions/core/failure-info'
import type { DecisionEntry } from '../functions/core/decision-log'

function failure(sourceFailures?: DecisionEntry['sourceFailures']): DecisionEntry {
  return {
    at: '2026-11-24T00:00:00.000Z', kind: 'failure', requestId: 's1:failure',
    detail: '检索失败：upstream_timeout', latencyMs: 1200,
    ...(sourceFailures === undefined ? {} : { sourceFailures }),
  }
}

describe('T11 U4 failure attribution', () => {
  it('says quota exhaustion is not retryable today', () => {
    const info = failureInfo('quota_exhausted')
    expect(info.retryable).toBe(false)
    expect(info.label).toContain('配额')
    expect(info.text).toContain('归因')
    expect(info.text).toContain('今日不可重试')
  })

  it('says a timeout is retryable', () => {
    const info = failureInfo('upstream_timeout')
    expect(info.retryable).toBe(true)
    expect(info.text).toContain('可重试')
    expect(info.text).not.toContain('今日不可重试')
  })

  it('attributes the site rate limit without calling it an internal failure or quota exhaustion', () => {
    const info = failureInfo('rate_limited')
    expect(info.label).toBe('请求过于频繁')
    expect(info.retryable).toBe(true)
    expect(info.text).toContain('rate_limited')
    expect(info.text).toContain('可重试')
    expect(info.text).not.toContain('internal_error')
    expect(info.text).not.toContain('今日不可重试')
  })

  it('says an unreadable quota baseline leaves the remaining count unknown', () => {
    const info = failureInfo('quota_unavailable')
    expect(info.text).toContain('未知')
  })

  it('says bad input needs a change, not a retry', () => {
    for (const code of ['invalid_input', 'payload_too_large']) {
      expect(failureInfo(code).retryable).toBe(false)
    }
  })

  it('gives every stable compare code an attribution', () => {
    const codes = ['timeout', 'network', 'redirect', 'invalid_response', 'invalid_input', 'payload_too_large',
      'unauthorized', 'forbidden', 'upstream_timeout', 'upstream_rate_limited', 'rate_limited', 'quota_exhausted',
      'quota_unavailable', 'llm_invalid_output', 'service_not_configured', 'internal_error']
    for (const code of codes) {
      const info = failureInfo(code)
      expect(info.text.length).toBeGreaterThan(0)
      expect(info.text).toContain('归因')
      expect(typeof info.retryable).toBe('boolean')
    }
  })

  it('falls back to a generic attribution for an unknown code without inventing a cause', () => {
    const info = failureInfo('something_new')
    expect(info.text).toContain('归因')
    expect(info.text).toContain('something_new')
  })

  it('negative control: the retryable verdict must differ between exhausted and timeout', () => {
    expect(failureInfo('quota_exhausted').retryable).not.toBe(failureInfo('upstream_timeout').retryable)
  })

  it('names the last failure decision and only the source strikes it actually observed', () => {
    const decisions: DecisionEntry[] = [
      failure([]),
      { at: '2026-11-24T00:02:00.000Z', kind: 'search', requestId: 's3:result', detail: '返回 2 篇' },
      { ...failure([{ source: 'crossref', reason: 'upstream_timeout', strikes: 2 }]), at: '2026-11-24T00:03:00.000Z' },
    ]
    const info = failureInfo('upstream_timeout', decisions)
    expect(info.text).toContain('最后失败决策：failure')
    expect(info.text).toContain('Crossref strikes=2')
    expect(info.text).toContain('可重试')
  })

  it('keeps missing strike observations unknown instead of fabricating zero', () => {
    const absent = failureInfo('quota_exhausted', [failure()])
    const partial = failureInfo('upstream_timeout', [failure([{ source: 'arxiv', reason: 'upstream_timeout' }])])
    expect(absent.text).toContain('最后失败决策：failure')
    expect(absent.text).toContain('来源 strikes：未知')
    expect(partial.text).toContain('arXiv strikes=未知')
    expect(partial.text).not.toContain('arXiv strikes=0')
  })
})