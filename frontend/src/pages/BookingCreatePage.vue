<script setup lang="ts">
import axios from 'axios'
import { storeToRefs } from 'pinia'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import {
  useBookingWithRescheduleMutation,
  useConfirmBookingDraftMutation,
  useCreateBookingMutation,
  useSuggestBookingsMutation,
} from '../api/endpoints/bookings'
import { useClassroomsQuery } from '../api/endpoints/classrooms'
import type { BookingConflictError } from '../api/types/booking'
import RecommendationsTable from '../components/recommendations/RecommendationsTable.vue'
import { useBookingWizardStore } from '../stores/bookingWizard'

const router = useRouter()
const wizard = useBookingWizardStore()
const { scenario, idempotencyKey, draftId, selectedCandidate } = storeToRefs(wizard)
const classroomsQuery = useClassroomsQuery()
const suggestMutation = useSuggestBookingsMutation()
const createMutation = useCreateBookingMutation()
const withRescheduleMutation = useBookingWithRescheduleMutation()
const confirmDraftMutation = useConfirmBookingDraftMutation()

const date = ref('')
const pairNumbersText = ref('1')
const expectedParticipants = ref<number>(30)
const roomType = ref('')
const classroomId = ref<number | null>(null)
const title = ref('')
const description = ref('')
const organizer = ref('')
const conflictMessage = ref('')
const conflictPairs = ref<string[]>([])
const step = ref<'form' | 'suggest-results' | 'finalize' | 'reschedule'>('form')
const selectedRecommendationLessonIds = ref<number[]>([])

const recommendations = computed(() => withRescheduleMutation.data.value?.recommendations ?? [])
const pairNumbers = computed(() =>
  pairNumbersText.value
    .split(',')
    .map((item) => Number(item.trim()))
    .filter((n) => Number.isFinite(n) && n >= 1 && n <= 7),
)

function selectCandidate(index: number) {
  const candidate = suggestMutation.data.value?.candidates[index]
  if (!candidate) return
  selectedCandidate.value = candidate
  classroomId.value = candidate.classroom_id
  step.value = 'finalize'
}

async function suggest() {
  await suggestMutation.mutateAsync({
    date: date.value,
    pair_numbers: pairNumbers.value,
    expected_participants: expectedParticipants.value,
    room_type: roomType.value || undefined,
  })
  step.value = 'suggest-results'
}

function toFixedScenario() {
  scenario.value = 'fixed'
  step.value = 'form'
}

function toSuggestScenario() {
  scenario.value = 'suggest'
  step.value = 'form'
}

async function createBooking() {
  if (!classroomId.value) return
  conflictMessage.value = ''
  conflictPairs.value = []
  try {
    const booking = await createMutation.mutateAsync({
      classroom_id: classroomId.value,
      date: date.value,
      pair_numbers: pairNumbers.value,
      title: title.value,
      description: description.value,
      organizer: organizer.value,
      expected_participants: expectedParticipants.value,
    })
    toast.success('Бронь создана')
    await router.push(`/bookings/${booking.id}`)
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 409) {
      const payload = error.response.data as BookingConflictError
      conflictMessage.value = payload?.error?.message || 'Аудитория занята в указанных слотах'
      conflictPairs.value = (payload?.error?.conflicts ?? []).map((item) => `Пара ${item.pair_number}`)
      return
    }
    toast.error('Не удалось создать бронь')
  }
}

async function createWithReschedule() {
  if (!classroomId.value) return
  const draft = await withRescheduleMutation.mutateAsync({
    classroom_id: classroomId.value,
    date: date.value,
    pair_numbers: pairNumbers.value,
    title: title.value,
    description: description.value,
    organizer: organizer.value,
    expected_participants: expectedParticipants.value,
  })
  draftId.value = draft.draft_booking.id
  selectedRecommendationLessonIds.value = draft.recommendations
    .filter((item) => item.assignment_type !== 'none')
    .map((item) => item.lesson_id)
  step.value = 'reschedule'
}

function toggleRecommendation(lessonId: number) {
  selectedRecommendationLessonIds.value = selectedRecommendationLessonIds.value.includes(lessonId)
    ? selectedRecommendationLessonIds.value.filter((item) => item !== lessonId)
    : [...selectedRecommendationLessonIds.value, lessonId]
}

