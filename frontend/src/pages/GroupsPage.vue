<script setup lang="ts">
import { toast } from 'vue-sonner'
import { useGroupsQuery, useUpdateGroupMutation } from '../api/endpoints/groups'

const query = useGroupsQuery()
const updateMutation = useUpdateGroupMutation()

async function save(id: number, value: string) {
  await updateMutation.mutateAsync({ id, student_count: Number(value) || null })
  toast.success('Группа обновлена')
}
</script>

<template>
  <section class="space-y-4">
    <h1 class="text-xl font-semibold">Группы</h1>
    <div class="overflow-auto rounded-md border border-zinc-200">
      <table class="min-w-full text-sm">
        <thead class="bg-zinc-50"><tr><th class="p-2 text-left">Код</th><th class="p-2 text-left">Число студентов</th></tr></thead>
        <tbody>
          <tr v-for="item in query.data.value ?? []" :key="item.id" class="border-t border-zinc-200">
            <td class="p-2">{{ item.code }}</td>
            <td class="p-2">
              <input
                :value="item.student_count ?? ''"
                class="w-24 rounded border border-zinc-300 px-1 py-0.5"
                @change="save(item.id, ($event.target as HTMLInputElement).value)"
              />
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
