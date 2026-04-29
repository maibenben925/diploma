<script setup lang="ts">
import type { ScheduleIncident } from '../../api/types/schedule'

defineProps<{ incident: ScheduleIncident }>()
</script>

<template>
  <div class="flex h-full cursor-pointer items-center justify-center bg-rose-100 px-1 text-[11px] text-rose-900">
    <p class="truncate">⚠ {{ incident.description }}</p>
  </div>
</template>
