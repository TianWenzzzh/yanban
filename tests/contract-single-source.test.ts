import { describe, expect, it } from 'vitest'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { FOUR_STATUSES } from '../functions/shared/contracts/source-errors'

const apiSource = readFileSync(fileURLToPath(new URL('../src/lib/api.ts', import.meta.url)), 'utf8')

describe('four-state runtime vocabulary single source (contract §2 / board §4 check 1)', () => {
  it('exports the closed four states in contract order from the contract module', () => {
    expect([...FOUR_STATUSES]).toEqual(['full', 'degraded', 'no_evidence_confirmed', 'unavailable'])
  })

  it('frontend imports the contract array instead of redefining a second copy', () => {
    // Negative control fires if a local `const FOUR_STATUSES = ...` ever returns to api.ts.
    expect(apiSource).not.toMatch(/const\s+FOUR_STATUSES\s*=/)
    expect(apiSource).toMatch(/FOUR_STATUSES[\s\S]*?from\s+['"][^'"]*source-errors['"]/)
  })
})