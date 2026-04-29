<script setup lang="ts">
import { computed } from 'vue'
import type { ScheduleLesson } from '../../api/types/schedule'
import { lessonColors } from '../../styles/tokens'

const props = defineProps<{ lesson: ScheduleLesson }>()

const cardClass = computed(() => {
  const byType = lessonColors[props.lesson.lesson_type].card
  const statusClass =
    props.lesson.status === 'cancelled'
      ? 'bg-zinc-100 text-zinc-400 line-through'
      : props.lesson.status === 'awaiting_reschedule'
        ? 'border border-dashed border-amber-500 bg-amber-50'
        : ''
  const conflict = props.lesson.has_conflict ? 'ring-2 ring-red-500' : ''
  return [byType, statusClass, conflict].join(' ')
})

const statusText = computed(() => {
  if (props.lesson.status === 'moved') return '↪ перенос'
  if (props.lesson.status === 'cancelled') return 'отменено'
  if (props.lesson.status === 'awaiting_reschedule') return 'ожидает'
  return ''
})
</script>

<template>
  <article
    class="h-full w-full cursor-pointer overflow-hidden rounded px-1 py-1 text-[11px] leading-4"
    :class="cardClass"
  >
    <div class="flex items-start justify-between gap-1">
      <p class="truncate font-medium">{{ lesson.subject }}</p>
      <span
        v-if="statusText"
        class="rounded px-1 py-0.5 text-[10px]"
        :class="lesson.status === 'moved' ? 'bg-orange-100 text-orange-800' : 'bg-zinc-200 text-zinc-700'"
      >
        {{ statusText }}
      </span>
    </div>
    <p class="truncate text-[10px] text-zinc-600">
      {{ lesson.lesson_type }} · {{ lesson.group_names[0] || '—' }}
    </p>
    <p class="truncate text-[10px] text-zinc-600">{{ lesson.teacher_names[0] || '—' }}</p>
  </article>
</template>
