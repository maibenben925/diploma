<script setup lang="ts">
import type { ScheduleGridCell } from '../../api/types/schedule'
import BookingMark from './BookingMark.vue'
import IncidentMark from './IncidentMark.vue'
import LessonCard from './LessonCard.vue'

defineProps<{ cell: ScheduleGridCell | undefined }>()
const emit = defineEmits<{
  selectLesson: [lessonId: number]
  openIncident: [incidentId: number]
  openBooking: [bookingId: number]
}>()
</script>

<template>
  <div class="h-14 w-[140px] border-b border-r border-zinc-200 bg-white hover:bg-zinc-50">
    <LessonCard v-if="cell?.lesson" :lesson="cell.lesson" @click="emit('selectLesson', cell.lesson.id)" />
    <IncidentMark
      v-else-if="cell?.incident"
      :incident="cell.incident"
      @click="emit('openIncident', cell.incident.id)"
    />
    <BookingMark v-else-if="cell?.booking" :booking="cell.booking" @click="emit('openBooking', cell.booking.id)" />
    <div v-else class="flex h-full items-start justify-end px-1 py-0.5 text-zinc-300">+</div>
  </div>
</template>
