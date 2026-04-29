<script setup lang="ts">
import axios from 'axios'
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'
import { useChangelogQuery, useRevertChangelogMutation } from '../api/endpoints/changelog'
import type { ChangelogEntry } from '../api/types/changelog'

const route = useRoute()
const entityType = ref(String(route.query.entity_type ?? ''))
const action = ref(String(route.query.action ?? ''))
const entityId = ref(String(route.query.entity_id ?? ''))
const query = useChangelogQuery({ entityType, action, entityId })
const revertMutation = useRevertChangelogMutation()
const expandedIds = ref<number[]>([])

const actions = computed(() =>
  Array.from(new Set((query.data.value ?? []).map((item) => item.action).filter(Boolean))).sort((a, b) =>
    a.localeCompare(b, 'ru'),
  ),
)

function describe(item: ChangelogEntry) {
  const beforeClass = (item.payload_before as { classroom_id?: number } | null)?.classroom_id
  const afterClass = (item.payload_after as { classroom_id?: number } | null)?.classroom_id
  if (item.action === 'move' && beforeClass && afterClass) return `Из #${beforeClass} в #${afterClass}`
  if (item.action === 'cancel') return 'Занятие отменено'
  if (item.action === 'restore') return 'Занятие восстановлено'
  return item.comment || '—'
}

function toggleExpanded(id: number) {
  expandedIds.value = expandedIds.value.includes(id)
    ? expandedIds.value.filter((item) => item !== id)
    : [...expandedIds.value, id]
}

async function revert(id: number) {
  if (!window.confirm(`Откатить изменение #${id}?`)) return
  try {
    await revertMutation.mutateAsync(id)
    toast.success('Изменение отменено')
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 400) {
      toast.error(error.response.data?.error?.message ?? 'Откат невозможен')
      return
    }
    toast.error('Не удалось выполнить откат')
  }
}
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold">Журнал изменений</h1>

    <div class="grid grid-cols-3 gap-2 rounded-md border border-zinc-200 p-3">
      <label class="text-sm">
        Тип сущности
        <select v-model="entityType" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5">
          <option value="">все</option>
          <option value="lesson_instance">lesson_instance</option>
          <option value="incident">incident</option>
          <option value="booking">booking</option>
        </select>
      </label>
      <label class="text-sm">
        Действие
        <select v-model="action" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5">
          <option value="">все</option>
          <option v-for="item in actions" :key="item" :value="item">{{ item }}</option>
        </select>
      </label>
      <label class="text-sm">
        ID сущности
        <input v-model="entityId" type="number" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
      </label>
    </div>

    <div v-if="query.isLoading.value" class="rounded-md border border-zinc-200 p-4">Загрузка...</div>
    <div v-else-if="query.isError.value" class="rounded-md border border-red-200 bg-red-50 p-4 text-sm text-red-700">
      Ошибка загрузки журнала.
      <button class="ml-2 underline" @click="query.refetch()">Повторить</button>
    </div>
    <div v-else-if="!query.data.value?.length" class="rounded-md border border-zinc-200 p-4 text-sm text-zinc-500">
      Записи не найдены.
    </div>
    <div v-else class="overflow-auto rounded-md border border-zinc-200">
      <table class="min-w-full text-sm">
        <thead class="bg-zinc-50">
          <tr>
            <th class="p-2 text-left">Когда</th>
            <th class="p-2 text-left">Что</th>
            <th class="p-2 text-left">Сущность</th>
            <th class="p-2 text-left">Описание</th>
            <th class="p-2 text-left">Комментарий</th>
            <th class="p-2 text-left">Действия</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="item in query.data.value" :key="item.id">
            <tr class="border-t border-zinc-200">
              <td class="p-2">{{ item.created_at }}</td>
              <td class="p-2">{{ item.action }}</td>
              <td class="p-2">{{ item.entity_type }} #{{ item.entity_id }}</td>
              <td class="p-2">{{ describe(item) }}</td>
              <td class="p-2">{{ item.comment || '—' }}</td>
              <td class="p-2">
                <div class="flex gap-2">
                  <button class="underline" @click="toggleExpanded(item.id)">Подробнее</button>
                  <button class="underline text-red-700" @click="revert(item.id)">Откатить</button>
                </div>
              </td>
            </tr>
            <tr v-if="expandedIds.includes(item.id)" class="border-t border-zinc-100 bg-zinc-50">
              <td />
              <td colspan="5" class="p-2">
                <div class="grid gap-2 md:grid-cols-2">
                  <div class="rounded border border-zinc-200 bg-white p-2">
                    <p class="mb-1 text-xs font-semibold">Было</p>
                    <pre class="overflow-auto text-xs">{{ JSON.stringify(item.payload_before ?? {}, null, 2) }}</pre>
                  </div>
                  <div class="rounded border border-zinc-200 bg-white p-2">
                    <p class="mb-1 text-xs font-semibold">Стало</p>
                    <pre class="overflow-auto text-xs">{{ JSON.stringify(item.payload_after ?? {}, null, 2) }}</pre>
                  </div>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>
  </section>
</template>
