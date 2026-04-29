import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { apiClient } from '../client'
import type { Group } from '../types/group'

export function useGroupsQuery() {
  return useQuery({
    queryKey: ['groups'],
    queryFn: async () => (await apiClient.get<Group[]>('/groups')).data,
  })
}

export function useUpdateGroupMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, student_count }: { id: number; student_count: number | null }) =>
      (await apiClient.patch<Group>(`/groups/${id}`, { student_count })).data,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['groups'] })
    },
  })
}
