<template>
  <div v-if="open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
    <div class="w-full max-w-lg bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4">
      <div class="flex items-center justify-between">
        <div>
          <h3 class="text-base font-bold text-slate-900">
            {{ form.schedule_id ? 'Edit Class Schedule' : 'Schedule New Class' }}
          </h3>
          <p class="text-xs text-slate-500">Live conflict detection across Room, Instructor, and Section.</p>
        </div>
        <button type="button" @click="$emit('close')" class="text-slate-400 hover:text-slate-600">
          <X class="h-5 w-5" />
        </button>
      </div>

      <form class="space-y-4" @submit.prevent="submitSchedule">
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Section *</label>
            <select
              v-model="form.student_group"
              required
              @change="onSectionChange"
              class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
            >
              <option value="" disabled>Select section</option>
              <option v-for="s in options.sections" :key="s.name" :value="s.name">
                {{ s.student_group_name }} ({{ s.program }})
              </option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Course *</label>
            <select
              v-model="form.course"
              required
              class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
            >
              <option value="" disabled>Select course</option>
              <option v-for="c in filteredCourses" :key="c.name" :value="c.name">
                {{ c.course_name }}
              </option>
            </select>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Instructor *</label>
            <select
              v-model="form.instructor"
              required
              :disabled="lockInstructor"
              @change="checkLiveConflicts"
              class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900 disabled:bg-slate-50 disabled:text-slate-600"
            >
              <option value="" disabled>Select instructor</option>
              <option v-for="i in options.instructors" :key="i.name" :value="i.name">
                {{ i.instructor_name }}
              </option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Room *</label>
            <select
              v-model="form.room"
              required
              @change="checkLiveConflicts"
              class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
            >
              <option value="" disabled>Select room</option>
              <option v-for="r in options.rooms" :key="r.name" :value="r.name">
                {{ r.room_name }} {{ r.is_lab ? '(LAB)' : `(Cap ${r.seating_capacity})` }}
              </option>
            </select>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">Date *</label>
            <input
              v-model="form.schedule_date"
              required
              type="date"
              @change="checkLiveConflicts"
              class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
            />
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">From Time *</label>
            <input
              v-model="form.from_time"
              required
              type="time"
              @change="checkLiveConflicts"
              class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
            />
          </div>
          <div>
            <label class="block text-xs font-semibold text-slate-700 mb-1">To Time *</label>
            <input
              v-model="form.to_time"
              required
              type="time"
              @change="checkLiveConflicts"
              class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
            />
          </div>
        </div>

        <!-- Live Conflict Warnings -->
        <div
          v-if="form.conflicts.length"
          class="rounded-xl bg-red-50 border border-red-200 p-3.5 space-y-1.5"
        >
          <div class="flex items-center gap-1.5 text-xs font-bold text-red-800">
            <AlertTriangle class="h-4 w-4 shrink-0" />
            <span>Schedule Conflict Detected</span>
          </div>
          <ul class="text-xs text-red-700 space-y-1 list-disc pl-4">
            <li v-for="(c, idx) in form.conflicts" :key="idx">{{ c }}</li>
          </ul>
        </div>

        <div
          v-if="form.error && !form.conflicts.length"
          class="rounded-xl bg-red-50 border border-red-200 px-3.5 py-2.5 text-xs text-red-700"
        >
          {{ form.error }}
        </div>

        <div class="flex items-center justify-between pt-2 border-t border-slate-100">
          <button
            v-if="form.schedule_id"
            type="button"
            :disabled="form.submitting"
            @click="deleteSchedule"
            class="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs font-semibold text-red-700 hover:bg-red-100"
          >
            Delete Slot
          </button>
          <span v-else></span>

          <div class="flex items-center gap-2">
            <button
              type="button"
              @click="$emit('close')"
              class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              :disabled="form.submitting || form.conflicts.length > 0"
              class="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {{ form.submitting ? 'Saving...' : 'Save Schedule' }}
            </button>
          </div>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, watch } from 'vue'
import { X, AlertTriangle } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'

const props = defineProps({
  open: { type: Boolean, default: false },
  initialData: { type: Object, default: () => ({}) },
  options: { type: Object, required: true },
  lockInstructor: { type: Boolean, default: false },
})

const emit = defineEmits(['close', 'saved', 'deleted'])

const form = reactive({
  schedule_id: '',
  student_group: '',
  course: '',
  instructor: '',
  room: '',
  schedule_date: '',
  from_time: '09:00',
  to_time: '10:00',
  conflicts: [],
  error: '',
  submitting: false,
})

const filteredCourses = computed(() => {
  const sec = (props.options.sections || []).find((s) => s.name === form.student_group)
  if (sec && props.options.courses_by_program?.[sec.program]?.length) {
    return props.options.courses_by_program[sec.program]
  }
  return props.options.all_courses || []
})

watch(
  () => [props.open, props.initialData],
  ([isOpen]) => {
    if (!isOpen) return
    const d = props.initialData || {}
    form.schedule_id = d.schedule_id || ''
    form.student_group = d.student_group || props.options.sections?.[0]?.name || ''
    const courses = filteredCourses.value
    form.course = d.course || courses[0]?.name || ''
    form.instructor =
      d.instructor ||
      props.options.current_instructor ||
      props.options.instructors?.[0]?.name ||
      ''
    form.room = d.room || props.options.rooms?.[0]?.name || ''
    form.schedule_date = d.schedule_date || ''
    form.from_time = d.from_time || '09:00'
    form.to_time = d.to_time || '10:00'
    form.conflicts = []
    form.error = ''
    form.submitting = false
    if (!form.schedule_id) {
      checkLiveConflicts()
    }
  },
  { immediate: true }
)

function onSectionChange() {
  const courses = filteredCourses.value
  if (!courses.some((c) => c.name === form.course)) {
    form.course = courses[0]?.name || ''
  }
  checkLiveConflicts()
}

let conflictTimer = null
function checkLiveConflicts() {
  clearTimeout(conflictTimer)
  conflictTimer = setTimeout(async () => {
    if (!form.schedule_date || !form.from_time || !form.to_time) return
    try {
      const res = await portalCall('validate_timetable_slot', {
        schedule_date: form.schedule_date,
        from_time: form.from_time,
        to_time: form.to_time,
        student_group: form.student_group,
        instructor: form.instructor,
        room: form.room,
        exclude_name: form.schedule_id || null,
      })
      form.conflicts = res.conflicts || []
    } catch {
      // ignore transient check errors
    }
  }, 150)
}

async function submitSchedule() {
  form.error = ''
  form.submitting = true
  try {
    await portalCall('save_course_schedule', {
      schedule_id: form.schedule_id || null,
      student_group: form.student_group,
      course: form.course,
      instructor: form.instructor,
      room: form.room,
      schedule_date: form.schedule_date,
      from_time: form.from_time,
      to_time: form.to_time,
    })
    emit('saved', form.schedule_id ? 'Class schedule updated.' : 'Class scheduled successfully.')
  } catch (err) {
    form.error = err.message || 'Unable to save schedule'
  } finally {
    form.submitting = false
  }
}

async function deleteSchedule() {
  if (!form.schedule_id) return
  form.submitting = true
  try {
    await portalCall('delete_course_schedule', { schedule_id: form.schedule_id })
    emit('deleted', 'Class schedule deleted.')
  } catch (err) {
    form.error = err.message || 'Unable to delete schedule'
  } finally {
    form.submitting = false
  }
}
</script>
