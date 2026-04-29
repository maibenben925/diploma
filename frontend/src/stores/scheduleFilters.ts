import { addDays, formatISO, startOfWeek } from 'date-fns'
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export const useScheduleFiltersStore = defineStore('scheduleFilters', () => {
  const weekStart = ref(startOfWeek(new Date(), { weekStartsOn: 1 }))
  const building = ref<string>('all')

  const dateFrom = computed(() => formatISO(weekStart.value))
  const dateTo = computed(() => formatISO(addDays(weekStart.value, 4)))

  function nextWeek() {
    weekStart.value = addDays(weekStart.value, 7)
  }

  function prevWeek() {
    weekStart.value = addDays(weekStart.value, -7)
  }

  function resetWeek() {
    weekStart.value = startOfWeek(new Date(), { weekStartsOn: 1 })
  }

  return { weekStart, building, dateFrom, dateTo, nextWeek, prevWeek, resetWeek }
})
