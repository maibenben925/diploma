<script setup lang="ts">
import { computed } from 'vue'
import type { ScheduleGridCell, ScheduleGridResponse } from '../../api/types/schedule'
import ScheduleCell from './ScheduleCell.vue'

const props = defineProps<{ data: ScheduleGridResponse }>()
const emit = defineEmits<{
  selectLesson: [lessonId: number]
  openIncident: [incidentId: number]
  openBooking: [bookingId: number]
}>()

const sortedClassrooms = computed(() =>
  [...props.data.classrooms].sort((a, b) => {
    const building = a.building.localeCompare(b.building)
    if (building !== 0) return building
    if (a.floor !== b.floor) return a.floor - b.floor
    return a.number.localeCompare(b.number, 'ru')
  }),
)

const cellMap = computed(() => {
  const map = new Map<string, ScheduleGridCell>()
  for (const cell of props.data.cells) {
    map.set(`${cell.classroom_id}-${cell.date}-${cell.pair_number}`, cell)
  }
  return map
})

function getCell(classroomId: number, date: string, pairNumber: number) {
  return cellMap.value.get(`${classroomId}-${date}-${pairNumber}`)
}
</script>

<template>
  <div class="overflow-auto rounded-md border border-zinc-200">
    <div class="sticky top-0 z-10 flex w-max bg-white">
      <div class="sticky left-0 z-20 h-[60px] w-[140px] border-b border-r border-zinc-200 bg-white p-2 text-xs">
        День / Пара
      </div>
      <div
        v-for="classroom in sortedClassrooms"
        :key="classroom.id"
        class="h-[60px] w-[140px] border-b border-r border-zinc-200 bg-white p-2 text-xs"
      >
        <p class="font-semibold">{{ classroom.number }}</p>
        <p class="text-zinc-500">эт. {{ classroom.floor }} · {{ classroom.capacity ?? '—' }} мест</p>
      </div>
    </div>

    <div v-for="slot in data.slots" :key="`${slot.date}-${slot.pair_number}`" class="flex w-max">
      <div
        class="sticky left-0 z-[5] flex h-14 w-[140px] items-center justify-between border-b border-r border-zinc-200 bg-white px-2 text-xs"
      >
        <div>
          <p class="font-medium">{{ slot.day_label }}</p>
          <p class="text-zinc-500">{{ slot.pair_number }} пара</p>
        </div>
        <p class="text-zinc-500">{{ slot.start_time }}-{{ slot.end_time }}</p>
      </div>
      <ScheduleCell
        v-for="classroom in sortedClassrooms"
        :key="`${classroom.id}-${slot.date}-${slot.pair_number}`"
        :cell="getCell(classroom.id, slot.date, slot.pair_number)"
        @select-lesson="emit('selectLesson', $event)"
        @open-incident="emit('openIncident', $event)"
        @open-booking="emit('openBooking', $event)"
      />
    </div>
  </div>
</template>
