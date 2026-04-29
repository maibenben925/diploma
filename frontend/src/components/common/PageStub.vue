<script setup lang="ts">
defineProps<{ title: string; subtitle?: string }>()
</script>

<template>
  <section class="rounded-md border border-zinc-200 p-4">
    <h1 class="text-xl font-semibold">{{ title }}</h1>
    <p class="mt-1 text-sm text-zinc-500">
      {{ subtitle ?? 'Раздел подготовлен по структуре ТЗ и готов к детализации.' }}
    </p>
  </section>
</template>
