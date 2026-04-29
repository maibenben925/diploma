import type { RecommendationResult } from './incident'

export type Booking = {
  id: number
  title?: string
  description?: string
  organizer?: string
  status?: 'draft' | 'confirmed' | 'cancelled'
  date?: string
  pair_numbers?: number[]
  classroom_id?: number
}

export type BookingSuggestCandidate = {
  classroom_id: number
  classroom_number: string
  building?: string
  floor?: number
  capacity?: number | null
  room_type?: string
  total_cost?: number
  reason?: string
}

export type BookingSuggestResponse = {
  candidates: BookingSuggestCandidate[]
}

export type BookingConflict = {
  pair_number: number
  start_time?: string
  end_time?: string
  lessons: Array<{ subject: string; groups?: string[]; teachers?: string[] }>
}

export type BookingConflictError = {
  error: {
    code: string
    message: string
    conflicts?: BookingConflict[]
  }
}

export type BookingDraftWithRecommendations = {
  draft_booking: { id: number; expires_at?: string }
  recommendations: RecommendationResult[]
}
