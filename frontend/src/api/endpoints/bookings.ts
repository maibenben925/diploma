import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'
import { apiClient } from '../client'
import type {
  Booking,
  BookingDraftWithRecommendations,
  BookingSuggestResponse,
} from '../types/booking'
import type { RecommendationResult } from '../types/incident'

type CreatePayload = {
  classroom_id: number
  date: string
  pair_numbers: number[]
  title: string
  description: string
  organizer: string
  expected_participants?: number | null
}

export function useBookingsListQuery(status: Ref<string>) {
  return useQuery({
    queryKey: computed(() => ['bookings', { status: status.value }]),
    queryFn: async () => {
      const { data } = await apiClient.get<Booking[]>('/bookings', {
        params: { status: status.value || undefined },
      })
      return data
    },
  })
}

export function useBookingDetailQuery(id: number) {
  return useQuery({
    queryKey: ['booking', id],
    queryFn: async () => (await apiClient.get<Booking>(`/bookings/${id}`)).data,
    enabled: id > 0,
  })
}

export function useSuggestBookingsMutation() {
  return useMutation({
    mutationFn: async (payload: {
      date: string
      pair_numbers: number[]
      expected_participants: number
      room_type?: string
    }) => (await apiClient.post<BookingSuggestResponse>('/bookings/suggest', payload)).data,
  })
}

export function useCreateBookingMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (payload: CreatePayload) => (await apiClient.post<Booking>('/bookings', payload)).data,
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['bookings'] })
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
    },
  })
}

export function useDeleteBookingMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async (id: number) => {
      await apiClient.delete(`/bookings/${id}`)
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['bookings'] })
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
    },
  })
}

export function useBookingWithRescheduleMutation() {
  return useMutation({
    mutationFn: async (payload: CreatePayload) =>
      (await apiClient.post<BookingDraftWithRecommendations>('/bookings/with-reschedule', payload)).data,
  })
}

export function useConfirmBookingDraftMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: async ({
      draftId,
      idempotencyKey,
      assignments,
    }: {
      draftId: number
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
        `/bookings/${draftId}/confirm`,
        { assignments, idempotency_key: idempotencyKey },
        { headers: { 'Idempotency-Key': idempotencyKey } },
      )
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['bookings'] })
      await queryClient.invalidateQueries({ queryKey: ['schedule', 'grid'] })
      await queryClient.invalidateQueries({ queryKey: ['changelog'] })
    },
  })
}
