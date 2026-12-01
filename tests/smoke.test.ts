import { describe, expect, it } from 'vitest'
import { APP_VERSION, productName } from '../src/config'

describe('project identity', () => {
  it('uses the StudyHack product identity', () => {
    expect(productName).toBe('研伴')
    expect(APP_VERSION).toBe('0.2.1-roadshow')
  })
})
