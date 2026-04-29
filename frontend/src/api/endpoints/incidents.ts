import { useMutation, useQueryClient } from '@tanstack/vue-query'
import { apiClient } from '../client'
import type {
  IncidentCreateResponse,
  IncidentDetail,
  IncidentListItem,
  IncidentPreviewResponse,
  IncidentRecommendationsResponse,
  RecommendationResult,
} from '../types/incident'
import { useQuery } from '@tanstack/vue-query'

type PreviewPayload = {
  reason: string
  description: string
  classroom_ids: number[]
  starts_at: string
  ends_at: string
}

export function useIncidentPreviewMutation() {
  return useMutation({
    mutationFn: async (payload: PreviewPayload) => {
      const { data } = await apiClient.post<IncidentPreviewResponse>('/incidents/preview', payload)
      return data
    },
  })
}

export function useCreateIncidentMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: PreviewPayload & { lesson_ids?: number[] }) => {
      const { data } = await apiClient.post<IncidentCreateResponse>('/incidents', payload)
      return data
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['incidents'] })
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
    },
  })
}

export function useIncidentRecommendationsMutation() {
  return useMutation({
    mutationFn: async ({ incidentId }: { incidentId: number }) => {
      const { data } = await apiClient.post<IncidentRecommendationsResponse>(
        `/incidents/${incidentId}/recommendations`,
      )
      return data
    },
  })
}

export function useIncidentApplyMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      incidentId,
      assignments,
      idempotencyKey,
    }: {
      incidentId: number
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
        `/incidents/${incidentId}/apply`,
        { assignments, idempotency_key: idempotencyKey },
        { headers: { 'Idempotency-Key': idempotencyKey } },
      )
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['incidents'] })
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
      await queryClient.invalidateQueries({ queryKey: ['changelog'] })
    },
  })
}

export function useIncidentsListQuery() {
  return useQuery({
    queryKey: ['incidents', {}],
    queryFn: async () => {
      const { data } = await apiClient.get<IncidentListItem[]>('/incidents')
      return data
    },
  })
}

export function useIncidentDetailQuery(incidentId: number) {
  return useQuery({
    queryKey: ['incident', incidentId],
    queryFn: async () => {
      const { data } = await apiClient.get<IncidentDetail>(`/incidents/${incidentId}`)
      return data
    },
    enabled: Number.isFinite(incidentId) && incidentId > 0,
  })
}
