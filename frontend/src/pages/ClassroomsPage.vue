<script setup lang="ts">
import axios from 'axios'
import { ref } from 'vue'
import { toast } from 'vue-sonner'
import {
  useClassroomsQuery,
  useCreateClassroomMutation,
  useDeleteClassroomMutation,
  useUpdateClassroomMutation,
} from '../api/endpoints/classrooms'

const building = ref('')
const floor = ref('')
const roomType = ref('')
const needsReview = ref('')
const query = useClassroomsQuery({ building, floor, roomType, needsReview })
const createMutation = useCreateClassroomMutation()
const updateMutation = useUpdateClassroomMutation()
const deleteMutation = useDeleteClassroomMutation()

const createOpen = ref(false)
const number = ref('')
const capacity = ref<number | null>(null)
const newRoomType = ref('')
const equipment = ref('')

async function createClassroom() {
  await createMutation.mutateAsync({
    number: number.value,
    capacity: capacity.value,
    room_type: newRoomType.value || null,
    equipment: equipment.value
      .split(',')
      .map((item) => item.trim())
      .filter(Boolean),
  })
  toast.success('Аудитория создана')
  createOpen.value = false
}

async function save(itemId: number, nextCapacity: string, nextRoomType: string) {
  await updateMutation.mutateAsync({
    id: itemId,
    payload: { capacity: Number(nextCapacity) || null, room_type: nextRoomType || null },
  })
  toast.success('Аудитория обновлена')
}

async function remove(itemId: number) {
  if (!window.confirm('Удалить аудиторию?')) return
  try {
    await deleteMutation.mutateAsync(itemId)
    toast.success('Аудитория удалена')
  } catch (error) {
    if (axios.isAxiosError(error) && error.response?.status === 409) {
      toast.error('Аудитория связана с занятиями или бронями')
      return
    }
    toast.error('Не удалось удалить аудиторию')
  }
}
</script>

<template>
  <section class="space-y-4">
    <div class="flex items-center justify-between">
      <h1 class="text-xl font-semibold">Аудитории</h1>
      <button class="rounded bg-zinc-900 px-3 py-2 text-sm text-white" @click="createOpen = !createOpen">
        Создать
      </button>
    </div>

    <div class="grid grid-cols-4 gap-2 rounded-md border border-zinc-200 p-3">
      <input v-model="building" placeholder="Корпус" class="rounded border border-zinc-300 px-2 py-1.5 text-sm" />
      <input v-model="floor" placeholder="Этаж" class="rounded border border-zinc-300 px-2 py-1.5 text-sm" />
      <input v-model="roomType" placeholder="Тип" class="rounded border border-zinc-300 px-2 py-1.5 text-sm" />
      <select v-model="needsReview" class="rounded border border-zinc-300 px-2 py-1.5 text-sm">
        <option value="">needs_review: все</option>
        <option value="true">true</option>
        <option value="false">false</option>
      </select>
    </div>

    <div v-if="createOpen" class="grid grid-cols-4 gap-2 rounded-md border border-zinc-200 p-3">
      <input v-model="number" placeholder="Номер" class="rounded border border-zinc-300 px-2 py-1.5 text-sm" />
      <input v-model.number="capacity" type="number" placeholder="Вместимость" class="rounded border border-zinc-300 px-2 py-1.5 text-sm" />
      <input v-model="newRoomType" placeholder="Тип" class="rounded border border-zinc-300 px-2 py-1.5 text-sm" />
      <input v-model="equipment" placeholder="equipment, через запятую" class="rounded border border-zinc-300 px-2 py-1.5 text-sm" />
      <button class="col-span-4 rounded bg-zinc-900 px-3 py-2 text-sm text-white" @click="createClassroom">Сохранить</button>
    </div>

    <div class="overflow-auto rounded-md border border-zinc-200">
      <table class="min-w-full text-sm">
        <thead class="bg-zinc-50">
          <tr>
            <th class="p-2 text-left">Номер</th><th class="p-2 text-left">Корпус</th><th class="p-2 text-left">Этаж</th><th class="p-2 text-left">Вместимость</th><th class="p-2 text-left">Тип</th><th class="p-2 text-left">Equipment</th><th class="p-2 text-left">needs_review</th><th class="p-2 text-left">Действия</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in query.data.value ?? []" :key="item.id" class="border-t border-zinc-200">
            <td class="p-2">{{ item.number }}</td>
            <td class="p-2">{{ item.building }}</td>
            <td class="p-2">{{ item.floor }}</td>
            <td class="p-2">
              <input :value="item.capacity ?? ''" class="w-20 rounded border border-zinc-300 px-1 py-0.5" @change="save(item.id, ($event.target as HTMLInputElement).value, item.room_type ?? '')" />
            </td>
            <td class="p-2">
              <input :value="item.room_type ?? ''" class="w-28 rounded border border-zinc-300 px-1 py-0.5" @change="save(item.id, String(item.capacity ?? ''), ($event.target as HTMLInputElement).value)" />
            </td>
            <td class="p-2">{{ item.equipment?.join(', ') ?? '—' }}</td>
            <td class="p-2">{{ item.needs_review ? 'true' : 'false' }}</td>
            <td class="p-2"><button class="underline text-red-700" @click="remove(item.id)">Удалить</button></td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
