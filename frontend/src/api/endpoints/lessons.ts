import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'
import { apiClient } from '../client'
import type { RecommendationResult } from '../types/incident'

type CancelMode = 'cancel_only' | 'cancel_and_mark_for_reschedule'

export type LessonListItem = {
  id: number
  date?: string
  pair_number?: number
  classroom_number?: string
  subject?: string
  lesson_type?: string
  group_names?: string[]
  teacher_names?: string[]
  notes?: string
}

type LessonsFilters = {
  status?: Ref<string>
  teacherId?: Ref<string>
  dateFrom?: Ref<string>
  dateTo?: Ref<string>
}

export function useLessonsQuery(filters: LessonsFilters) {
  return useQuery({
    queryKey: computed(() => [
      'lessons',
      {
        status: filters.status?.value || undefined,
        teacher_id: filters.teacherId?.value || undefined,
        date_from: filters.dateFrom?.value || undefined,
        date_to: filters.dateTo?.value || undefined,
      },
    ]),
    queryFn: async () => {
      const { data } = await apiClient.get<LessonListItem[]>('/schedule/lessons', {
        params: {
          status: filters.status?.value || undefined,
          teacher_id: filters.teacherId?.value || undefined,
          date_from: filters.dateFrom?.value || undefined,
          date_to: filters.dateTo?.value || undefined,
        },
      })
      return data
    },
  })
}

export function useReschedulePendingMutation() {
  return useMutation({
    mutationFn: async ({ lessonIds }: { lessonIds: number[] }) => {
      const { data } = await apiClient.post<{ recommendations: RecommendationResult[] }>(
        '/lessons/reschedule-pending',
        { lesson_ids: lessonIds },
      )
      return data
    },
  })
}

export function useApplyRecommendationsMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      assignments,
      idempotencyKey,
    }: {
      idempotencyKey: string
      assignments: Array<{
        lesson_id: number
        classroom_id: number | null
        secondary_classroom_id: number | null
        assignment_type: RecommendationResult['assignment_type']
        swap_with_lesson_id: number | null
        swap_target_classroom_id: number | null
      }>
    }) => {
      await apiClient.post(
        '/recommendations/apply',
        { assignments, idempotency_key: idempotencyKey },
        { headers: { 'Idempotency-Key': idempotencyKey } },
      )
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
      await queryClient.invalidateQueries({ queryKey: ['lessons'] })
      await queryClient.invalidateQueries({ queryKey: ['changelog'] })
    },
  })
}

export type TeacherOption = { id: number; full_name: string }

export function useTeachersQuery(search: Ref<string>) {
  return useQuery({
    queryKey: computed(() => ['teachers', { search: search.value || undefined }]),
    queryFn: async () => {
      const { data } = await apiClient.get<TeacherOption[]>('/teachers', {
        params: { search: search.value || undefined },
      })
      return data
    },
  })
}

export function useCancelByTeacherMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: { teacher_id: number; date_from: string; date_to: string; comment?: string }) => {
      const { data } = await apiClient.post<{ cancelled_count: number }>('/lessons/cancel-by-teacher', payload)
      return data
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['lessons'] })
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
      await queryClient.invalidateQueries({ queryKey: ['changelog'] })
    },
  })
}

export function useMoveLessonMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ lessonId, classroomId }: { lessonId: number; classroomId: number }) => {
      await apiClient.post(`/lessons/${lessonId}/move`, { classroom_id: classroomId })
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
      await queryClient.invalidateQueries({ queryKey: ['changelog'] })
    },
  })
}

export function useCancelLessonMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ lessonId, mode }: { lessonId: number; mode: CancelMode }) => {
      await apiClient.post(`/lessons/${lessonId}/cancel`, { mode })
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
      await queryClient.invalidateQueries({ queryKey: ['changelog'] })
    },
  })
}

export function useRestoreLessonMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({ lessonId }: { lessonId: number }) => {
      await apiClient.post(`/lessons/${lessonId}/restore`)
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
      await queryClient.invalidateQueries({ queryKey: ['changelog'] })
    },
  })
}
