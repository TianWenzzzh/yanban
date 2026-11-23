import { describe, expect, it, vi } from 'vitest'
import { createHandler } from '../functions/handler'
import type { CitationWork } from '../functions/core/citations'

const citation: CitationWork = {
  id: 'W2', title: 'High', citedByCount: 90, year: 2020,
  doi: null, url: 'https://openalex.org/W2', abstract: 'World',
}

function request(path: string, method = 'GET'): Request {
  return new Request(`https://site.example${path}`, { method })
}

describe('T17 W1 citations route', () => {
  it('returns the ranked citations for a valid id on every gateway path shape', async () => {
    for (const path of ['/citations', '/app/citations', '/functions/v1/app/citations']) {
      const citations = vi.fn().mockResolvedValue([citation])
      const response = await createHandler({ citations })(request(`${path}?id=W123`))
      expect(response.status).toBe(200)
      expect(await response.json()).toEqual({ citations: [citation] })
      expect(citations).toHaveBeenCalledWith('W123')
    }
  })

  it('rejects a missing or over-long id with invalid_input', async () => {
    const citations = vi.fn()
    expect((await createHandler({ citations })(request('/citations'))).status).toBe(400)
    expect((await createHandler({ citations })(request(`/citations?id=${'W'.repeat(201)}`))).status).toBe(400)
    expect(citations).not.toHaveBeenCalled()
  })

  it('reports service_not_configured when the explorer is absent', async () => {
    const response = await createHandler()(request('/citations?id=W123'))
    expect(response.status).toBe(503)
    expect(await response.json()).toEqual({ error: 'service_not_configured' })
  })

  it('rejects a non-GET method', async () => {
    const response = await createHandler({ citations: vi.fn() })(request('/citations?id=W123', 'POST'))
    expect(response.status).toBe(405)
  })

  it('maps upstream failures to stable codes', async () => {
    const cases: Array<[string, number, string]> = [
      ['upstream_http_429', 503, 'upstream_rate_limited'],
      ['upstream_http_404', 400, 'invalid_input'],
      ['upstream_http_500', 500, 'internal_error'],
    ]
    for (const [message, status, code] of cases) {
      const citations = vi.fn().mockRejectedValue(new Error(message))
      const response = await createHandler({ citations })(request('/citations?id=W123'))
      expect(response.status).toBe(status)
      expect(await response.json()).toEqual({ error: code })
    }
  })

  it('maps an abort to upstream_timeout', async () => {
    const abort = new DOMException('aborted', 'AbortError')
    const citations = vi.fn().mockRejectedValue(abort)
    const response = await createHandler({ citations })(request('/citations?id=W123'))
    expect(response.status).toBe(504)
    expect(await response.json()).toEqual({ error: 'upstream_timeout' })
  })

  it('negative control: the citation route never touches the model or search providers', async () => {
    const search = vi.fn()
    const compare = vi.fn()
    const citations = vi.fn().mockResolvedValue([citation])
    await createHandler({ search, compare, citations })(request('/citations?id=W123'))
    expect(citations).toHaveBeenCalledTimes(1)
    expect(search).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })
})