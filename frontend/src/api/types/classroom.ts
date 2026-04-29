export type Classroom = {
  id: number
  number: string
  building: string
  floor: number
  capacity: number | null
  room_type?: string | null
  equipment?: string[]
  needs_review?: boolean
}
