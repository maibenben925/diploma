import { describe, expect, it } from 'vitest'
import { getLessonColorClasses } from '../../src/utils/colors'

describe('getLessonColorClasses', () => {
  it('adds cancelled styles for cancelled lessons', () => {
    const classes = getLessonColorClasses('lecture', 'cancelled')
    expect(classes).toContain('line-through')
    expect(classes).toContain('bg-zinc-100')
  })

  it('adds dashed style for awaiting reschedule', () => {
    const classes = getLessonColorClasses('practice', 'awaiting_reschedule')
    expect(classes).toContain('border-dashed')
    expect(classes).toContain('amber-50')
  })
})