async function confirmDraft() {
  if (!draftId.value) return
  const selected = recommendations.value.filter((item) => selectedRecommendationLessonIds.value.includes(item.lesson_id))
  await confirmDraftMutation.mutateAsync({
    draftId: draftId.value,
    idempotencyKey: idempotencyKey.value,
    assignments: selected.map((item) => ({
      lesson_id: item.lesson_id,
      classroom_id: item.classroom_id ?? null,
      secondary_classroom_id: item.secondary_classroom_id ?? null,
      assignment_type: item.assignment_type,
      swap_with_lesson_id: item.swap_with_lesson_id ?? null,
      swap_target_classroom_id: item.swap_target_classroom_id ?? null,
    })),
  })
  toast.success('Бронь подтверждена, занятия перенесены')
  await router.push('/bookings')
}
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold">Создание брони</h1>
    <div class="flex gap-2">
      <button
        class="rounded border px-3 py-1.5 text-sm"
        :class="scenario === 'suggest' ? 'border-zinc-900 bg-zinc-900 text-white' : 'border-zinc-300'"
        @click="toSuggestScenario"
      >
        Я не выбрал аудиторию
      </button>
      <button
        class="rounded border px-3 py-1.5 text-sm"
        :class="scenario === 'fixed' ? 'border-zinc-900 bg-zinc-900 text-white' : 'border-zinc-300'"
        @click="toFixedScenario"
      >
        Я знаю аудиторию
      </button>
    </div>

    <div v-if="step === 'form'" class="space-y-3 rounded-md border border-zinc-200 p-4">
      <div class="grid grid-cols-2 gap-2">
        <label class="text-sm">
          Дата
          <input v-model="date" type="date" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
        </label>
        <label class="text-sm">
          Пары (через запятую)
          <input v-model="pairNumbersText" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
        </label>
      </div>

      <label class="text-sm">
        Ожидаемое число участников
        <input v-model.number="expectedParticipants" type="number" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
      </label>

      <label v-if="scenario === 'suggest'" class="text-sm">
        Тип аудитории (необязательно)
        <select v-model="roomType" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5">
          <option value="">любая</option>
          <option value="lecture">lecture</option>
          <option value="practice">practice</option>
          <option value="laboratory">laboratory</option>
        </select>
      </label>

      <label v-if="scenario === 'fixed'" class="text-sm">
        Аудитория
        <select v-model="classroomId" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5">
          <option :value="null">Выберите аудиторию</option>
          <option v-for="item in classroomsQuery.data.value ?? []" :key="item.id" :value="item.id">
            {{ item.number }} · {{ item.building }}, эт. {{ item.floor }}
          </option>
        </select>
      </label>

      <label class="text-sm">Название<input v-model="title" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" /></label>
      <label class="text-sm">Описание<textarea v-model="description" rows="2" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" /></label>
      <label class="text-sm">Организатор<input v-model="organizer" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" /></label>

      <button
        v-if="scenario === 'suggest'"
        class="rounded bg-zinc-900 px-3 py-2 text-sm text-white"
        @click="suggest"
      >
        Подобрать аудитории
      </button>
      <button
        v-else
        class="rounded bg-zinc-900 px-3 py-2 text-sm text-white"
        @click="createBooking"
      >
        Создать бронь
      </button>
    </div>

    <div v-else-if="step === 'suggest-results'" class="space-y-3 rounded-md border border-zinc-200 p-4">
      <h2 class="text-base font-semibold">Результаты подбора</h2>
      <table class="min-w-full text-sm">
        <thead class="bg-zinc-50">
          <tr>
            <th class="p-2 text-left">№</th><th class="p-2 text-left">Аудитория</th><th class="p-2 text-left">Вместимость</th><th class="p-2 text-left">Стоимость</th><th class="p-2 text-left">Действие</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(item, idx) in suggestMutation.data.value?.candidates ?? []" :key="item.classroom_id" class="border-t border-zinc-200">
            <td class="p-2">{{ idx + 1 }}</td>
            <td class="p-2">{{ item.classroom_number }}</td>
            <td class="p-2">{{ item.capacity ?? '—' }}</td>
            <td class="p-2">{{ item.total_cost ?? '—' }}</td>
            <td class="p-2"><button class="underline" @click="selectCandidate(idx)">Выбрать</button></td>
          </tr>
        </tbody>
      </table>
    </div>

    <div v-else-if="step === 'finalize'" class="space-y-3 rounded-md border border-zinc-200 p-4">
      <p class="text-sm text-zinc-600">Выбрана аудитория: {{ selectedCandidate?.classroom_number }}</p>
      <button class="rounded bg-zinc-900 px-3 py-2 text-sm text-white" @click="createBooking">Создать бронь</button>
    </div>

    <div v-else class="space-y-3 rounded-md border border-zinc-200 p-4">
      <h2 class="text-base font-semibold">Бронь черновик: #{{ draftId }}</h2>
      <RecommendationsTable
        :items="recommendations"
        :selected-lesson-ids="selectedRecommendationLessonIds"
        @toggle="toggleRecommendation"
        @select-all="selectedRecommendationLessonIds = recommendations.filter((i) => i.assignment_type !== 'none').map((i) => i.lesson_id)"
        @clear-all="selectedRecommendationLessonIds = []"
      />
      <button class="rounded bg-zinc-900 px-3 py-2 text-sm text-white" @click="confirmDraft">Подтвердить бронь</button>
    </div>

    <div v-if="conflictMessage" class="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">
      <p>{{ conflictMessage }}</p>
      <p v-if="conflictPairs.length" class="mt-1">Конфликтные слоты: {{ conflictPairs.join(', ') }}</p>
      <div class="mt-2 flex gap-2">
        <button class="rounded border border-zinc-300 bg-white px-2 py-1 text-xs" @click="toSuggestScenario">
          Выбрать другую аудиторию
        </button>
        <button class="rounded border border-zinc-300 bg-white px-2 py-1 text-xs" @click="createWithReschedule">
          Перенести занятия и забронировать
        </button>
      </div>
    </div>
  </section>
</template>
