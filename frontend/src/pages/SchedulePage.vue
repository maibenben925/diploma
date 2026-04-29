<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useScheduleGridQuery } from '../api/endpoints/schedule'
import LessonSheet from '../components/schedule/LessonSheet.vue'
import ScheduleGrid from '../components/schedule/ScheduleGrid.vue'
import { useScheduleFiltersStore } from '../stores/scheduleFilters'

const filters = useScheduleFiltersStore()
const router = useRouter()
const { dateFrom, dateTo, building } = storeToRefs(filters)
const query = useScheduleGridQuery({ dateFrom, dateTo, building })
const selectedLessonId = ref<number | null>(null)
const sheetOpen = ref(false)

const buildingTabs = computed(() => {
  const set = new Set<string>()
  for (const classroom of query.data.value?.classrooms ?? []) {
    if (classroom.building) set.add(classroom.building)
  }
  return ['all', ...Array.from(set).sort((a, b) => a.localeCompare(b, 'ru'))]
})

const selectedCell = computed(() => {
  if (!selectedLessonId.value) return null
  for (const cell of query.data.value?.cells ?? []) {
    if (cell.lesson?.id === selectedLessonId.value) return cell
  }
  return null
})

const selectedSlot = computed(() => {
  if (!selectedCell.value) return null
  return (
    query.data.value?.slots.find(
      (slot) => slot.date === selectedCell.value?.date && slot.pair_number === selectedCell.value?.pair_number,
    ) ?? null
  )
})

const selectedClassroom = computed(() => {
  if (!selectedCell.value) return null
  return query.data.value?.classrooms.find((item) => item.id === selectedCell.value?.classroom_id) ?? null
})

function onSelectLesson(lessonId: number) {
  selectedLessonId.value = lessonId
  sheetOpen.value = true
}
</script>

<template>
  <section class="space-y-4">
    <div class="sticky top-12 z-10 space-y-3 rounded-md border border-zinc-200 bg-white p-3">
      <div class="flex items-center justify-between">
        <div class="flex items-center gap-2">
          <button class="rounded border border-zinc-300 px-2 py-1 text-sm" @click="filters.prevWeek">←</button>
          <button class="rounded border border-zinc-300 px-2 py-1 text-sm" @click="filters.resetWeek">
            Эта неделя
          </button>
          <button class="rounded border border-zinc-300 px-2 py-1 text-sm" @click="filters.nextWeek">→</button>
        </div>
        <div class="text-sm text-zinc-600">{{ filters.dateFrom }} - {{ filters.dateTo }}</div>
      </div>
      <div class="flex items-center gap-2">
        <button
          v-for="item in buildingTabs"
          :key="item"
          class="rounded border px-2 py-1 text-sm capitalize"
          :class="
            filters.building === item
              ? 'border-zinc-900 bg-zinc-900 text-white'
              : 'border-zinc-300 bg-white text-zinc-700'
          "
          @click="filters.building = item"
        >
          {{ item }}
        </button>
      </div>
    </div>

    <div v-if="query.isLoading.value" class="rounded-md border border-zinc-200 p-4">
      <div class="space-y-2">
        <div class="h-6 w-1/3 animate-pulse rounded bg-zinc-100" />
        <div class="h-6 w-full animate-pulse rounded bg-zinc-100" />
        <div class="h-6 w-full animate-pulse rounded bg-zinc-100" />
      </div>
    </div>

    <div v-else-if="query.isError.value" class="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      Ошибка загрузки расписания.
      <button class="ml-2 underline" @click="query.refetch()">Повторить</button>
    </div>

    <div
      v-else-if="!query.data.value?.slots?.length || !query.data.value?.classrooms?.length"
      class="rounded-md border border-zinc-200 p-4 text-sm text-zinc-600"
    >
      Нет данных для выбранного периода.
    </div>

    <ScheduleGrid
      v-else
      :data="query.data.value"
      @select-lesson="onSelectLesson"
      @open-incident="router.push(`/incidents/${$event}`)"
      @open-booking="router.push(`/bookings/${$event}`)"
    />

    <LessonSheet
      :open="sheetOpen"
      :cell="selectedCell"
      :slot="selectedSlot"
      :classroom="selectedClassroom"
      :classrooms="query.data.value?.classrooms ?? []"
      @close="sheetOpen = false"
    />
  </section>
</template>
