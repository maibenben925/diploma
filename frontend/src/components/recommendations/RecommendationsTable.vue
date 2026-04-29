<script setup lang="ts">
import { computed, ref } from 'vue'
import type { RecommendationResult } from '../../api/types/incident'

const props = defineProps<{
  items: RecommendationResult[]
  selectedLessonIds: number[]
}>()

const emit = defineEmits<{
  toggle: [lessonId: number]
  selectAll: []
  clearAll: []
}>()

const expandedIds = ref<number[]>([])

const selectedCount = computed(() => props.items.filter((item) => props.selectedLessonIds.includes(item.lesson_id)).length)

function assignmentLabel(type: RecommendationResult['assignment_type']) {
  if (type === 'direct') return 'Прямой перенос'
  if (type === 'split') return 'Разделение'
  if (type === 'swap') return 'Рокировка'
  return 'Не подобрана'
}

function assignmentClass(type: RecommendationResult['assignment_type']) {
  if (type === 'direct') return 'bg-blue-100 text-blue-800'
  if (type === 'split') return 'bg-orange-100 text-orange-800'
  if (type === 'swap') return 'bg-violet-100 text-violet-800'
  return 'bg-red-100 text-red-800'
}

function toggleExpand(id: number) {
  expandedIds.value = expandedIds.value.includes(id)
    ? expandedIds.value.filter((item) => item !== id)
    : [...expandedIds.value, id]
}
</script>

<template>
  <div class="space-y-3">
    <div class="flex items-center justify-between text-sm text-zinc-600">
      <span>Подтверждено: {{ selectedCount }} из {{ items.length }}</span>
      <div class="flex gap-2">
        <button class="rounded border border-zinc-300 px-2 py-1" @click="emit('selectAll')">Подтвердить все</button>
        <button class="rounded border border-zinc-300 px-2 py-1" @click="emit('clearAll')">Снять все</button>
      </div>
    </div>

    <div class="max-h-[460px] overflow-auto border border-zinc-200">
      <table class="min-w-full text-sm">
        <thead class="bg-zinc-50">
          <tr>
            <th class="p-2 text-left">✓</th>
            <th class="p-2 text-left">Занятие</th>
            <th class="p-2 text-left">Было</th>
            <th class="p-2 text-left">Тип решения</th>
            <th class="p-2 text-left">Предлагается</th>
            <th class="p-2 text-left">Стоимость</th>
            <th class="p-2 text-left">Объяснение</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="item in items" :key="item.lesson_id">
            <tr class="border-t border-zinc-200" :class="item.assignment_type === 'none' ? 'bg-red-50' : ''">
              <td class="p-2 align-top">
                <input
                  type="checkbox"
                  :disabled="item.assignment_type === 'none'"
                  :checked="selectedLessonIds.includes(item.lesson_id)"
                  @change="emit('toggle', item.lesson_id)"
                />
              </td>
              <td class="p-2 align-top">{{ item.subject ?? `Занятие #${item.lesson_id}` }}</td>
              <td class="p-2 align-top">{{ item.source_classroom ?? '—' }}</td>
              <td class="p-2 align-top">
                <span class="rounded px-2 py-1 text-xs" :class="assignmentClass(item.assignment_type)">
                  {{ assignmentLabel(item.assignment_type) }}
                </span>
              </td>
              <td class="p-2 align-top">
                {{ item.classroom_number ?? 'Не подобрана' }}
                <template v-if="item.secondary_classroom_number"> + {{ item.secondary_classroom_number }}</template>
              </td>
              <td class="p-2 align-top">{{ item.total_cost ?? '—' }}</td>
              <td class="p-2 align-top">
                <button class="underline" @click="toggleExpand(item.lesson_id)">Подробнее</button>
              </td>
            </tr>
            <tr v-if="expandedIds.includes(item.lesson_id)" class="border-t border-zinc-100 bg-zinc-50">
              <td />
              <td colspan="6" class="p-2">
                <div class="grid gap-2 md:grid-cols-2">
                  <div class="rounded border border-zinc-200 bg-white p-2">
                    <p class="mb-1 text-xs font-semibold">Breakdown</p>
                    <div v-if="item.breakdown?.length" class="space-y-1 text-xs">
                      <div v-for="part in item.breakdown" :key="part.label" class="flex justify-between gap-2">
                        <span>{{ part.label }}</span>
                        <span>{{ part.value }}</span>
                      </div>
                    </div>
                    <p v-else class="text-xs text-zinc-500">Нет подробностей.</p>
                  </div>
                  <div class="rounded border border-zinc-200 bg-white p-2">
                    <p class="mb-1 text-xs font-semibold">Alternatives</p>
                    <div v-if="item.alternatives?.length" class="space-y-1 text-xs">
                      <div
                        v-for="alt in item.alternatives"
                        :key="`${item.lesson_id}-${alt.classroom_id}`"
                        class="flex items-center justify-between gap-2"
                      >
                        <span>{{ alt.classroom_number }} ({{ alt.total_cost }})</span>
                        <span class="text-zinc-500">{{ alt.short_reason || '—' }}</span>
                      </div>
                    </div>
                    <p v-else class="text-xs text-zinc-500">Нет альтернатив.</p>
                  </div>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </div>
</template>
