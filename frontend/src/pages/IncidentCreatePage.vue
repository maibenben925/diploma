<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import axios from 'axios'
import { useClassroomsQuery } from '../api/endpoints/classrooms'
import {
  useCreateIncidentMutation,
  useIncidentApplyMutation,
  useIncidentPreviewMutation,
  useIncidentRecommendationsMutation,
} from '../api/endpoints/incidents'
import type { RecommendationResult } from '../api/types/incident'
import RecommendationsTable from '../components/recommendations/RecommendationsTable.vue'
import { useIncidentWizardStore, type IncidentReason } from '../stores/incidentWizard'

const router = useRouter()
const wizard = useIncidentWizardStore()
const {
  step,
  reason,
  description,
  classroomIds,
  startsAt,
  endsAt,
  selectedLessonIds,
  incidentId,
  idempotencyKey,
} = storeToRefs(wizard)

const classroomsQuery = useClassroomsQuery()
const previewMutation = useIncidentPreviewMutation()
const createMutation = useCreateIncidentMutation()
const recsMutation = useIncidentRecommendationsMutation()
const applyMutation = useIncidentApplyMutation()
const selectedRecommendationLessonIds = ref<number[]>([])
const applyConflictMessage = ref('')

const reasons: Array<{ value: IncidentReason; label: string }> = [
  { value: 'repair', label: 'Ремонт' },
  { value: 'emergency', label: 'Аварийное отключение' },
  { value: 'event', label: 'Мероприятие' },
  { value: 'other', label: 'Другое' },
]

const recommendations = computed(() => recsMutation.data.value?.recommendations ?? [])
const confirmedRecommendations = computed(() =>
  recommendations.value.filter((item) => selectedRecommendationLessonIds.value.includes(item.lesson_id)),
)

async function loadPreview() {
  if (!classroomIds.value.length || !startsAt.value || !endsAt.value) {
    toast.error('Заполните аудитории и период')
    return
  }
  const preview = await previewMutation.mutateAsync({
    reason: reason.value,
    description: description.value,
    classroom_ids: classroomIds.value,
    starts_at: startsAt.value,
    ends_at: endsAt.value,
  })
  selectedLessonIds.value = preview.lessons.map((item) => item.lesson_id)
  step.value = 2
}

async function createAndRecommend() {
  const createResult = await createMutation.mutateAsync({
    reason: reason.value,
    description: description.value,
    classroom_ids: classroomIds.value,
    starts_at: startsAt.value,
    ends_at: endsAt.value,
    lesson_ids: selectedLessonIds.value,
  })
  incidentId.value = createResult.incident_id
  const recs = await recsMutation.mutateAsync({ incidentId: createResult.incident_id })
  selectedRecommendationLessonIds.value = recs.recommendations
    .filter((item) => item.assignment_type !== 'none')
    .map((item) => item.lesson_id)
  step.value = 3
}

function toggleLesson(lessonId: number) {
  if (selectedLessonIds.value.includes(lessonId)) {
    selectedLessonIds.value = selectedLessonIds.value.filter((id) => id !== lessonId)
  } else {
    selectedLessonIds.value = [...selectedLessonIds.value, lessonId]
  }
}

function toggleRecommendation(lessonId: number) {
  if (selectedRecommendationLessonIds.value.includes(lessonId)) {
    selectedRecommendationLessonIds.value = selectedRecommendationLessonIds.value.filter((id) => id !== lessonId)
  } else {
    selectedRecommendationLessonIds.value = [...selectedRecommendationLessonIds.value, lessonId]
  }
}

function pickClassroomId(item: RecommendationResult) {
  if (item.assignment_type === 'none') return null
  return item.classroom_id ?? null
}

async function applyRecommendations() {
  if (!incidentId.value) return
  applyConflictMessage.value = ''
  try {
    await applyMutation.mutateAsync({
      incidentId: incidentId.value,
      idempotencyKey: idempotencyKey.value,
      assignments: confirmedRecommendations.value.map((item) => ({
        lesson_id: item.lesson_id,
        classroom_id: pickClassroomId(item),
        secondary_classroom_id: item.secondary_classroom_id ?? null,
        assignment_type: item.assignment_type,
        swap_with_lesson_id: item.swap_with_lesson_id ?? null,
        swap_target_classroom_id: item.swap_target_classroom_id ?? null,
      })),
    })
    toast.success(`Применено ${confirmedRecommendations.value.length} переносов`)
    await router.push(`/incidents/${incidentId.value}`)
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 409) {
      applyConflictMessage.value =
        error.response.data?.error?.message ?? 'Часть аудиторий стала занята. Перезапросите рекомендации.'
      toast.error('Не удалось применить переносы из-за конфликтов')
      return
    }
    toast.error('Ошибка применения рекомендаций')
  }
}

