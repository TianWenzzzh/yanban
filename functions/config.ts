export const APP_VERSION = '0.2.1-roadshow'

/** Re-exported from the single limits source; the value lives in functions/shared/config/limits.ts. */
export { DAILY_COMPARE_LIMIT } from './shared/config/limits.ts'
export const GLM_MODEL = 'glm-5.2-fast-preview'

/**
 * G1 generate–verify double call. Standing cost authorization covers ≤60 compares × ≤2 calls/day;
 * the pre-registered A/B (g1-verify-ab-preregistration.md) decides whether it stays on.
 */
export const VERIFY_PASS_ENABLED = true
