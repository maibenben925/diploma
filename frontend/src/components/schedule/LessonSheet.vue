<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import {
  useCancelLessonMutation,
  useMoveLessonMutation,
  useRestoreLessonMutation,
} from '../../api/endpoints/lessons'
import type { ScheduleClassroom, ScheduleGridCell, ScheduleSlot } from '../../api/types/schedule'

const props = defineProps<{
  open: boolean
  cell: ScheduleGridCell | null
  slot: ScheduleSlot | null
  classroom: ScheduleClassroom | null
  classrooms: ScheduleClassroom[]
}>()

const emit = defineEmits<{ close: [] }>()
const router = useRouter()

const classroomId = ref('')
const moveMutation = useMoveLessonMutation()
const cancelMutation = useCancelLessonMutation()
const restoreMutation = useRestoreLessonMutation()
const lesson = computed(() => props.cell?.lesson ?? null)

const canRestore = computed(
  () => lesson.value?.status === 'cancelled' || lesson.value?.status === 'awaiting_reschedule',
)

const classroomOptions = computed(() =>
  props.classrooms
    .filter((item) => item.id !== props.classroom?.id)
    .sort((a, b) => a.number.localeCompare(b.number, 'ru')),
)

async function moveLesson() {
  if (!lesson.value) return
  const parsed = Number(classroomId.value)
  if (!Number.isFinite(parsed)) return
  await moveMutation.mutateAsync({ lessonId: lesson.value.id, classroomId: parsed })
  toast.success(`Занятие перенесено в аудиторию #${parsed}`)
}

async function cancelLesson(mode: 'cancel_only' | 'cancel_and_mark_for_reschedule') {
  if (!lesson.value) return
  await cancelMutation.mutateAsync({ lessonId: lesson.value.id, mode })
  toast.success('Занятие отменено')
}

async function restoreLesson() {
  if (!lesson.value) return
  await restoreMutation.mutateAsync({ lessonId: lesson.value.id })
  toast.success('Занятие восстановлено')
}

function openInChangelog() {
  if (!lesson.value) return
  router.push(`/changelog?entity_type=lesson_instance&entity_id=${lesson.value.id}`)
}
</script>

<template>
  <div v-if="open" class="fixed inset-0 z-40 bg-zinc-950/20" @click.self="emit('close')">
    <aside class="ml-auto h-full w-full max-w-[480px] border-l border-zinc-200 bg-white p-4">
      <div class="flex items-start justify-between gap-2">
        <h2 class="text-lg font-semibold">{{ lesson?.subject ?? 'Занятие' }}</h2>
        <button class="text-zinc-500 hover:text-zinc-900" @click="emit('close')">✕</button>
      </div>

      <div v-if="lesson" class="mt-3 space-y-1 text-sm">
        <p>{{ slot?.day_label }}, {{ slot?.pair_number }} пара ({{ slot?.start_time }} - {{ slot?.end_time }})</p>
        <p>Аудитория: {{ classroom?.number ?? `#${cell?.classroom_id}` }}</p>
        <p>Тип: {{ lesson.lesson_type }}</p>
        <p>Статус: {{ lesson.status }}</p>
        <p>Группы: {{ lesson.group_names.join(', ') || '—' }}</p>
        <p>Преподаватели: {{ lesson.teacher_names.join(', ') || '—' }}</p>
      </div>

      <div v-if="lesson" class="mt-6 space-y-3 border-t border-zinc-200 pt-4">
        <label class="block text-sm text-zinc-700">
          Перенести в аудиторию
          <select
            v-model="classroomId"
            class="mt-1 w-full rounded border border-zinc-300 px-2 py-1.5"
          >
            <option value="">Выберите аудиторию</option>
            <option v-for="item in classroomOptions" :key="item.id" :value="String(item.id)">
              {{ item.number }} · {{ item.building }}, эт. {{ item.floor }}, {{ item.capacity ?? '—' }} мест
            </option>
          </select>
        </label>

        <button
          class="w-full rounded bg-zinc-900 px-3 py-2 text-sm text-white disabled:opacity-50"
          :disabled="moveMutation.isPending.value || !classroomId"
          @click="moveLesson"
        >
          Перенести в другую аудиторию
        </button>

        <div class="grid grid-cols-2 gap-2">
          <button
            class="rounded border border-zinc-300 px-3 py-2 text-sm"
            :disabled="cancelMutation.isPending.value"
            @click="cancelLesson('cancel_only')"
          >
            Отменить
          </button>
          <button
            class="rounded border border-zinc-300 px-3 py-2 text-sm"
            :disabled="cancelMutation.isPending.value"
            @click="cancelLesson('cancel_and_mark_for_reschedule')"
          >
            Отменить и пометить
          </button>
        </div>

        <button
          v-if="canRestore"
          class="w-full rounded border border-zinc-300 px-3 py-2 text-sm"
          :disabled="restoreMutation.isPending.value"
          @click="restoreLesson"
        >
          Восстановить
        </button>

        <button class="w-full rounded border border-zinc-300 px-3 py-2 text-sm" @click="openInChangelog">
          Открыть в журнале
        </button>
      </div>
    </aside>
  </div>
</template>
