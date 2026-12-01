import { describe, expect, it, vi } from 'vitest'
import { buildComparePrompt } from '../functions/providers/glm'
import { clearByoConfig, compareWithByo, PROVIDERS, readByoConfig, saveByoConfig, type ByoConfig } from '../src/lib/byo-api'
import { createProject } from '../functions/core/project'

const config: ByoConfig = { provider: 'deepseek', model: 'deepseek-chat', apiKey: 'test-secret-not-a-real-key' }
const input = {
  requestId: 'byo-test', trace_id: 'byo-test',
  papers: [{ id: 'p1', title: 'Paper', abstract: 'We use method M with dataset D.' }],
  columns: [{ key: 'method', label: '方法' }],
}

describe('custom model settings', () => {
  it('stores credentials only in the supplied session storage', () => {
    const values = new Map<string, string>()
    const storage = { getItem: (key: string) => values.get(key) ?? null, setItem: (key: string, value: string) => { values.set(key, value) }, removeItem: (key: string) => { values.delete(key) } }
    saveByoConfig(storage, config)
    expect(readByoConfig(storage)).toEqual(config)
    clearByoConfig(storage)
    expect(readByoConfig(storage)).toBeNull()
  })

  it('rejects malformed or unknown provider settings', () => {
    const storage = { getItem: () => JSON.stringify({ provider: 'attacker.example', model: 'x', apiKey: 'secret' }), setItem: () => {}, removeItem: () => {} }
    expect(readByoConfig(storage)).toBeNull()
  })

  it('sends the key only to the selected fixed provider endpoint', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify([{ id: 'p1', method: { answer: 'M', evidence: 'method M' } }]) } }] }), { status: 200, headers: { 'content-type': 'application/json' } }))
    const items = await compareWithByo(input, config, new AbortController().signal, fetchMock)
    expect(items).toHaveLength(1)
    expect(fetchMock).toHaveBeenCalledOnce()
    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe(PROVIDERS.deepseek.endpoint)
    expect(init.headers.authorization).toBe(`Bearer ${config.apiKey}`)
    expect(JSON.parse(init.body).model).toBe(config.model)
    const prompt = buildComparePrompt(input)
    expect(JSON.parse(init.body).messages).toEqual([{ role: 'system', content: prompt.system }, { role: 'user', content: prompt.user }])
  })

  it('never treats an auth or upstream failure as a matrix', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response('{}', { status: 401 }))
    await expect(compareWithByo(input, config, new AbortController().signal, fetchMock)).rejects.toThrow('service_not_configured')
  })

  it('does not invent a paper row when model output is malformed', async () => {
    const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({ choices: [] }), { status: 200 }))
    await expect(compareWithByo(input, config, new AbortController().signal, fetchMock)).rejects.toThrow('llm_invalid_output')
  })

  it('project persistence has no credential field', () => {
    expect(JSON.stringify(createProject('x'))).not.toContain('apiKey')
  })
})
