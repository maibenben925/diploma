import { describe, expect, it, vi } from 'vitest'
import { generateIdempotencyKey } from '../../src/utils/idempotency'

describe('generateIdempotencyKey', () => {
  it('returns randomUUID result', () => {
    const spy = vi.spyOn(globalThis.crypto, 'randomUUID').mockReturnValue('fixed-key')
    expect(generateIdempotencyKey()).toBe('fixed-key')
    spy.mockRestore()
  })
})
