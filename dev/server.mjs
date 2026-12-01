import { createServer } from 'node:http'
import { Readable } from 'node:stream'
import { createHandler } from '../functions/handler.ts'
import { searchAll } from '../functions/providers/search.ts'

const handler = createHandler({ search: query => searchAll(query) })

const server = createServer(async (incoming, outgoing) => {
  try {
    const method = incoming.method ?? 'GET'
    const headers = new Headers()
    for (const [name, value] of Object.entries(incoming.headers)) {
      if (Array.isArray(value)) for (const item of value) headers.append(name, item)
      else if (value !== undefined) headers.set(name, value)
    }
    const body = method === 'GET' || method === 'HEAD' ? undefined : Readable.toWeb(incoming)
    const request = new Request(new URL(incoming.url ?? '/', 'http://127.0.0.1:8000'), {
      method, headers, body, duplex: 'half',
    })
    const response = await handler(request)
    outgoing.writeHead(response.status, Object.fromEntries(response.headers))
    if (response.body) Readable.fromWeb(response.body).pipe(outgoing)
    else outgoing.end()
  } catch {
    outgoing.writeHead(500, { 'content-type': 'application/json; charset=utf-8' })
    outgoing.end(JSON.stringify({ error: 'internal_error' }))
  }
})

const functionPort = Number(process.env.FUNCTION_PORT || 18081)
server.listen(functionPort, '127.0.0.1', () => {
  console.log(`StudyHack function development server: http://127.0.0.1:${functionPort}`)
})
