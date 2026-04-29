<script setup lang="ts">
import { ref } from 'vue'
import { toast } from 'vue-sonner'
import { useClassroomsQuery, useUpdateClassroomMutation } from '../api/endpoints/classrooms'

const needsReview = ref('true')
const query = useClassroomsQuery({ needsReview })
const updateMutation = useUpdateClassroomMutation()

async function save(id: number, capacity: string, roomType: string) {
  await updateMutation.mutateAsync({
    id,
    payload: {
      capacity: Number(capacity) || null,
      room_type: roomType || null,
      needs_review: false,
    },
  })
  toast.success('Аудитория обновлена')
}
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold">Аудитории, требующие проверки</h1>
    <p class="text-sm text-zinc-500">Дозаполните вместимость и тип — после сохранения флаг needs_review будет снят.</p>

    <div class="overflow-auto rounded-md border border-zinc-200">
      <table class="min-w-full text-sm">
        <thead class="bg-zinc-50">
          <tr><th class="p-2 text-left">Номер</th><th class="p-2 text-left">Корпус</th><th class="p-2 text-left">Этаж</th><th class="p-2 text-left">Вместимость</th><th class="p-2 text-left">Тип</th><th class="p-2 text-left">Действие</th></tr>
        </thead>
        <tbody>
          <tr v-for="item in query.data.value ?? []" :key="item.id" class="border-t border-zinc-200">
            <td class="p-2">{{ item.number }}</td>
            <td class="p-2">{{ item.building }}</td>
            <td class="p-2">{{ item.floor }}</td>
            <td class="p-2"><input :value="item.capacity ?? ''" class="w-24 rounded border border-zinc-300 px-1 py-0.5" /></td>
            <td class="p-2"><input :value="item.room_type ?? ''" class="w-28 rounded border border-zinc-300 px-1 py-0.5" /></td>
            <td class="p-2">
              <button
                class="rounded border border-zinc-300 px-2 py-1 text-xs"
                @click="save(item.id, (($event.target as HTMLElement).closest('tr')?.querySelectorAll('input')[0] as HTMLInputElement).value, (($event.target as HTMLElement).closest('tr')?.querySelectorAll('input')[1] as HTMLInputElement).value)"
              >
                Сохранить
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
