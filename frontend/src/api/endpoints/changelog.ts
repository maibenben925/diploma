import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'
import { apiClient } from '../client'
import type { ChangelogEntry } from '../types/changelog'

type ChangelogFilters = {
  entityType: Ref<string>
  action: Ref<string>
  entityId: Ref<string>
}

export function useChangelogQuery(filters: ChangelogFilters) {
  return useQuery({
    queryKey: computed(() => [
      'changelog',
      {
        entity_type: filters.entityType.value || undefined,
        action: filters.action.value || undefined,
        entity_id: filters.entityId.value || undefined,
      },
    ]),
    queryFn: async () => {
      const { data } = await apiClient.get<ChangelogEntry[]>('/changelog', {
        params: {
          entity_type: filters.entityType.value || undefined,
          action: filters.action.value || undefined,
          entity_id: filters.entityId.value || undefined,
        },
      })
      return data
    },
  })
}

export function useRevertChangelogMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      await apiClient.post(`/admin/changelog/${id}/revert`)
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['changelog'] })
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
      await queryClient.invalidateQueries({ queryKey: ['incidents'] })
      await queryClient.invalidateQueries({ queryKey: ['bookings'] })
    },
  })
}
