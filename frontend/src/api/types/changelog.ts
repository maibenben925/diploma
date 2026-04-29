export type ChangelogEntry = {
  id: number
  created_at: string
  entity_type: string
  entity_id: number
  action: string
  comment?: string | null
  payload_before?: Record<string, unknown> | null
  payload_after?: Record<string, unknown> | null
}
