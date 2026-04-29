import { useQuery } from '@tanstack/vue-query'
import { computed, type Ref } from 'vue'
import { apiClient } from '../client'
import type { ScheduleGridResponse } from '../types/schedule'

type Params = {
  dateFrom: Ref<string>
  dateTo: Ref<string>
  building: Ref<string>
}

export function useScheduleGridQuery(params: Params) {
  return useQuery({
    queryKey: computed(() => [
      'schedule',
      'grid',
      params.dateFrom.value,
      params.dateTo.value,
      params.building.value,
    ]),
    queryFn: async () => {
      const { data } = await apiClient.get<ScheduleGridResponse>('/schedule/grid', {
        params: {
          date_from: params.dateFrom.value,
          date_to: params.dateTo.value,
          building: params.building.value === 'all' ? undefined : params.building.value,
        },
      })
      return data
    },
  })
}
