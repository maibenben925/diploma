import { defineStore } from 'pinia'
import { ref } from 'vue'
import { generateIdempotencyKey } from '../utils/idempotency'
import type { BookingSuggestCandidate } from '../api/types/booking'

export const useBookingWizardStore = defineStore('bookingWizard', () => {
  const scenario = ref<'suggest' | 'fixed'>('suggest')
  const idempotencyKey = ref(generateIdempotencyKey())
  const draftId = ref<number | null>(null)
  const selectedCandidate = ref<BookingSuggestCandidate | null>(null)

  function reset() {
    scenario.value = 'suggest'
    idempotencyKey.value = generateIdempotencyKey()
    draftId.value = null
    selectedCandidate.value = null
  }

  return { scenario, idempotencyKey, draftId, selectedCandidate, reset }
})
