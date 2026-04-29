import { defineStore } from 'pinia'
import { ref } from 'vue'

const STORAGE_KEY = 'admin_token'

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem(STORAGE_KEY))

  function setToken(value: string) {
    token.value = value
    localStorage.setItem(STORAGE_KEY, value)
  }

  function clearToken() {
    token.value = null
    localStorage.removeItem(STORAGE_KEY)
  }

  return { token, setToken, clearToken }
})
