import { lessonColors } from '../styles/tokens'
import type { LessonStatus, LessonType } from '../api/types/schedule'

export function getLessonColorClasses(type: LessonType, status: LessonStatus) {
  const base = lessonColors[type].card
  if (status === 'cancelled') return `${base} bg-zinc-100 text-zinc-400 line-through`
  if (status === 'awaiting_reschedule') return `${base} border border-dashed border-amber-500 bg-amber-50`
  return base
}
