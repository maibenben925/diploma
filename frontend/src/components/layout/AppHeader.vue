<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { useAuthStore } from '../../stores/auth'
import HealthIndicator from './HealthIndicator.vue'

const route = useRoute()
const auth = useAuthStore()

const navItems = [
  { to: '/schedule', label: 'Расписание' },
  { to: '/incidents', label: 'Инциденты' },
  { to: '/bookings', label: 'Брони' },
  { to: '/changelog', label: 'Журнал' },
  { to: '/classrooms', label: 'Аудитории' },
  { to: '/groups', label: 'Группы' },
  { to: '/admin', label: 'Админ' },
]

const isActive = computed(() => (path: string) => route.path.startsWith(path))

function logout() {
  auth.clearToken()
}
</script>

<template>
  <header class="sticky top-0 z-20 border-b border-zinc-200 bg-white">
    <div class="mx-auto flex h-12 max-w-[1600px] items-center justify-between px-4">
      <div class="text-sm font-semibold text-zinc-900">AUDITORIUM OPS</div>
      <nav class="flex items-center gap-4 text-sm">
        <RouterLink
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="border-b-2 border-transparent py-3 text-zinc-600 transition hover:text-zinc-900"
          :class="{ 'border-zinc-900 text-zinc-900': isActive(item.to) }"
        >
          {{ item.label }}
        </RouterLink>
      </nav>
      <div class="flex items-center gap-3">
        <HealthIndicator />
        <button class="rounded border border-zinc-300 px-2 py-1 text-xs text-zinc-600">Ctrl+K</button>
        <button class="text-sm text-zinc-600 hover:text-zinc-900" @click="logout">Выход</button>
      </div>
    </div>
  </header>
</template>
