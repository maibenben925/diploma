<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useBookingDetailQuery } from '../api/endpoints/bookings'

const route = useRoute()
const bookingId = computed(() => Number(route.params.id))
const query = useBookingDetailQuery(bookingId.value)
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-center gap-2 text-sm text-zinc-500">
      <RouterLink to="/bookings" class="underline">Брони</RouterLink><span>/</span><span>#{{ bookingId }}</span>
    </div>
    <div v-if="query.isLoading.value" class="rounded-md border border-zinc-200 p-4">Загрузка...</div>
    <div v-else-if="!query.data.value" class="rounded-md border border-zinc-200 p-4 text-sm text-zinc-500">Бронь не найдена.</div>
    <div v-else class="space-y-2 rounded-md border border-zinc-200 p-4 text-sm">
      <h1 class="text-xl font-semibold">Бронь #{{ query.data.value.id }}</h1>
      <p>Название: {{ query.data.value.title ?? '—' }}</p>
      <p>Статус: {{ query.data.value.status ?? '—' }}</p>
      <p>Организатор: {{ query.data.value.organizer ?? '—' }}</p>
      <p>Дата: {{ query.data.value.date ?? '—' }}</p>
      <p>Пары: {{ query.data.value.pair_numbers?.join(', ') ?? '—' }}</p>
    </div>
  </section>
</template>
