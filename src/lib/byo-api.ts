import type { CompareInput } from '../../functions/handler'
import { buildComparePrompt } from '../../functions/providers/glm'
import { MAX_OUTPUT_TOKENS } from '../../functions/shared/config/limits'
import type { StorageLike } from './store'

export const PROVIDERS = {
  bailian: { label: '阿里云百炼', endpoint: 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions', defaultModel: 'glm-5.2-fast-preview' },
  deepseek: { label: 'DeepSeek', endpoint: 'https://api.deepseek.com/chat/completions', defaultModel: 'deepseek-chat' },
  openai: { label: 'OpenAI', endpoint: 'https://api.openai.com/v1/chat/completions', defaultModel: 'gpt-4.1-mini' },
} as const

export type ProviderId = keyof typeof PROVIDERS
export type ByoConfig = { provider: ProviderId; model: string; apiKey: string }
const SESSION_KEY = 'yanban.byo.session'

function isProvider(value: unknown): value is ProviderId {
  return typeof value === 'string' && Object.hasOwn(PROVIDERS, value)
}

export function readByoConfig(storage: StorageLike): ByoConfig | null {
  try {
    const raw = storage.getItem(SESSION_KEY)
    if (raw === null) return null
    const value: unknown = JSON.parse(raw)
    if (typeof value !== 'object' || value === null) return null
    const candidate = value as Partial<ByoConfig>
    if (!isProvider(candidate.provider) || typeof candidate.model !== 'string' || candidate.model.trim() === ''
      || candidate.model.length > 120 || typeof candidate.apiKey !== 'string' || candidate.apiKey.trim() === '') return null
    return { provider: candidate.provider, model: candidate.model, apiKey: candidate.apiKey }
  } catch { return null }
}

export function saveByoConfig(storage: StorageLike, config: ByoConfig): void {
  storage.setItem(SESSION_KEY, JSON.stringify(config))
}

export function clearByoConfig(storage: StorageLike): void {
  storage.removeItem(SESSION_KEY)
}

function modelContent(payload: unknown): string {
  if (typeof payload !== 'object' || payload === null) throw new Error('llm_invalid_output')
  const choices = (payload as { choices?: unknown }).choices
  if (!Array.isArray(choices) || choices.length === 0) throw new Error('llm_invalid_output')
  const content = (choices[0] as { message?: { content?: unknown } })?.message?.content
  if (typeof content !== 'string') throw new Error('llm_invalid_output')
  return content
}

function modelItems(content: string): unknown[] {
  let parsed: unknown
  try { parsed = JSON.parse(content.trim().replace(/^```(?:json)?\s*|\s*```$/g, '')) }
  catch { throw new Error('llm_invalid_output') }
  if (Array.isArray(parsed)) return parsed
  if (typeof parsed === 'object' && parsed !== null && Array.isArray((parsed as { items?: unknown }).items)) {
    return (parsed as { items: unknown[] }).items
  }
  throw new Error('llm_invalid_output')
}

export async function compareWithByo(
  input: CompareInput,
  config: ByoConfig,
  callerSignal: AbortSignal,
  fetchImpl: typeof fetch = globalThis.fetch,
): Promise<unknown[]> {
  const timeout = AbortSignal.timeout(45_000)
  const signal = AbortSignal.any([callerSignal, timeout])
  const prompt = buildComparePrompt(input)
  let response: Response
  try {
    response = await fetchImpl(PROVIDERS[config.provider].endpoint, {
      method: 'POST',
      headers: { authorization: `Bearer ${config.apiKey}`, 'content-type': 'application/json', accept: 'application/json' },
      body: JSON.stringify({
        model: config.model,
        messages: [{ role: 'system', content: prompt.system }, { role: 'user', content: prompt.user }],
        temperature: 0,
        max_tokens: MAX_OUTPUT_TOKENS,
        ...(config.provider === 'bailian' ? { enable_thinking: false } : {}),
      }),
      redirect: 'error',
      credentials: 'omit',
      signal,
    })
  } catch (error) {
    if (callerSignal.aborted) throw error
    if (timeout.aborted) throw new Error('upstream_timeout')
    throw new Error('network')
  }
  if (response.status === 401 || response.status === 403) throw new Error('service_not_configured')
  if (response.status === 429) throw new Error('upstream_rate_limited')
  if (!response.ok) throw new Error('internal_error')
  try { return modelItems(modelContent(await response.json())) }
  catch (error) {
    if (error instanceof Error && error.message === 'llm_invalid_output') throw error
    throw new Error('llm_invalid_output')
  }
}

/** Generic BYO completion returning the raw assistant text; the caller owns parsing and validation. */
export async function completeWithByo(
  messages: Array<{ role: string; content: string }>,
  config: ByoConfig,
  callerSignal: AbortSignal,
  fetchImpl: typeof fetch = globalThis.fetch,
): Promise<string> {
  const timeout = AbortSignal.timeout(45_000)
  const signal = AbortSignal.any([callerSignal, timeout])
  let response: Response
  try {
    response = await fetchImpl(PROVIDERS[config.provider].endpoint, {
      method: 'POST',
      headers: { authorization: `Bearer ${config.apiKey}`, 'content-type': 'application/json', accept: 'application/json' },
      body: JSON.stringify({
        model: config.model,
        messages,
        temperature: 0,
        max_tokens: MAX_OUTPUT_TOKENS,
        ...(config.provider === 'bailian' ? { enable_thinking: false } : {}),
      }),
      redirect: 'error',
      credentials: 'omit',
      signal,
    })
  } catch (error) {
    if (callerSignal.aborted) throw error
    if (timeout.aborted) throw new Error('upstream_timeout')
    throw new Error('network')
  }
  if (response.status === 401 || response.status === 403) throw new Error('service_not_configured')
  if (response.status === 429) throw new Error('upstream_rate_limited')
  if (!response.ok) throw new Error('internal_error')
  try { return modelContent(await response.json()) }
  catch { throw new Error('llm_invalid_output') }
}

/** Vision completion: sends an image_url content block plus a text prompt. Requires a vision-capable model. */
export async function visionWithByo(
  imageDataUrl: string,
  prompt: string,
  config: ByoConfig,
  callerSignal: AbortSignal,
  fetchImpl: typeof fetch = globalThis.fetch,
): Promise<string> {
  const timeout = AbortSignal.timeout(60_000)
  const signal = AbortSignal.any([callerSignal, timeout])
  const messages = [{
    role: 'user',
    content: [
      { type: 'image_url', image_url: { url: imageDataUrl } },
      { type: 'text', text: prompt },
    ],
  }]
  let response: Response
  try {
    response = await fetchImpl(PROVIDERS[config.provider].endpoint, {
      method: 'POST',
      headers: { authorization: `Bearer ${config.apiKey}`, 'content-type': 'application/json', accept: 'application/json' },
      body: JSON.stringify({ model: config.model, messages, temperature: 0, max_tokens: MAX_OUTPUT_TOKENS }),
      redirect: 'error',
      credentials: 'omit',
      signal,
    })
  } catch (error) {
    if (callerSignal.aborted) throw error
    if (timeout.aborted) throw new Error('upstream_timeout')
    throw new Error('network')
  }
  if (response.status === 401 || response.status === 403) throw new Error('service_not_configured')
  if (response.status === 429) throw new Error('upstream_rate_limited')
  if (!response.ok) throw new Error('internal_error')
  try { return modelContent(await response.json()) }
  catch { throw new Error('llm_invalid_output') }
}
