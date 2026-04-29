<script setup lang="ts">
import { ref } from 'vue'
import { useBookingsListQuery, useDeleteBookingMutation } from '../api/endpoints/bookings'

const status = ref('')
const query = useBookingsListQuery(status)
const removeMutation = useDeleteBookingMutation()

async function remove(id: number) {
  if (!window.confirm('Удалить бронь?')) return
  await removeMutation.mutateAsync(id)
}
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-center justify-between">
      <h1 class="text-xl font-semibold">Брони</h1>
      <RouterLink to="/bookings/new" class="rounded bg-zinc-900 px-3 py-2 text-sm text-white">Создать бронь</RouterLink>
    </div>
    <select v-model="status" class="rounded border border-zinc-300 px-2 py-1.5 text-sm">
      <option value="">все</option><option value="draft">draft</option><option value="confirmed">confirmed</option><option value="cancelled">cancelled</option>
    </select>
    <div v-if="query.isLoading.value" class="rounded-md border border-zinc-200 p-4">Загрузка...</div>
    <div v-else-if="!query.data.value?.length" class="rounded-md border border-zinc-200 p-4 text-sm text-zinc-500">Список пуст.</div>
    <table v-else class="min-w-full text-sm">
      <thead class="bg-zinc-50"><tr><th class="p-2 text-left">ID</th><th class="p-2 text-left">Название</th><th class="p-2 text-left">Статус</th><th class="p-2 text-left">Дата</th><th class="p-2 text-left">Действия</th></tr></thead>
      <tbody>
        <tr v-for="item in query.data.value" :key="item.id" class="border-t border-zinc-200">
          <td class="p-2">#{{ item.id }}</td><td class="p-2">{{ item.title ?? '—' }}</td><td class="p-2">{{ item.status ?? '—' }}</td><td class="p-2">{{ item.date ?? '—' }}</td>
          <td class="p-2 flex gap-2"><RouterLink :to="`/bookings/${item.id}`" class="underline">Открыть</RouterLink><button class="underline text-red-700" @click="remove(item.id)">Удалить</button></td>
        </tr>
      </tbody>
    </table>
  </section>
</template>
