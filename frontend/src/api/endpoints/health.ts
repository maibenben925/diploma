import { useQuery } from '@tanstack/vue-query'
import axios from 'axios'

const healthUrl = import.meta.env.VITE_HEALTHCHECK_URL ?? 'http://localhost:8000/health'

export function useHealthQuery() {
  return useQuery({
    queryKey: ['health'],
    queryFn: async () => {
      await axios.get(healthUrl)
      return true
    },
    retry: 0,
    refetchInterval: 30_000,
  })
}
