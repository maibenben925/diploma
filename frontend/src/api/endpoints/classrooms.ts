import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'
import { apiClient } from '../client'
import type { Classroom } from '../types/classroom'

export function useClassroomsQuery(filters?: {
  building?: Ref<string>
  floor?: Ref<string>
  roomType?: Ref<string>
  needsReview?: Ref<string>
}) {
  return useQuery({
    queryKey: computed(() => [
      'classrooms',
      {
        building: filters?.building?.value || undefined,
        floor: filters?.floor?.value || undefined,
        room_type: filters?.roomType?.value || undefined,
        needs_review: filters?.needsReview?.value || undefined,
      },
    ]),
    queryFn: async () => {
      const { data } = await apiClient.get<Classroom[]>('/classrooms', {
        params: {
          building: filters?.building?.value || undefined,
          floor: filters?.floor?.value || undefined,
          room_type: filters?.roomType?.value || undefined,
          needs_review: filters?.needsReview?.value || undefined,
        },
      })
      return data
    },
  })
}

export function useCreateClassroomMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: {
      number: string
      capacity: number | null
      room_type?: string | null
      equipment?: string[]
    }) => (await apiClient.post<Classroom>('/classrooms', payload)).data,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['classrooms'] })
    },
  })
}

export function useUpdateClassroomMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      id,
      payload,
    }: {
      id: number
      payload: Partial<Pick<Classroom, 'capacity' | 'room_type' | 'equipment' | 'needs_review'>>
    }) => (await apiClient.patch<Classroom>(`/classrooms/${id}`, payload)).data,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['classrooms'] })
    },
  })
}

export function useDeleteClassroomMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      await apiClient.delete(`/classrooms/${id}`)
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['classrooms'] })
    },
  })
}
