import axios from 'axios'
import { useAuthStore } from '../stores/auth'
import { router } from '../router'

export type ApiError = {
  code: string
  message: string
}

export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1',
})

apiClient.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) {
    config.headers.Authorization = `Bearer ${auth.token}`
  }
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      const auth = useAuthStore()
      auth.clearToken()
      await router.push({ name: 'login' })
    }
    return Promise.reject(error)
  },
)
