import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import RecommendationsTable from '../../src/components/recommendations/RecommendationsTable.vue'

const items = [
  {
    lesson_id: 10,
    subject: 'Физика',
    source_classroom: 'А-101',
    assignment_type: 'direct' as const,
    classroom_number: 'Б-201',
    total_cost: 2.5,
    breakdown: [{ label: 'same building', value: 0 }],
    alternatives: [],
  },
]

describe('RecommendationsTable', () => {
  it('emits selectAll and clearAll', async () => {
    const wrapper = mount(RecommendationsTable, {
      props: {
        items,
        selectedLessonIds: [],
      },
    })
    await wrapper.findAll('button')[0].trigger('click')
    await wrapper.findAll('button')[1].trigger('click')
    expect(wrapper.emitted('selectAll')).toBeTruthy()
    expect(wrapper.emitted('clearAll')).toBeTruthy()
  })
})
