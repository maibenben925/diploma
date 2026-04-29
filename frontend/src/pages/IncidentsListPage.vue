<script setup lang="ts">
import { useIncidentsListQuery } from '../api/endpoints/incidents'

const query = useIncidentsListQuery()
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-center justify-between">
      <h1 class="text-xl font-semibold">Инциденты</h1>
      <RouterLink to="/incidents/new" class="rounded bg-zinc-900 px-3 py-2 text-sm text-white">
        Создать инцидент
      </RouterLink>
    </div>

    <div v-if="query.isLoading.value" class="rounded-md border border-zinc-200 p-4">
      <div class="h-6 w-full animate-pulse rounded bg-zinc-100" />
    </div>
    <div v-else-if="query.isError.value" class="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      Ошибка загрузки инцидентов.
      <button class="ml-2 underline" @click="query.refetch()">Повторить</button>
    </div>
    <div v-else-if="!(query.data.value?.length)" class="rounded-md border border-zinc-200 p-4 text-sm text-zinc-500">
      Список инцидентов пуст.
    </div>
    <div v-else class="overflow-auto rounded-md border border-zinc-200">
      <table class="min-w-full text-sm">
        <thead class="bg-zinc-50">
          <tr>
            <th class="p-2 text-left">ID</th>
            <th class="p-2 text-left">Причина</th>
            <th class="p-2 text-left">Статус</th>
            <th class="p-2 text-left">Период</th>
            <th class="p-2 text-left">Действия</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in query.data.value" :key="item.id" class="border-t border-zinc-200">
            <td class="p-2">#{{ item.id }}</td>
            <td class="p-2">{{ item.reason ?? '—' }}</td>
            <td class="p-2">{{ item.status ?? '—' }}</td>
            <td class="p-2">{{ item.starts_at ?? '—' }} - {{ item.ends_at ?? '—' }}</td>
            <td class="p-2">
              <RouterLink :to="`/incidents/${item.id}`" class="underline">Открыть</RouterLink>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
