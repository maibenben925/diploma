import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { apiClient } from '../client'
import type { AdminStats, IcalImportResult } from '../types/admin'

export function useAdminStatsQuery() {
  return useQuery({
    queryKey: ['stats'],
    queryFn: async () => (await apiClient.get<AdminStats>('/admin/stats')).data,
  })
}

export function useImportIcalMutation() {
  return useMutation({
    mutationFn: async (groupCodes?: string[]) =>
      (await apiClient.post<IcalImportResult>('/admin/import/ical', groupCodes?.length ? { group_codes: groupCodes } : {}))
        .data,
  })
}

export function useMaterializeMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async () => (await apiClient.post<{ created_count?: number }>('/admin/materialize')).data,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['stats'] })
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
    },
  })
}
