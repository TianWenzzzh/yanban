import { describe, expect, test } from 'vitest'
import { visionWithByo } from '../src/lib/byo-api.ts'
import type { ByoConfig } from '../src/lib/byo-api.ts'

const config: ByoConfig = { provider: 'bailian', model: 'glm-4.5v', apiKey: 'test-key' }

describe('vision BYO call', () => {
  test('sends an image_url content block plus the prompt and returns the model text', async () => {
    let body: { messages: Array<{ role: string; content: unknown }> } | null = null
    const fetchImpl = async (_url: string, init: { body: string }) => {
      body = JSON.parse(init.body)
      return new Response(JSON.stringify({ choices: [{ message: { content: '图中是一只猫。' } }] }), { status: 200, headers: { 'content-type': 'application/json' } })
    }
    const text = await visionWithByo('data:image/png;base64,AAAA', '描述图片', config, AbortSignal.timeout(5000), fetchImpl as unknown as typeof fetch)
    expect(text).toBe('图中是一只猫。')
    const content = body!.messages[0].content as Array<{ type: string; image_url?: { url: string } }>
    expect(Array.isArray(content)).toBe(true)
    expect(content.some(c => c.type === 'image_url' && c.image_url?.url === 'data:image/png;base64,AAAA')).toBe(true)
    expect(content.some(c => c.type === 'text')).toBe(true)
  })
})