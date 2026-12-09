<template>
  <div class="space-y-4">
    <!-- Toast -->
    <div
      v-if="toast.msg"
      class="rounded-lg border px-4 py-2.5 text-xs flex items-center justify-between"
      :class="toast.type === 'error' ? 'bg-rose-50 border-rose-200 text-rose-700' : 'bg-emerald-50 border-emerald-200 text-emerald-800'"
    >
      <span>{{ toast.msg }}</span>
      <button type="button" @click="toast.msg = ''" class="font-semibold underline">Dismiss</button>
    </div>

    <!-- Odoo Control Panel -->
    <OdooControlPanel
      title="Master Timetable & Conflict Console"
      breadcrumb="Timetable"
      subtitle="Click any cell to schedule or click a class to edit."
      :record-count="`${schedules.length} class(es)`"
    >
      <template #primary-action>
        <button
          type="button"
          @click="openCreateModal({ date: weekStart, from_time: '09:00', to_time: '10:00' })"
          class="odoo-btn-primary"
        >
          <Plus class="h-3.5 w-3.5" />
          Schedule Class
        </button>
      </template>

      <template #filters>
        <select v-model="filters.student_group" @change="loadTimetable" class="odoo-input !w-auto !py-1 !text-xs">
          <option value="All">All Sections</option>
          <option v-for="s in options.sections" :key="s.name" :value="s.name">
            {{ s.student_group_name }}
          </option>
        </select>

        <select v-model="filters.instructor" @change="loadTimetable" class="odoo-input !w-auto !py-1 !text-xs">
          <option value="All">All Instructors</option>
          <option v-for="i in options.instructors" :key="i.name" :value="i.name">
            {{ i.instructor_name }}
          </option>
        </select>

        <select v-model="filters.room" @change="loadTimetable" class="odoo-input !w-auto !py-1 !text-xs">
          <option value="All">All Rooms</option>
          <option v-for="r in options.rooms" :key="r.name" :value="r.name">
            {{ r.room_name }}
          </option>
        </select>
      </template>
    </OdooControlPanel>

    <TimetableCalendar
      role="admin"
      :schedules="schedules"
      :exams="exams"
      :week-start="weekStart"
      :loading="loading"
      @prev-week="shiftWeek(-7)"
      @today="goToday"
      @next-week="shiftWeek(7)"
      @create-slot="openCreateModal"
      @edit-slot="openEditModal"
    />

    <!-- Create / Edit Course Schedule Modal -->
    <div v-if="modal.open" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 backdrop-blur-xs p-4">
      <div class="w-full max-w-lg bg-white rounded-2xl border border-slate-200 shadow-2xl p-6 space-y-4">
        <div class="flex items-center justify-between">
          <div>
            <h3 class="text-base font-bold text-slate-900">
              {{ modal.schedule_id ? 'Edit Class Schedule' : 'Schedule New Class' }}
            </h3>
            <p class="text-xs text-slate-500">Live conflict detection across Room, Instructor, and Section.</p>
          </div>
          <button type="button" @click="modal.open = false" class="text-slate-400 hover:text-slate-600">
            <X class="h-5 w-5" />
          </button>
        </div>

        <form class="space-y-4" @submit.prevent="submitSchedule">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Section *</label>
              <select
                v-model="modal.student_group"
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
                v-model="modal.course"
                required
                class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
              >
                <option value="" disabled>Select course</option>
                <option v-for="c in filteredCoursesForModal" :key="c.name" :value="c.name">
                  {{ c.course_name }}
                </option>
              </select>
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">Instructor *</label>
              <select
                v-model="modal.instructor"
                required
                @change="checkLiveConflicts"
                class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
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
                v-model="modal.room"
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
                v-model="modal.schedule_date"
                required
                type="date"
                @change="checkLiveConflicts"
                class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
              />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">From Time *</label>
              <input
                v-model="modal.from_time"
                required
                type="time"
                @change="checkLiveConflicts"
                class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
              />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-700 mb-1">To Time *</label>
              <input
                v-model="modal.to_time"
                required
                type="time"
                @change="checkLiveConflicts"
                class="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900"
              />
            </div>
          </div>

          <!-- Live Conflict Warnings -->
          <div
            v-if="modal.conflicts.length"
            class="rounded-xl bg-red-50 border border-red-200 p-3.5 space-y-1.5"
          >
            <div class="flex items-center gap-1.5 text-xs font-bold text-red-800">
              <AlertTriangle class="h-4 w-4 shrink-0" />
              <span>Schedule Conflict Detected</span>
            </div>
            <ul class="text-xs text-red-700 space-y-1 list-disc pl-4">
              <li v-for="(c, idx) in modal.conflicts" :key="idx">{{ c }}</li>
            </ul>
          </div>

          <div
            v-if="modal.error && !modal.conflicts.length"
            class="rounded-xl bg-red-50 border border-red-200 px-3.5 py-2.5 text-xs text-red-700"
          >
            {{ modal.error }}
          </div>

          <div class="flex items-center justify-between pt-2 border-t border-slate-100">
            <button
              v-if="modal.schedule_id"
              type="button"
              :disabled="modal.submitting"
              @click="deleteSchedule"
              class="rounded-xl border border-red-200 bg-red-50 px-3.5 py-2 text-xs font-semibold text-red-700 hover:bg-red-100"
            >
              Delete Slot
            </button>
            <span v-else></span>

            <div class="flex items-center gap-2">
              <button
                type="button"
                @click="modal.open = false"
                class="rounded-xl border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                :disabled="modal.submitting || modal.conflicts.length > 0"
                class="rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
              >
                {{ modal.submitting ? 'Saving...' : 'Save Schedule' }}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { Plus, X, AlertTriangle } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import TimetableCalendar from '@/components/TimetableCalendar.vue'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const loading = ref(true)
