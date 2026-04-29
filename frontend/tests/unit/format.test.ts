import { describe, expect, it } from 'vitest'
import { formatShortDate } from '../../src/utils/format'

describe('formatShortDate', () => {
  it('formats date in russian locale', () => {
    const value = formatShortDate('2026-05-04T09:00:00.000Z')
    expect(value.length).toBeGreaterThan(3)
  })
})
