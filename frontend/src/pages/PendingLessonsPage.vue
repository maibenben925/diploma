<script setup lang="ts">
import { ref } from 'vue'
import { toast } from 'vue-sonner'
import {
  useApplyRecommendationsMutation,
  useLessonsQuery,
  useReschedulePendingMutation,
} from '../api/endpoints/lessons'
import RecommendationsTable from '../components/recommendations/RecommendationsTable.vue'
import { generateIdempotencyKey } from '../utils/idempotency'

const status = ref('awaiting_reschedule')
const query = useLessonsQuery({ status })
const selectedLessonIds = ref<number[]>([])
const pendingMutation = useReschedulePendingMutation()
const applyMutation = useApplyRecommendationsMutation()
const selectedRecommendationLessonIds = ref<number[]>([])
const recommendations = ref<Awaited<ReturnType<typeof pendingMutation.mutateAsync>>['recommendations']>([])

function toggleLesson(id: number) {
  selectedLessonIds.value = selectedLessonIds.value.includes(id)
    ? selectedLessonIds.value.filter((item) => item !== id)
    : [...selectedLessonIds.value, id]
}

function selectAllLessons() {
  selectedLessonIds.value = (query.data.value ?? []).map((item) => item.id)
}

async function runRecommendations() {
  const response = await pendingMutation.mutateAsync({ lessonIds: selectedLessonIds.value })
  recommendations.value = response.recommendations
  selectedRecommendationLessonIds.value = response.recommendations
    .filter((item) => item.assignment_type !== 'none')
    .map((item) => item.lesson_id)
}

function toggleRecommendation(id: number) {
  selectedRecommendationLessonIds.value = selectedRecommendationLessonIds.value.includes(id)
    ? selectedRecommendationLessonIds.value.filter((item) => item !== id)
    : [...selectedRecommendationLessonIds.value, id]
}

async function applyRecommendations() {
  const selected = recommendations.value.filter((item) => selectedRecommendationLessonIds.value.includes(item.lesson_id))
  await applyMutation.mutateAsync({
    idempotencyKey: generateIdempotencyKey(),
    assignments: selected.map((item) => ({
      lesson_id: item.lesson_id,
      classroom_id: item.classroom_id ?? null,
      secondary_classroom_id: item.secondary_classroom_id ?? null,
      assignment_type: item.assignment_type,
      swap_with_lesson_id: item.swap_with_lesson_id ?? null,
      swap_target_classroom_id: item.swap_target_classroom_id ?? null,
    })),
  })
  toast.success('Переносы применены')
  recommendations.value = []
  selectedRecommendationLessonIds.value = []
}
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold">Занятия для переноса</h1>

    <div v-if="query.isLoading.value" class="rounded-md border border-zinc-200 p-4">Загрузка...</div>
    <div v-else-if="query.isError.value" class="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      Ошибка загрузки занятий.
      <button class="ml-2 underline" @click="query.refetch()">Повторить</button>
    </div>
    <div v-else-if="!query.data.value?.length" class="rounded-md border border-zinc-200 p-4 text-sm text-zinc-500">
      Нет занятий со статусом awaiting_reschedule.
    </div>
    <div v-else class="space-y-3">
      <div class="flex gap-2">
        <button class="rounded border border-zinc-300 px-2 py-1 text-sm" @click="selectAllLessons">Выбрать всё</button>
        <button class="rounded border border-zinc-300 px-2 py-1 text-sm" @click="selectedLessonIds = []">Снять выбор</button>
        <button class="rounded bg-zinc-900 px-3 py-1.5 text-sm text-white" @click="runRecommendations">
          Подобрать аудитории для выбранных →
        </button>
      </div>

      <div class="overflow-auto rounded-md border border-zinc-200">
        <table class="min-w-full text-sm">
          <thead class="bg-zinc-50">
            <tr>
              <th class="p-2 text-left">✓</th>
              <th class="p-2 text-left">Дата</th>
              <th class="p-2 text-left">Пара</th>
              <th class="p-2 text-left">Аудитория</th>
              <th class="p-2 text-left">Дисциплина</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in query.data.value" :key="item.id" class="border-t border-zinc-200">
              <td class="p-2">
                <input type="checkbox" :checked="selectedLessonIds.includes(item.id)" @change="toggleLesson(item.id)" />
              </td>
              <td class="p-2">{{ item.date ?? '—' }}</td>
              <td class="p-2">{{ item.pair_number ?? '—' }}</td>
              <td class="p-2">{{ item.classroom_number ?? '—' }}</td>
              <td class="p-2">{{ item.subject ?? '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="recommendations.length" class="rounded-md border border-zinc-200 p-4">
      <RecommendationsTable
        :items="recommendations"
        :selected-lesson-ids="selectedRecommendationLessonIds"
        @toggle="toggleRecommendation"
        @select-all="selectedRecommendationLessonIds = recommendations.filter((i) => i.assignment_type !== 'none').map((i) => i.lesson_id)"
        @clear-all="selectedRecommendationLessonIds = []"
      />
      <button class="mt-3 rounded bg-zinc-900 px-3 py-2 text-sm text-white" @click="applyRecommendations">
        Применить
      </button>
    </div>
  </section>
</template>
