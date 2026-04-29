export type IncidentPreviewLesson = {
  lesson_id: number
  date: string
  pair_number: number
  classroom_number: string
  subject: string
  groups: string[]
  teachers: string[]
  lesson_type: string
}

export type IncidentPreviewResponse = {
  total_lessons: number
  total_classrooms: number
  lessons: IncidentPreviewLesson[]
}

export type IncidentCreateResponse = {
  incident_id: number
  affected_lesson_ids: number[]
}

export type RecommendationAlternative = {
  classroom_id: number
  classroom_number: string
  total_cost: number
  short_reason?: string
}

export type RecommendationResult = {
  lesson_id: number
  date?: string
  pair_number?: number
  subject?: string
  source_classroom?: string
  assignment_type: 'direct' | 'split' | 'swap' | 'none'
  classroom_id?: number | null
  classroom_number?: string | null
  secondary_classroom_id?: number | null
  secondary_classroom_number?: string | null
  swap_with_lesson_id?: number | null
  swap_target_classroom_id?: number | null
  total_cost?: number
  breakdown?: Array<{ label: string; value: number }>
  alternatives?: RecommendationAlternative[]
}

export type IncidentRecommendationsResponse = {
  recommendations: RecommendationResult[]
}

export type IncidentListItem = {
  id: number
  reason?: string
  description?: string
  status?: string
  starts_at?: string
  ends_at?: string
  created_at?: string
}

export type IncidentDetail = {
  id: number
  reason?: string
  description?: string
  status?: string
  starts_at?: string
  ends_at?: string
  classroom_ids?: number[]
  affected_lesson_ids?: number[]
}
