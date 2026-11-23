import { describe, expect, it } from 'vitest'
import { failureInfo } from '../functions/core/failure-info'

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
      'unauthorized', 'forbidden', 'upstream_timeout', 'upstream_rate_limited', 'quota_exhausted',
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
})