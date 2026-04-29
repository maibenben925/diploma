<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import { useCancelByTeacherMutation, useLessonsQuery, useTeachersQuery } from '../api/endpoints/lessons'

const router = useRouter()
const teacherSearch = ref('')
const selectedTeacherId = ref<string>('')
const dateFrom = ref('')
const dateTo = ref('')
const comment = ref('')
const loadedPreview = ref(false)

const teachersQuery = useTeachersQuery(teacherSearch)
const lessonsQuery = useLessonsQuery({ teacherId: selectedTeacherId, dateFrom, dateTo })
const cancelMutation = useCancelByTeacherMutation()
const previewLessons = computed(() => (loadedPreview.value ? lessonsQuery.data.value ?? [] : []))

function showLessons() {
  loadedPreview.value = true
  lessonsQuery.refetch()
}

async function cancelLessons() {
  const teacherId = Number(selectedTeacherId.value)
  if (!teacherId || !dateFrom.value || !dateTo.value) return
  if (!window.confirm(`Отменить ${previewLessons.value.length} занятий?`)) return
  const result = await cancelMutation.mutateAsync({
    teacher_id: teacherId,
    date_from: dateFrom.value,
    date_to: dateTo.value,
    comment: comment.value || undefined,
  })
  toast.success(`Отменено ${result.cancelled_count} занятий`)
  await router.push('/changelog?entity_type=lesson_instance&action=cancel')
}
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold">Отмена по преподавателю</h1>

    <div class="space-y-3 rounded-md border border-zinc-200 p-4">
      <label class="block text-sm">
        Поиск преподавателя
        <input
          v-model="teacherSearch"
          class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5"
          placeholder="Введите ФИО"
        />
      </label>

      <label class="block text-sm">
        Преподаватель
        <select v-model="selectedTeacherId" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5">
          <option value="">Выберите преподавателя</option>
          <option v-for="item in teachersQuery.data.value ?? []" :key="item.id" :value="String(item.id)">
            {{ item.full_name }}
          </option>
        </select>
      </label>

      <div class="grid grid-cols-2 gap-2">
        <label class="block text-sm">
          Период с
          <input v-model="dateFrom" type="date" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
        </label>
        <label class="block text-sm">
          Период по
          <input v-model="dateTo" type="date" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
        </label>
      </div>

      <label class="block text-sm">
        Комментарий
        <textarea v-model="comment" rows="2" class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5" />
      </label>

      <button class="rounded bg-zinc-900 px-3 py-2 text-sm text-white" @click="showLessons">Показать занятия</button>
    </div>

    <div v-if="loadedPreview" class="space-y-3 rounded-md border border-zinc-200 p-4">
      <p class="text-sm text-zinc-600">Найдено занятий: {{ previewLessons.length }}</p>
      <div class="overflow-auto border border-zinc-200">
        <table class="min-w-full text-sm">
          <thead class="bg-zinc-50">
            <tr>
              <th class="p-2 text-left">Дата</th>
              <th class="p-2 text-left">Пара</th>
              <th class="p-2 text-left">Аудитория</th>
              <th class="p-2 text-left">Дисциплина</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in previewLessons" :key="item.id" class="border-t border-zinc-200">
              <td class="p-2">{{ item.date ?? '—' }}</td>
              <td class="p-2">{{ item.pair_number ?? '—' }}</td>
              <td class="p-2">{{ item.classroom_number ?? '—' }}</td>
              <td class="p-2">{{ item.subject ?? '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <button
        class="rounded bg-red-600 px-3 py-2 text-sm text-white disabled:opacity-50"
        :disabled="cancelMutation.isPending.value || !previewLessons.length"
        @click="cancelLessons"
      >
        Отменить {{ previewLessons.length }} занятий
      </button>
    </div>
  </section>
</template>
