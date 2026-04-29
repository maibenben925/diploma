export type LessonType = 'lecture' | 'practice' | 'laboratory'
export type LessonStatus = 'scheduled' | 'moved' | 'cancelled' | 'awaiting_reschedule'

export type ScheduleClassroom = {
  id: number
  number: string
  building: string
  floor: number
  capacity: number | null
}

export type ScheduleSlot = {
  date: string
  day_label: string
  pair_number: number
  start_time: string
  end_time: string
}

export type ScheduleLesson = {
  id: number
  subject: string
  lesson_type: LessonType
  status: LessonStatus
  group_names: string[]
  teacher_names: string[]
  has_conflict?: boolean
}

export type ScheduleIncident = {
  id: number
  reason: 'repair' | 'emergency' | 'event' | 'other'
  description: string
}

export type ScheduleBooking = {
  id: number
  title: string
}

export type ScheduleGridCell = {
  classroom_id: number
  date: string
  pair_number: number
  lesson: ScheduleLesson | null
  incident: ScheduleIncident | null
  booking: ScheduleBooking | null
}

export type ScheduleGridResponse = {
  classrooms: ScheduleClassroom[]
  slots: ScheduleSlot[]
  cells: ScheduleGridCell[]
}
