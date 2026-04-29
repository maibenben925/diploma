<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useIncidentDetailQuery } from '../api/endpoints/incidents'

const route = useRoute()
const router = useRouter()
const incidentId = computed(() => Number(route.params.id))
const query = useIncidentDetailQuery(incidentId.value)
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-center gap-2 text-sm text-zinc-500">
      <RouterLink to="/incidents" class="underline">Инциденты</RouterLink>
      <span>/</span>
      <span>#{{ incidentId }}</span>
    </div>

    <div v-if="query.isLoading.value" class="rounded-md border border-zinc-200 p-4">
      <div class="h-6 w-full animate-pulse rounded bg-zinc-100" />
    </div>
    <div v-else-if="query.isError.value" class="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      Ошибка загрузки инцидента.
      <button class="ml-2 underline" @click="query.refetch()">Повторить</button>
    </div>
    <div v-else-if="!query.data.value" class="rounded-md border border-zinc-200 p-4 text-sm text-zinc-500">
      Инцидент не найден.
    </div>
    <div v-else class="space-y-3 rounded-md border border-zinc-200 p-4">
      <h1 class="text-xl font-semibold">Инцидент #{{ query.data.value.id }}</h1>
      <p class="text-sm">Причина: {{ query.data.value.reason ?? '—' }}</p>
      <p class="text-sm">Статус: {{ query.data.value.status ?? '—' }}</p>
      <p class="text-sm">Описание: {{ query.data.value.description ?? '—' }}</p>
      <p class="text-sm">Период: {{ query.data.value.starts_at ?? '—' }} - {{ query.data.value.ends_at ?? '—' }}</p>
      <p class="text-sm">Пострадавшие занятия: {{ query.data.value.affected_lesson_ids?.length ?? 0 }}</p>

      <div class="flex gap-2">
        <button class="rounded border border-zinc-300 px-3 py-2 text-sm" @click="router.push('/schedule')">
          Открыть расписание
        </button>
        <button class="rounded border border-zinc-300 px-3 py-2 text-sm" @click="router.push('/changelog')">
          Открыть журнал
        </button>
      </div>
    </div>
  </section>
</template>
