import { format } from 'date-fns'
import { toZonedTime } from 'date-fns-tz'
import { ru } from 'date-fns/locale'

const ZONE = 'Europe/Moscow'

export function formatShortDate(iso: string) {
  const date = toZonedTime(new Date(iso), ZONE)
  return format(date, 'dd MMM, EEE', { locale: ru })
}
