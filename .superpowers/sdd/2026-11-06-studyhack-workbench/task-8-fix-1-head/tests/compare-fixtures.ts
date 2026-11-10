import type { CompareInput } from '../functions/handler'

export const validCompareBody = JSON.stringify({
  requestId: '7f2c2375-2e7e-4f0c-a43f-c30f6f3c816f',
  papers: [
    { id: 'p1', title: 'ReAct', abstract: 'We present ReAct.' },
    { id: 'p2', title: 'Reflexion', abstract: 'We present Reflexion.' },
  ],
  columns: [{ key: 'method', label: '方法' }],
})

export function compareRequest(body: string | Uint8Array = validCompareBody) {
  return new Request('https://site.example/functions/v1/app/compare', {
    // The pinned fixture signature accepts raw bytes; the runtime does, the DOM union does not name it.
    method: 'POST', headers: { 'content-type': 'application/json' }, body: body as BodyInit,
  })
}

/** Shape of `validCompareBody`, used only by the fixture helpers below. */
export type CompareBody = {
  requestId: string
  papers: Array<{ id: string; title: string; abstract: string }>
  columns: Array<{ key: string; label: string }>
  [extra: string]: unknown
}

/** Parsed twin of `validCompareBody` for provider-level tests. */
export const validCompareInput: CompareInput = JSON.parse(validCompareBody) as CompareInput

/** Valid input with overrides; extra keys stay possible so tests can try to smuggle parameters. */
export function compareInputWith(overrides: Record<string, unknown> = {}): CompareInput {
  return { ...(JSON.parse(validCompareBody) as CompareInput), ...overrides }
}

/** Valid JSON body with overrides; extra keys are kept, never dropped, by the fixture. */
export function compareBodyWith(overrides: Record<string, unknown> = {}): string {
  return JSON.stringify({ ...(JSON.parse(validCompareBody) as CompareBody), ...overrides })
}

export type ChunkedCompareRequest = { request: Request; cancelled(): number }

/**
 * Chunked request body that records how often the source was cancelled, so the 413 path can be
 * proven to release the stream instead of draining it.
 */
export function chunkedCompareRequest(chunks: string[]): ChunkedCompareRequest {
  const encoder = new TextEncoder()
  const pending = chunks.map(chunk => encoder.encode(chunk))
  let cancelled = 0
  const stream = new ReadableStream<Uint8Array>({
    pull(controller) {
      const chunk = pending.shift()
      if (chunk) controller.enqueue(chunk)
      else controller.close()
    },
    cancel() { cancelled += 1 },
  })
  return {
    // `duplex` is required by the runtime for streaming request bodies but missing from the DOM types.
    request: new Request('https://site.example/functions/v1/app/compare', {
      method: 'POST', headers: { 'content-type': 'application/json' },
      body: stream, duplex: 'half',
    } as RequestInit),
    cancelled: () => cancelled,
  }
}

/**
 * Body that streams a valid partial JSON chunk and then fails, the way an upload aborted
 * mid-transfer does. Everything after the first chunk rejects with `message`.
 */
export function failingBodyCompareRequest(message: string): Request {
  const encoder = new TextEncoder()
  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      // A truncated prefix of the valid fixture: real bytes and the beginning of real JSON.
      controller.enqueue(encoder.encode(validCompareBody.slice(0, 48)))
    },
    pull(controller) {
      controller.error(new Error(message))
    },
  })
  return new Request('https://site.example/functions/v1/app/compare', {
    method: 'POST', headers: { 'content-type': 'application/json' },
    body: stream, duplex: 'half',
  } as RequestInit)
}

/** ASCII payload of exactly `bytes` UTF-8 bytes, padded inside the second abstract. */
export function compareBodyOfByteLength(bytes: number): string {
  const body = JSON.parse(validCompareBody) as CompareBody
  const skeleton = { ...body, papers: [body.papers[0], { ...body.papers[1], abstract: '' }] }
  const filler = 'x'.repeat(bytes - new TextEncoder().encode(JSON.stringify(skeleton)).length)
  const padded = { ...body, papers: [body.papers[0], { ...body.papers[1], abstract: filler }] }
  const encoded = new TextEncoder().encode(JSON.stringify(padded))
  if (encoded.length !== bytes) throw new Error(`fixture cannot reach exactly ${bytes} bytes`)
  return JSON.stringify(padded)
}

/** Exactly `chunks` fixed-size pieces whose total is exactly `bytes` UTF-8 bytes. */
export function compareChunksOfByteLength(bytes: number, chunks: number): string[] {
  const piece = 'y'.repeat(bytes / chunks)
  return Array.from({ length: chunks }, () => piece)
}
