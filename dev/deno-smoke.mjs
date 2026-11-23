/**
 * Local Deno runtime smoke (CRIT-edge-compat V3 supporting evidence, NOT a cloud measurement).
 *
 * Measures on Deno 2.9.2 locally: module cold-init time, handler latency, env fail-closed
 * behaviour without GLM_API_KEY, and the timeout budgets that must sit inside any platform
 * wall-clock limit. Cloud deployment measurements remain a separate, still-pending item.
 *
 * Usage: deno run --allow-env dev/deno-smoke.mjs
 */

const t0 = performance.now()
const { createHandler } = await import('../functions/handler.ts')
const { searchAll } = await import('../functions/providers/search.ts')
const { GLM_TIMEOUT_MS, SEARCH_TIMEOUT_MS, SEARCH_SOURCE_TIMEOUT_MS } = await import('../functions/shared/config/limits.ts')
const importMs = Math.round(performance.now() - t0)

const handler = createHandler({ search: query => searchAll(query) })

const t1 = performance.now()
const health = await handler(new Request('http://local/functions/v1/app/health'))
const healthMs = Math.round(performance.now() - t1)
const healthBody = await health.json()

const hadKey = Boolean(Deno.env.get('GLM_API_KEY'))
const t2 = performance.now()
const compare = await handler(new Request('http://local/functions/v1/app/compare', {
  method: 'POST',
  headers: { 'content-type': 'application/json' },
  body: JSON.stringify({
    requestId: crypto.randomUUID(),
    papers: [
      { id: 'p1', title: 'A', abstract: 'alpha' },
      { id: 'p2', title: 'B', abstract: 'beta' },
    ],
    columns: [{ key: 'method', label: '方法' }],
  }),
}))
const compareMs = Math.round(performance.now() - t2)
const compareBody = await compare.json()

// Env fail-closed: with no key the compare path must answer service_not_configured and
// must not have attempted any LLM network call (status 503, code verifiable below).
const failClosed = hadKey ? 'skipped (key present)' : (compare.status === 503 && compareBody.error === 'service_not_configured' ? 'PASS' : 'FAIL')

console.log(JSON.stringify({
  runtime: `deno ${Deno.version.deno}`,
  module_cold_init_ms: importMs,
  health: { status: health.status, latency_ms: healthMs, body: healthBody },
  env_fail_closed_no_key: failClosed,
  compare_without_key: { status: compare.status, error: compareBody.error, latency_ms: compareMs },
  timeout_budgets: {
    llm_budget_ms: GLM_TIMEOUT_MS,
    request_timeout_ms: SEARCH_TIMEOUT_MS,
    source_timeout_ms: SEARCH_SOURCE_TIMEOUT_MS,
    note: 'must sit below the platform wall-clock ceiling with >=1s margin (platform value pending cloud deploy)',
  },
}, null, 2))
