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
      :record-count="`${$plural(schedules.length, 'class')}`"
    >
      <template #primary-action>
        <div class="flex items-center gap-2">
          <button
            type="button"
            @click="openGenModal"
            class="odoo-btn-secondary"
          >
            <CalendarRange class="h-3.5 w-3.5 text-tide" />
            Generate Semester
          </button>
          <button
            type="button"
            @click="openCreateModal({ date: weekStart, from_time: '09:00', to_time: '10:00' })"
            class="odoo-btn-primary"
          >
            <Plus class="h-3.5 w-3.5" />
            Schedule Class
          </button>
        </div>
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

    <ScheduleClassModal
      :open="modalOpen"
      :initial-data="modalData"
      :options="options"
      @close="modalOpen = false"
      @saved="onScheduleMutated"
      @deleted="onScheduleMutated"
    />

    <!-- Semester Timetable Generator Modal -->
    <div v-if="genOpen" class="fixed inset-0 z-50 bg-slate-900/50 modal-scrim flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-md w-full p-6 shadow-xl border border-line">
        <h3 class="text-base font-bold text-gray-900">Generate Recurring Timetable</h3>
        <p class="text-xs text-gray-500 mt-1">
          Copies the Mon–Fri classes from the selected source week across the target date range (automatically skips weekends, holidays, existing classes, and exam conflicts).
        </p>
        <div class="mt-4 space-y-3 text-xs">
          <div>
            <label class="block font-semibold text-gray-600 mb-1">Section Scope</label>
            <select v-model="genForm.student_group" class="odoo-input !text-xs">
              <option value="All">All Sections</option>
              <option v-for="s in options.sections" :key="s.name" :value="s.name">
                {{ s.student_group_name }}
              </option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-gray-600 mb-1">Source Week (Monday)</label>
            <input v-model="genForm.source_week_start" type="date" class="odoo-input !text-xs" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block font-semibold text-gray-600 mb-1">Generate From</label>
              <input v-model="genForm.target_start_date" type="date" class="odoo-input !text-xs" />
            </div>
            <div>
              <label class="block font-semibold text-gray-600 mb-1">Generate Until</label>
              <input v-model="genForm.target_end_date" type="date" class="odoo-input !text-xs" />
            </div>
          </div>
        </div>
        <div class="mt-5 flex justify-end gap-2">
          <button type="button" @click="genOpen = false" class="odoo-btn-secondary">Cancel</button>
          <button type="button" :disabled="generating" @click="runGenerateSemester" class="odoo-btn-primary">
            {{ generating ? 'Generating...' : 'Generate Classes' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { plural } from '@/lib/format'
import { onMounted, reactive, ref } from 'vue'
import { CalendarRange, Plus } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import TimetableCalendar from '@/components/TimetableCalendar.vue'
import ScheduleClassModal from '@/components/ScheduleClassModal.vue'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const loading = ref(true)
const schedules = ref([])
const exams = ref([])
const weekStart = ref(getMondayStr(new Date()))
const toast = reactive({ msg: '', type: 'success' })

const filters = reactive({
  student_group: 'All',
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

const modalOpen = ref(false)
const modalData = ref({})
const genOpen = ref(false)
const generating = ref(false)
const genForm = reactive({
  source_week_start: '',
  target_start_date: '',
  target_end_date: '',
  student_group: 'All',
})

function openGenModal() {
  genForm.source_week_start = weekStart.value
  genForm.target_start_date = addDays(weekStart.value, 7)
  genForm.target_end_date = addDays(weekStart.value, 35)
  genForm.student_group = filters.student_group || 'All'
  genOpen.value = true
}

async function runGenerateSemester() {
  generating.value = true
  toast.msg = ''
  try {
    const res = await portalCall('generate_semester_timetable', { ...genForm })
    genOpen.value = false
    toast.type = res.created || !res.skip_reason ? 'success' : 'error'
    toast.msg = `Generated ${plural(res.created, 'class')} from ${res.start_date} to ${res.end_date} (${res.skipped} skipped, ${plural(res.holidays_skipped, 'holiday')}).${res.skip_reason ? ` First skipped: ${res.skip_reason}` : ''}`
    await loadTimetable()
  } catch (err) {
    toast.type = 'error'
    toast.msg = err.message || 'Failed to generate timetable'
  } finally {
    generating.value = false
  }
}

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

async function loadOptions() {
  const res = await portalCall('get_timetable_options')
  options.sections = res.sections || []
  options.courses_by_program = res.courses_by_program || {}
  options.all_courses = res.all_courses || []
  options.instructors = res.instructors || []
  options.rooms = res.rooms || []
  // Start on one section: showing every section at once is unreadable
  if (!options.sections.some((s) => s.name === filters.student_group)) {
    filters.student_group = options.sections[0]?.name || 'All'
  }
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
  } catch (err) {
    toast.type = 'error'
    toast.msg = err.message || 'Failed to load timetable'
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
  modalData.value = {
    schedule_id: '',
    student_group: filters.student_group !== 'All' ? filters.student_group : (options.sections[0]?.name || ''),
    course: '',
    instructor: filters.instructor !== 'All' ? filters.instructor : (options.instructors[0]?.name || ''),
    room: filters.room !== 'All' ? filters.room : (options.rooms[0]?.name || ''),
    schedule_date: slot?.date || weekStart.value,
    from_time: slot?.from_time || '09:00',
    to_time: slot?.to_time || '10:00',
  }
  modalOpen.value = true
}

function openEditModal(item) {
  modalData.value = {
    schedule_id: item.name,
    student_group: item.student_group,
    course: item.course,
    instructor: item.instructor,
    room: item.room,
    schedule_date: item.schedule_date,
    from_time: item.from_time,
    to_time: item.to_time,
  }
  modalOpen.value = true
}

async function onScheduleMutated(msg) {
  modalOpen.value = false
  toast.type = 'success'
  toast.msg = msg
  await loadTimetable()
}

onMounted(async () => {
  try {
    await loadOptions()
  } catch (err) {
    toast.type = 'error'
    toast.msg = err.message || 'Failed to load timetable options'
  }
  await loadTimetable()
})
</script>
