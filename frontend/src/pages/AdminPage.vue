<script setup lang="ts">
import { ref } from 'vue'
import { toast } from 'vue-sonner'
import { useImportIcalMutation, useMaterializeMutation, useAdminStatsQuery } from '../api/endpoints/admin'
import { useAuthStore } from '../stores/auth'

const groupCodes = ref('')
const importMutation = useImportIcalMutation()
const materializeMutation = useMaterializeMutation()
const statsQuery = useAdminStatsQuery()
const auth = useAuthStore()

async function importAll() {
  const result = await importMutation.mutateAsync(undefined)
  toast.success(`Импорт завершен (${Object.keys(result.imported_by_group ?? {}).length} групп)`)
}

async function importSelected() {
  const parsed = groupCodes.value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
  const result = await importMutation.mutateAsync(parsed)
  toast.success(`Импорт завершен (${Object.keys(result.imported_by_group ?? {}).length} групп)`)
}

async function materialize() {
  const result = await materializeMutation.mutateAsync()
  toast.success(`Материализация завершена (${result.created_count ?? 0} создано)`)
}

function changeToken() {
  auth.clearToken()
}
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold">Админ-панель</h1>

    <div class="space-y-3 rounded-md border border-zinc-200 p-4">
      <h2 class="text-base font-semibold">Импорт iCal</h2>
      <div class="flex gap-2">
        <button class="rounded bg-zinc-900 px-3 py-2 text-sm text-white" :disabled="importMutation.isPending.value" @click="importAll">
          Импортировать всё расписание
        </button>
      </div>
      <div class="flex gap-2">
        <input v-model="groupCodes" placeholder="Группы через запятую" class="flex-1 rounded border border-zinc-300 px-2 py-1.5 text-sm" />
        <button class="rounded border border-zinc-300 px-3 py-2 text-sm" :disabled="importMutation.isPending.value" @click="importSelected">
          Импортировать выбранные
        </button>
      </div>
      <div v-if="importMutation.data.value?.imported_by_group" class="rounded border border-zinc-200 p-2 text-sm">
        <p class="mb-1 font-medium">Результат:</p>
        <div v-for="(count, code) in importMutation.data.value.imported_by_group" :key="code">
          {{ code }}: {{ count }}
        </div>
      </div>
    </div>

    <div class="space-y-3 rounded-md border border-zinc-200 p-4">
      <h2 class="text-base font-semibold">Материализация</h2>
      <button class="rounded bg-zinc-900 px-3 py-2 text-sm text-white" :disabled="materializeMutation.isPending.value" @click="materialize">
        Запустить материализацию
      </button>
    </div>

    <div class="space-y-3 rounded-md border border-zinc-200 p-4">
      <h2 class="text-base font-semibold">Статистика</h2>
      <div v-if="statsQuery.data.value" class="grid grid-cols-2 gap-2 text-sm">
        <div class="rounded border border-zinc-200 p-2">Аудитории: {{ statsQuery.data.value.classrooms }}</div>
        <div class="rounded border border-zinc-200 p-2">Группы: {{ statsQuery.data.value.groups }}</div>
        <div class="rounded border border-zinc-200 p-2">Преподаватели: {{ statsQuery.data.value.teachers }}</div>
        <div class="rounded border border-zinc-200 p-2">Шаблоны: {{ statsQuery.data.value.lesson_templates }}</div>
        <div class="rounded border border-zinc-200 p-2">Экземпляры: {{ statsQuery.data.value.lesson_instances }}</div>
        <div class="rounded border border-zinc-200 p-2">Активные инциденты: {{ statsQuery.data.value.active_incidents }}</div>
        <div class="rounded border border-zinc-200 p-2">Брони: {{ statsQuery.data.value.bookings }}</div>
      </div>
    </div>

    <div class="space-y-3 rounded-md border border-zinc-200 p-4">
      <h2 class="text-base font-semibold">Безопасность</h2>
      <button class="rounded border border-zinc-300 px-3 py-2 text-sm" @click="changeToken">Сменить токен</button>
    </div>
  </section>
</template>
