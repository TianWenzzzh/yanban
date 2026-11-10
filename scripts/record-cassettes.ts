/**
 * One-time cassette recorder for the EXP-01 replay test (run with Deno, network authorized).
 * Records the EXACT product request URLs and preserves status/headers/body verbatim with
 * provenance. A source that errors or times out is reported in the manifest and produces no
 * cassette — nothing is fabricated.
 *
 * Run: deno run --allow-net --allow-write scripts/record-cassettes.ts <query>
 */
const cassetteDir = 'cassettes'
const query = Deno.args[0] ?? 'learning'

const sources = [
  {
    name: 'crossref',
    url: `https://api.crossref.org/works?${new URLSearchParams({ 'query.bibliographic': query, rows: '12' })}`,
  },
  {
    name: 'openalex',
    url: `https://api.openalex.org/works?${new URLSearchParams({ search: query, 'per-page': '12' })}`,
  },
  {
    name: 'arxiv',
    url: `https://export.arxiv.org/api/query?${new URLSearchParams({
      search_query: `all:${query}`, start: '0', max_results: '12',
    })}`,
  },
]

const manifest: Record<string, unknown> = { query, recordedAt: new Date().toISOString(), sources: {} }

for (const { name, url } of sources) {
  const recordedAt = new Date().toISOString()
  try {
    const response = await fetch(url, { signal: AbortSignal.timeout(30_000) })
    const body = await response.text()
    const headers: Record<string, string> = {}
    response.headers.forEach((value, key) => { headers[key] = value })
    const cassette = { url, recordedAt, status: response.status, ok: response.ok, headers, body }
    await Deno.writeTextFile(`${cassetteDir}/${name}.json`, JSON.stringify(cassette, null, 2))
    ;(manifest.sources as Record<string, unknown>)[name] = { status: response.status, ok: response.ok, bytes: body.length }
    console.log(`recorded ${name}: ${response.status} ${body.length} bytes`)
  } catch (error) {
    ;(manifest.sources as Record<string, unknown>)[name] = { error: (error as Error).message }
    console.log(`FAILED ${name}: ${(error as Error).message}`)
  }
}

await Deno.writeTextFile(`${cassetteDir}/manifest.json`, JSON.stringify(manifest, null, 2))
console.log('manifest written')
