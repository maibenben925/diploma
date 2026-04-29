<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()
const open = ref(false)
const search = ref('')

const items = [
  { label: 'Расписание', to: '/schedule' },
  { label: 'Инциденты', to: '/incidents' },
  { label: 'Создать инцидент', to: '/incidents/new' },
  { label: 'Брони', to: '/bookings' },
  { label: 'Создать бронь', to: '/bookings/new' },
  { label: 'Занятия для переноса', to: '/lessons/pending' },
  { label: 'Отмена по преподавателю', to: '/lessons/cancel-by-teacher' },
  { label: 'Журнал изменений', to: '/changelog' },
  { label: 'Аудитории', to: '/classrooms' },
  { label: 'Проверка аудиторий', to: '/classrooms/needs-review' },
  { label: 'Группы', to: '/groups' },
  { label: 'Админ-панель', to: '/admin' },
]

const filteredItems = computed(() =>
  items.filter((item) => item.label.toLowerCase().includes(search.value.trim().toLowerCase())),
)

function close() {
  open.value = false
  search.value = ''
}

async function go(to: string) {
  await router.push(to)
  close()
}

function onKeydown(event: KeyboardEvent) {
  const isShortcut = (event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k'
  if (isShortcut) {
    event.preventDefault()
    open.value = !open.value
  } else if (event.key === 'Escape' && open.value) {
    close()
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <div v-if="open" class="fixed inset-0 z-50 bg-zinc-950/30" @click.self="close">
    <div class="mx-auto mt-28 w-full max-w-xl rounded-md border border-zinc-200 bg-white p-3">
      <input
        v-model="search"
        autofocus
        placeholder="Перейти к разделу..."
        class="w-full rounded border border-zinc-300 px-3 py-2 text-sm outline-none focus:border-zinc-900"
      />
      <div class="mt-2 max-h-80 overflow-auto">
        <button
          v-for="item in filteredItems"
          :key="item.to"
          class="flex w-full items-center justify-between rounded px-2 py-2 text-left text-sm hover:bg-zinc-100"
          @click="go(item.to)"
        >
          <span>{{ item.label }}</span>
          <span class="text-xs text-zinc-500">{{ item.to }}</span>
        </button>
      </div>
    </div>
  </div>
</template>
