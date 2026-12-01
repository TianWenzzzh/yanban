/**
 * Single source for runtime limits and quotas (contract v2.4 §9). Every value below was
 * migrated verbatim from the previous hardcoded literals on 2026-11-10; each is marked
 * pending a load-test baseline, so no number here is a stress-tested recommendation.
 *
 * Keep this the only place that holds a value: other modules import the key name and never
 * redeclare the number, so a change cannot silently diverge across files.
 */

/** limit_name: max_output_tokens — cap on one GLM completion (verbatim from glm.ts). */
export const MAX_OUTPUT_TOKENS = 1800

/** limit_name: daily_compare_limit — server-side per-day real comparison quota (verbatim from config.ts). */
export const DAILY_COMPARE_LIMIT = 60

/** limit_name: llm_budget_ms — wall-clock budget for one GLM call (verbatim: GLM_TIMEOUT_MS). */
export const GLM_TIMEOUT_MS = 45_000

/** limit_name: request_timeout_ms — overall search fan-out budget (verbatim: 12s). */
export const SEARCH_TIMEOUT_MS = 12_000

/** limit_name: source_timeout_ms — per-source budget; parallel sources take the max, not the sum. */
export const SEARCH_SOURCE_TIMEOUT_MS = 8_000

/** limit_name: rate_limit_rpm — single-handler-instance shared burst guard (requests/minute). Pending a load-test baseline. */
export const RATE_LIMIT_RPM = 30

/** Aggregate burst guard; bounds fan-out even when client-supplied subjects rotate. Pending load-test baseline. */
export const RATE_LIMIT_GLOBAL_RPM = 300

/** limit_name: min_compare_papers — smallest legal comparison batch (verbatim from handler.ts). */
export const MIN_COMPARE_PAPERS = 2

/** limit_name: max_compare_papers — largest legal comparison batch (verbatim from handler.ts). */
export const MAX_COMPARE_PAPERS = 4

/** limit_name: compare_merge_ms — client window that merges compare submits into one request. */
export const COMPARE_MERGE_WINDOW_MS = 250
