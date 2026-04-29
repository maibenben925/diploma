<script setup lang="ts">
import type { ScheduleBooking } from '../../api/types/schedule'

defineProps<{ booking: ScheduleBooking }>()
</script>

<template>
  <div
    class="flex h-full cursor-pointer items-center justify-center bg-amber-200 px-1 text-[11px] text-amber-900"
  >
    <p class="truncate">🚩 {{ booking.title }}</p>
  </div>
</template>
