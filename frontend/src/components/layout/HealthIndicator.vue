<script setup lang="ts">
import { computed } from 'vue'
import { useHealthQuery } from '../../api/endpoints/health'

const query = useHealthQuery()

const colorClass = computed(() => {
  if (query.isPending.value) return 'bg-zinc-400'
  if (query.isError.value) return 'bg-red-500'
  return 'bg-emerald-500'
})

const label = computed(() => {
  if (query.isPending.value) return 'Проверка backend...'
  if (query.isError.value) return 'Backend недоступен'
  return 'Backend online'
})
</script>

<template>
  <div class="flex items-center gap-2 text-xs text-zinc-600" :title="label">
    <span class="h-2.5 w-2.5 rounded-full" :class="colorClass" />
    <span class="hidden md:inline">{{ label }}</span>
  </div>
</template>
