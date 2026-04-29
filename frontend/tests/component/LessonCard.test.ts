import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import LessonCard from '../../src/components/schedule/LessonCard.vue'

const baseLesson = {
  id: 1,
  subject: 'Математика',
  lesson_type: 'lecture' as const,
  status: 'scheduled' as const,
  group_names: ['БИВТ-25-6'],
  teacher_names: ['Иванов И. И.'],
}

describe('LessonCard', () => {
  it('renders moved badge', () => {
    const wrapper = mount(LessonCard, {
      props: { lesson: { ...baseLesson, status: 'moved' as const } },
    })
    expect(wrapper.text()).toContain('↪ перенос')
  })

  it('renders cancelled badge', () => {
    const wrapper = mount(LessonCard, {
      props: { lesson: { ...baseLesson, status: 'cancelled' as const } },
    })
    expect(wrapper.text()).toContain('отменено')
  })
})
