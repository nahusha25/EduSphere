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

    <OdooControlPanel
      title="My Teaching Timetable"
      breadcrumb="Schedule"
      :subtitle="`${auth.user?.full_name || 'Faculty'} · Click any cell to schedule an extra class or Mark Attendance`"
      :record-count="`${$plural(schedules.length, 'session')}`"
    >
      <template #primary-action>
        <button
          type="button"
          @click="openCreateModal({ date: todayStr, from_time: '09:00', to_time: '10:00' })"
          class="odoo-btn-primary"
        >
          <Plus class="h-3.5 w-3.5" />
          Schedule New Class
        </button>
      </template>
    </OdooControlPanel>

    <TimetableCalendar
      role="teacher"
      :schedules="schedules"
      :exams="exams"
      :week-start="weekStart"
      :loading="loading"
      @prev-week="shiftWeek(-7)"
      @today="goToday"
      @next-week="shiftWeek(7)"
      @create-slot="openCreateModal"
      @edit-slot="openEditModal"
      @mark-attendance="handleMarkAttendance"
    />

    <ScheduleClassModal
      :open="modalOpen"
      :initial-data="modalData"
      :options="options"
      :lock-instructor="true"
      @close="modalOpen = false"
      @saved="onScheduleMutated"
      @deleted="onScheduleMutated"
    />
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Plus } from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import { portalCall } from '@/lib/api'
import { localDateStr } from '@/lib/dates'
import TimetableCalendar from '@/components/TimetableCalendar.vue'
import ScheduleClassModal from '@/components/ScheduleClassModal.vue'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const router = useRouter()
const auth = useAuthStore()
const loading = ref(true)
const schedules = ref([])
const exams = ref([])
const todayStr = localDateStr()
const weekStart = ref(getMondayStr(new Date()))
const toast = reactive({ msg: '', type: 'success' })

const options = reactive({
  sections: [],
  courses_by_program: {},
  all_courses: [],
  instructors: [],
  rooms: [],
  current_instructor: '',
})

const modalOpen = ref(false)
const modalData = ref({})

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
  options.current_instructor = res.current_instructor || ''
}

async function load() {
  loading.value = true
  try {
    const res = await portalCall('get_timetable', { week_start: weekStart.value })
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

function openCreateModal(slot) {
  modalData.value = {
    schedule_id: '',
    student_group: options.sections[0]?.name || '',
    course: '',
    instructor: options.current_instructor || options.instructors[0]?.name || '',
    room: options.rooms[0]?.name || '',
    schedule_date: slot?.date || todayStr,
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
  await load()
}

function shiftWeek(days) {
  weekStart.value = addDays(weekStart.value, days)
  load()
}

function goToday() {
  weekStart.value = getMondayStr(new Date())
  load()
}

function handleMarkAttendance(schedule) {
  router.push({ path: '/teacher/attendance', query: { schedule: schedule.name } })
}

onMounted(async () => {
  await loadOptions()
  await load()
})
</script>
