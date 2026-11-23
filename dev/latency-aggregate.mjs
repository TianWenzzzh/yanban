/**
 * 100 real requests → latency percentiles from request.end logs (CRIT-05 判据 5).
 * Uses the real handler route (health) so every line is a genuine request.end record.
 * Usage: deno run --allow-env dev/latency-aggregate.mjs
 */
const { createHandler } = await import('../functions/handler.ts')
const { setLogSink } = await import('../functions/shared/log/structured-log.ts')

const lines = []
setLogSink(line => { lines.push(line) })
const handler = createHandler({})
for (let i = 0; i < 100; i += 1) {
  await handler(new Request(`http://local/functions/v1/app/health`))
}
setLogSink(null)

const latencies = lines
  .map(line => JSON.parse(line))
  .filter(record => record.event === 'request.end' && typeof record.latency_ms === 'number')
  .map(record => record.latency_ms)
  .sort((a, b) => a - b)
const pick = p => latencies[Math.min(latencies.length - 1, Math.floor(latencies.length * p))]
console.log(JSON.stringify({
  n: latencies.length,
  p50_ms: pick(0.5),
  p95_ms: pick(0.95),
  p99_ms: pick(0.99),
  max_ms: latencies[latencies.length - 1],
  source: 'request.end records from 100 real handler invocations (health route)',
}, null, 2))
