/**
 * Structured single-line JSON logging (contract §4 field names; subject-5 upgrade target).
 *
 * Every record is one JSON object per line: `{ ts, level, event, ...fields }`. Field names are
 * taken from the shared contract so logs, envelopes and evaluation records line up; this module
 * never receives prompt text, credentials or upstream bodies — callers pass lengths and codes only.
 */

export type LogLevel = 'INFO' | 'WARN' | 'ERROR'

/** Allowed field names. Anything outside this set is dropped at serialization time. */
export const LOG_FIELDS = [
  'request_id',
  'trace_id',
  'span_id',
  'route',
  'method',
  'latency_ms',
  'model',
  'upstream',
  'upstream_status',
  'status',
  'http_status',
  'unavailable_reason',
  'error_code',
  'limit_name',
  'limit_value',
  'observed_value',
  'window_ms',
  'result_count',
  'retry_count',
  'prompt_chars',
  'spill_chars',
  'missing_source_count',
  'mapped_term_count',
  'unmapped_terms',
  'english_route',
] as const

export type LogFieldName = (typeof LOG_FIELDS)[number]
export type LogFields = Partial<Record<LogFieldName, string | number | boolean>>

const ALLOWED = new Set<string>(LOG_FIELDS)

/** Sink is replaceable so tests can capture lines without touching console. */
let sink: (line: string) => void = (line) => console.log(line)

export function setLogSink(next: ((line: string) => void) | null): void {
  sink = next ?? ((line) => console.log(line))
}

/** Emits exactly one line. Unknown field names are dropped rather than guessed at. */
export function structuredLog(level: LogLevel, event: string, fields: LogFields = {}): void {
  const record: Record<string, unknown> = { ts: new Date().toISOString(), level, event }
  for (const [key, value] of Object.entries(fields)) {
    if (ALLOWED.has(key) && value !== undefined) record[key] = value
  }
  sink(JSON.stringify(record))
}
