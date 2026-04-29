<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const token = ref('')
const auth = useAuthStore()
const router = useRouter()

async function submit() {
  if (!token.value.trim()) return
  auth.setToken(token.value.trim())
  await router.push('/schedule')
}
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-zinc-50 p-4">
    <form class="w-full max-w-md rounded-md border border-zinc-200 bg-white p-6" @submit.prevent="submit">
      <h1 class="text-xl font-semibold">Вход администратора</h1>
      <p class="mt-1 text-sm text-zinc-500">Введите токен для доступа к интерфейсу.</p>
      <label class="mt-4 block text-sm text-zinc-700">
        Токен
        <input
          v-model="token"
          type="password"
          class="mt-1 w-full rounded-md border border-zinc-300 px-3 py-2 outline-none focus:border-zinc-900"
        />
      </label>
      <button type="submit" class="mt-4 w-full rounded-md bg-zinc-900 px-3 py-2 text-white">
        Продолжить
      </button>
    </form>
  </div>
</template>
