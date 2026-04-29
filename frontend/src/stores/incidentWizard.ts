import { defineStore } from 'pinia'
import { ref } from 'vue'
import { generateIdempotencyKey } from '../utils/idempotency'

export type IncidentReason = 'repair' | 'emergency' | 'event' | 'other'

export const useIncidentWizardStore = defineStore('incidentWizard', () => {
  const step = ref(1)
  const idempotencyKey = ref(generateIdempotencyKey())
  const reason = ref<IncidentReason>('repair')
  const description = ref('')
  const classroomIds = ref<number[]>([])
  const startsAt = ref('')
  const endsAt = ref('')
  const selectedLessonIds = ref<number[]>([])
  const incidentId = ref<number | null>(null)

  function reset() {
    step.value = 1
    idempotencyKey.value = generateIdempotencyKey()
    reason.value = 'repair'
    description.value = ''
    classroomIds.value = []
    startsAt.value = ''
    endsAt.value = ''
    selectedLessonIds.value = []
    incidentId.value = null
  }

  return {
    step,
    idempotencyKey,
    reason,
    description,
    classroomIds,
    startsAt,
    endsAt,
    selectedLessonIds,
    incidentId,
    reset,
  }
})
