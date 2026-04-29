export type AdminStats = {
  classrooms: number
  groups: number
  teachers: number
  lesson_templates: number
  lesson_instances: number
  active_incidents: number
  bookings: number
}

export type IcalImportResult = {
  imported_by_group?: Record<string, number>
}