const schedules = ref([])
const exams = ref([])
const weekStart = ref(getMondayStr(new Date()))
const toast = reactive({ msg: '', type: 'success' })

const filters = reactive({
  student_group: 'BCA-2026-A',
  instructor: 'All',
  room: 'All',
})

const options = reactive({
  sections: [],
  courses_by_program: {},
  all_courses: [],
  instructors: [],
  rooms: [],
})

const modal = reactive({
  open: false,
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

function getMondayStr(dt) {
  const d = new Date(Date.UTC(dt.getFullYear(), dt.getMonth(), dt.getDate()))
  const day = d.getUTCDay()
  const diff = day === 0 ? -6 : 1 - day
  d.setUTCDate(d.getUTCDate() + diff)
  return d.toISOString().slice(0, 10)
}

function addDays(dateStr, offset) {
  const [y, m, d] = dateStr.split('-').map(Number)
  const dt = new Date(Date.UTC(y, m - 1, d + offset))
  return dt.toISOString().slice(0, 10)
}

const filteredCoursesForModal = computed(() => {
  const sec = options.sections.find((s) => s.name === modal.student_group)
  if (sec && options.courses_by_program[sec.program]?.length) {
    return options.courses_by_program[sec.program]
  }
  return options.all_courses
})

async function loadOptions() {
  const res = await portalCall('get_timetable_options')
  options.sections = res.sections || []
  options.courses_by_program = res.courses_by_program || {}
  options.all_courses = res.all_courses || []
  options.instructors = res.instructors || []
  options.rooms = res.rooms || []
}

async function loadTimetable() {
  loading.value = true
  try {
    const res = await portalCall('get_timetable', {
      week_start: weekStart.value,
      student_group: filters.student_group,
      instructor: filters.instructor,
      room: filters.room,
    })
    weekStart.value = res.week_start || weekStart.value
    schedules.value = res.schedules || []
    exams.value = res.exams || []
  } finally {
    loading.value = false
  }
}

function shiftWeek(days) {
  weekStart.value = addDays(weekStart.value, days)
  loadTimetable()
}

function goToday() {
  weekStart.value = getMondayStr(new Date())
  loadTimetable()
}

function openCreateModal(slot) {
  modal.schedule_id = ''
  modal.student_group = filters.student_group !== 'All' ? filters.student_group : (options.sections[0]?.name || '')
  const courses = filteredCoursesForModal.value
  modal.course = courses[0]?.name || ''
  modal.instructor = filters.instructor !== 'All' ? filters.instructor : (options.instructors[0]?.name || '')
  modal.room = filters.room !== 'All' ? filters.room : (options.rooms[0]?.name || '')
  modal.schedule_date = slot?.date || weekStart.value
  modal.from_time = slot?.from_time || '09:00'
  modal.to_time = slot?.to_time || '10:00'
  modal.conflicts = []
  modal.error = ''
  modal.open = true
  checkLiveConflicts()
}

function openEditModal(item) {
  modal.schedule_id = item.name
  modal.student_group = item.student_group
  modal.course = item.course
  modal.instructor = item.instructor
  modal.room = item.room
  modal.schedule_date = item.schedule_date
  modal.from_time = item.from_time
  modal.to_time = item.to_time
  modal.conflicts = []
  modal.error = ''
  modal.open = true
}

function onSectionChange() {
  const courses = filteredCoursesForModal.value
  if (!courses.some((c) => c.name === modal.course)) {
    modal.course = courses[0]?.name || ''
  }
  checkLiveConflicts()
}

let conflictTimer = null
function checkLiveConflicts() {
  clearTimeout(conflictTimer)
  conflictTimer = setTimeout(async () => {
    if (!modal.schedule_date || !modal.from_time || !modal.to_time) return
    try {
      const res = await portalCall('validate_timetable_slot', {
        schedule_date: modal.schedule_date,
        from_time: modal.from_time,
        to_time: modal.to_time,
        student_group: modal.student_group,
        instructor: modal.instructor,
        room: modal.room,
        exclude_name: modal.schedule_id || null,
      })
      modal.conflicts = res.conflicts || []
    } catch {
      // ignore transient check errors
    }
  }, 150)
}

async function submitSchedule() {
  modal.error = ''
  modal.submitting = true
  try {
    await portalCall('save_course_schedule', {
      schedule_id: modal.schedule_id || null,
      student_group: modal.student_group,
      course: modal.course,
      instructor: modal.instructor,
      room: modal.room,
      schedule_date: modal.schedule_date,
      from_time: modal.from_time,
      to_time: modal.to_time,
    })
    modal.open = false
    toast.type = 'success'
    toast.msg = modal.schedule_id ? 'Class schedule updated.' : 'Class scheduled successfully.'
    await loadTimetable()
  } catch (err) {
    modal.error = err.message || 'Unable to save schedule'
  } finally {
    modal.submitting = false
  }
}

async function deleteSchedule() {
  if (!modal.schedule_id) return
  modal.submitting = true
  try {
    await portalCall('delete_course_schedule', { schedule_id: modal.schedule_id })
    modal.open = false
    toast.type = 'success'
    toast.msg = 'Class schedule deleted.'
    await loadTimetable()
  } catch (err) {
    modal.error = err.message || 'Unable to delete schedule'
  } finally {
    modal.submitting = false
  }
}

onMounted(async () => {
  await loadOptions()
  await loadTimetable()
})
</script>