function selectAllRecommendations() {
  selectedRecommendationLessonIds.value = recommendations.value
    .filter((item) => item.assignment_type !== 'none')
    .map((item) => item.lesson_id)
}

function clearRecommendations() {
  selectedRecommendationLessonIds.value = []
}

async function refreshRecommendations() {
  if (!incidentId.value) return
  const recs = await recsMutation.mutateAsync({ incidentId: incidentId.value })
  selectedRecommendationLessonIds.value = recs.recommendations
    .filter((item) => item.assignment_type !== 'none')
    .map((item) => item.lesson_id)
  applyConflictMessage.value = ''
}
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold">Создание инцидента</h1>
    <p class="text-sm text-zinc-500">Шаг {{ step }} из 3</p>

    <div v-if="step === 1" class="space-y-3 rounded-md border border-zinc-200 p-4">
      <label class="block text-sm">
        Причина
        <select v-model="reason" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5">
          <option v-for="item in reasons" :key="item.value" :value="item.value">{{ item.label }}</option>
        </select>
      </label>
      <label class="block text-sm">
        Описание
        <textarea v-model="description" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" rows="3" />
      </label>
      <label class="block text-sm">
        Аудитории
        <select v-model="classroomIds" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" multiple>
          <option v-for="item in classroomsQuery.data.value ?? []" :key="item.id" :value="item.id">
            {{ item.number }} · {{ item.building }}, эт. {{ item.floor }}
          </option>
        </select>
      </label>
      <div class="grid grid-cols-2 gap-2">
        <label class="block text-sm">
          Период с
          <input v-model="startsAt" type="datetime-local" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
        </label>
        <label class="block text-sm">
          Период по
          <input v-model="endsAt" type="datetime-local" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
        </label>
      </div>
      <button class="rounded bg-zinc-900 px-3 py-2 text-sm text-white" @click="loadPreview">
        Далее → Просмотр пострадавших
      </button>
    </div>

    <div v-else-if="step === 2" class="space-y-3 rounded-md border border-zinc-200 p-4">
      <div class="text-sm text-zinc-600">
        Под инцидент попадает {{ previewMutation.data.value?.total_lessons ?? 0 }} занятий в
        {{ previewMutation.data.value?.total_classrooms ?? 0 }} аудиториях.
      </div>
      <div class="max-h-[420px] overflow-auto border border-zinc-200">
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
            <tr v-for="item in previewMutation.data.value?.lessons ?? []" :key="item.lesson_id" class="border-t border-zinc-200">
              <td class="p-2">
                <input
                  type="checkbox"
                  :checked="selectedLessonIds.includes(item.lesson_id)"
                  @change="toggleLesson(item.lesson_id)"
                />
              </td>
              <td class="p-2">{{ item.date }}</td>
              <td class="p-2">{{ item.pair_number }}</td>
              <td class="p-2">{{ item.classroom_number }}</td>
              <td class="p-2">{{ item.subject }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <div class="flex gap-2">
        <button class="rounded border border-zinc-300 px-3 py-2 text-sm" @click="step = 1">← Назад</button>
        <button class="rounded bg-zinc-900 px-3 py-2 text-sm text-white" @click="createAndRecommend">
          Создать инцидент и подобрать аудитории →
        </button>
      </div>
    </div>

    <div v-else class="space-y-3 rounded-md border border-zinc-200 p-4">
      <div v-if="applyConflictMessage" class="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
        {{ applyConflictMessage }}
        <button class="ml-2 underline" @click="refreshRecommendations">Перезапросить рекомендации</button>
      </div>
      <RecommendationsTable
        :items="recommendations"
        :selected-lesson-ids="selectedRecommendationLessonIds"
        @toggle="toggleRecommendation"
        @select-all="selectAllRecommendations"
        @clear-all="clearRecommendations"
      />
      <div class="flex gap-2">
        <button class="rounded border border-zinc-300 px-3 py-2 text-sm" @click="step = 2">← Назад</button>
        <button
          class="rounded bg-zinc-900 px-3 py-2 text-sm text-white disabled:opacity-50"
          :disabled="applyMutation.isPending.value"
          @click="applyRecommendations"
        >
          Применить
        </button>
      </div>
    </div>
  </section>
</template>
