<template>
  <div class="flex flex-col gap-5">
    <OdooControlPanel
      title="Hall Ticket Generation"
      breadcrumb="Examinations"
      subtitle="Configure class-wise exam sessions & timings (e.g., BCA Morning, BBA Afternoon), release hall tickets to students, and manage unpaid fee overrides."
      :searchable="true"
      v-model:search="studentSearch"
      search-placeholder="Search student name, ID, or section..."
      :record-count="activeProgram ? `${$plural(filteredStudents.length, 'student')}` : null"
    >
      <template #bottom>
        <div class="flex flex-wrap items-center gap-2">
          <button
            v-for="p in data.programs || []"
            :key="p.program"
            type="button"
            @click="selectProgram(p.program)"
            class="inline-flex items-center gap-2 rounded-md px-3.5 py-1.5 text-xs font-semibold border transition"
            :class="
              selectedProgram === p.program
                ? 'bg-brand text-white border-brand'
                : 'bg-panel text-gray-700 border-line hover:bg-gray-100'
            "
          >
            <span>{{ p.program_name || p.program }}</span>
            <span
              class="rounded px-1.5 py-0.5 text-3xs font-bold"
              :class="
                selectedProgram === p.program
                  ? 'bg-white/20 text-white'
                  : p.config.session_label === 'Afternoon'
                  ? 'bg-amber-100 text-amber-800'
                  : 'bg-sky-100 text-sky-800'
              "
            >
              {{ p.config.session_label }}
            </span>
            <span
              class="h-2 w-2 rounded-full"
              :class="p.config.released ? 'bg-emerald-400' : 'bg-gray-300'"
              :title="p.config.released ? 'Released' : 'Draft'"
            />
          </button>
        </div>
      </template>
    </OdooControlPanel>

    <div v-if="error" class="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
      {{ error }}
    </div>
    <div v-if="toast" class="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-3 text-xs font-medium text-emerald-800 flex items-center justify-between">
      <span>{{ toast }}</span>
      <button type="button" @click="toast = ''" class="font-semibold underline">Dismiss</button>
    </div>

    <template v-if="activeProgram">
      <!-- Release & Override Control Banner -->
      <div class="odoo-card p-5 flex flex-wrap items-center justify-between gap-4 ">
        <div>
          <div class="flex flex-wrap items-center gap-2">
            <h3 class="text-base font-bold text-gray-900">
              {{ activeProgram.program_name || activeProgram.program }} — {{ form.session_label }} Session
            </h3>
            <span class="odoo-pill" :class="activeProgram.config.released ? 'odoo-pill-success' : 'odoo-pill-warning'">
              {{ activeProgram.config.released ? 'Released to Students' : 'Draft (Not Released)' }}
            </span>
            <span class="odoo-pill odoo-pill-info">
              {{ activeProgram.config.time_display }}
            </span>
          </div>
          <p class="mt-1 text-xs text-gray-500">
            <template v-if="activeProgram.config.released">
              Released on {{ activeProgram.config.released_at }} by {{ activeProgram.config.released_by || 'Admin' }}.
              {{ activeProgram.stats.eligible_count }} / {{ $plural(activeProgram.stats.total_students, 'student') }} can download now.
            </template>
            <template v-else>
              Students cannot see or download hall tickets until you click Release.
            </template>
          </p>
        </div>

        <div class="flex flex-wrap items-center gap-2.5">
          <!-- Class-wide Unpaid Override Toggle -->
          <label class="inline-flex items-center gap-2 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-xs font-medium text-gray-700 cursor-pointer">
            <input
              type="checkbox"
              :checked="activeProgram.config.allow_unpaid"
              @change="toggleClassAllowUnpaid($event.target.checked)"
              class="rounded border-gray-300 text-brand focus:ring-brand"
            />
            <span>Allow Unpaid Students (All)</span>
          </label>

          <!-- Class-wide Attendance Requirement Toggle -->
          <label class="inline-flex items-center gap-2 rounded-lg border border-gray-200 bg-gray-50 px-3 py-2 text-xs font-medium text-gray-700 cursor-pointer">
            <input
              type="checkbox"
              :checked="activeProgram.config.enforce_attendance"
              @change="toggleAttendanceGate($event.target.checked)"
              class="rounded border-gray-300 text-tide focus:ring-tide"
            />
            <span>Require ≥{{ Math.round(activeProgram.config.min_attendance_pct || 75) }}% Attendance</span>
          </label>

          <button
            v-if="!activeProgram.config.released"
            type="button"
            :disabled="releasing"
            @click="setReleased(true)"
            class="odoo-btn-primary !bg-emerald-600 hover:!bg-emerald-700 !border-emerald-600"
          >
            <Send class="h-3.5 w-3.5" />
            {{ releasing ? 'Releasing...' : `Release ${activeProgram.program} Hall Tickets` }}
          </button>
          <button
            v-else
            type="button"
            :disabled="releasing"
            @click="setReleased(false)"
            class="odoo-btn-secondary !text-rose-700 !border-rose-200 hover:!bg-rose-50"
          >
            Unrelease
          </button>
        </div>
      </div>

      <!-- KPI Strip -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard :icon="Users" label="Students" :value="activeProgram.stats.total_students" tone="brand" :hint="activeProgram.program" />
        <StatCard :icon="CheckCircle2" label="Fees paid" :value="activeProgram.stats.paid_count" tone="good" :meter="activeProgram.stats.total_students ? (activeProgram.stats.paid_count / activeProgram.stats.total_students) * 100 : 0" :hint="'Cleared for the exam'" />
        <StatCard :icon="AlertTriangle" label="Fees unpaid" :value="activeProgram.stats.unpaid_count" tone="bad" :meter="activeProgram.stats.total_students ? (activeProgram.stats.unpaid_count / activeProgram.stats.total_students) * 100 : 0" :hint="'Blocked unless allowed'" />
        <StatCard :icon="Ticket" label="Can download" :value="activeProgram.stats.eligible_count" tone="tide" :meter="activeProgram.stats.total_students ? (activeProgram.stats.eligible_count / activeProgram.stats.total_students) * 100 : 0" :hint="$plural(activeProgram.stats.override_count, 'manual override')" />
      </div>

      <!-- Configuration + Exam Schedule Card -->
      <div class="grid grid-cols-1 2xl:grid-cols-12 gap-5">
        <div class="2xl:col-span-5 odoo-card p-5 flex flex-col gap-3.5">
          <h4 class="text-sm font-bold text-gray-900 flex items-center gap-2">
            <Clock class="h-4 w-4 text-brand" />
            Session &amp; Timing Settings
          </h4>
          <div class="space-y-3 text-xs">
            <div>
              <label class="block font-semibold text-gray-600 mb-1">Exam Title</label>
              <input v-model="form.exam_title" type="text" class="odoo-input !text-xs" />
            </div>
            <div class="grid grid-cols-3 gap-2.5">
              <div>
                <label class="block font-semibold text-gray-600 mb-1">Session</label>
                <select v-model="form.session_label" @change="applyDefaultSessionTime" class="odoo-input !text-xs">
                  <option value="Morning">Morning</option>
                  <option value="Afternoon">Afternoon</option>
                </select>
              </div>
              <div>
                <label class="block font-semibold text-gray-600 mb-1">Start Time</label>
                <input v-model="form.start_time" type="time" @change="moveScheduleToSession" class="odoo-input !text-xs" />
              </div>
              <div>
                <label class="block font-semibold text-gray-600 mb-1">End Time</label>
                <input v-model="form.end_time" type="time" @change="moveScheduleToSession" class="odoo-input !text-xs" />
              </div>
            </div>
            <div>
              <label class="block font-semibold text-gray-600 mb-1">Exam Venue / Block</label>
              <input v-model="form.venue" type="text" class="odoo-input !text-xs" />
            </div>
            <div>
              <label class="block font-semibold text-gray-600 mb-1">Instructions (one per line)</label>
              <textarea v-model="form.instructionsText" rows="4" class="odoo-input !text-xs" />
            </div>
          </div>
          <div class="pt-1 flex justify-end">
            <button type="button" :disabled="saving" @click="saveConfig" class="odoo-btn-primary">
              <Save class="h-3.5 w-3.5" />
              {{ saving ? 'Saving...' : 'Save Settings & Schedule' }}
            </button>
          </div>
        </div>

        <div class="2xl:col-span-7 odoo-card overflow-hidden flex flex-col">
          <div class="px-5 py-3.5 bg-panel border-b border-line flex items-center justify-between">
            <h4 class="text-sm font-bold text-gray-900">Exam Timetable ({{ activeProgram.program }})</h4>
            <button
              type="button"
              @click="addScheduleRow"
              class="rounded-md border border-line bg-white px-2.5 py-1 text-2xs font-semibold text-brand hover:bg-brand-soft"
            >
              + Add Subject
            </button>
          </div>
          <div class="overflow-x-auto flex-1">
            <table class="odoo-table odoo-table-tight">
              <thead>
                <tr>
                  <th class="min-w-[190px]">Subject / Course</th>
                  <th class="min-w-[150px]">Date</th>
                  <th class="min-w-[180px]">Time Slot</th>
                  <th class="min-w-[140px]">Room</th>
                  <th class="w-10"></th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="!form.exam_schedule.length">
                  <td colspan="5" class="py-6 text-center text-xs text-gray-500">No subjects added yet. Click "+ Add Subject".</td>
                </tr>
                <tr v-for="(row, idx) in form.exam_schedule" :key="idx">
                  <td>
                    <input v-model="row.course" type="text" placeholder="Course name" class="odoo-input !py-1 !text-xs" />
                  </td>
                  <td>
                    <input v-model="row.date" type="date" class="odoo-input !py-1 !text-xs" />
                  </td>
                  <td>
                    <input v-model="row.time_slot" type="text" placeholder="09:30 AM – 12:30 PM" class="odoo-input !py-1 !text-xs" />
                  </td>
                  <td>
                    <input v-model="row.room" type="text" placeholder="Room" class="odoo-input !py-1 !text-xs" />
                  </td>
                  <td class="text-center">
                    <button type="button" @click="form.exam_schedule.splice(idx, 1)" class="text-rose-500 hover:text-rose-700 text-xs font-bold">✕</button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Student Eligibility & Unpaid Override Table -->
      <div class="odoo-card overflow-hidden">
        <div class="px-5 py-3.5 bg-panel border-b border-line flex flex-wrap items-center justify-between gap-2">
          <div>
            <h4 class="text-sm font-bold text-gray-900">Student Eligibility &amp; Fee Override ({{ activeProgram.program }})</h4>
            <p class="text-2xs text-gray-500">Students who paid fees download automatically upon release. For unpaid students, click <strong>Allow Unpaid</strong> to grant an exception.</p>
          </div>
          <select v-model="feeFilter" class="odoo-input !w-auto !py-1 !text-xs">
            <option value="All">All Students</option>
            <option value="Paid">Paid Only</option>
            <option value="Unpaid">Unpaid / Overdue Only</option>
            <option value="Override">Manual Overrides</option>
          </select>
        </div>
        <div class="overflow-x-auto">
          <table class="odoo-table">
            <thead>
              <tr>
                <th>Hall Ticket No.</th>
                <th>Student</th>
                <th>Section / Roll</th>
                <th class="text-center">Attendance</th>
                <th class="text-center">Fee Status</th>
                <th class="text-right">Balance Due</th>
                <th class="text-center">Hall Ticket Access</th>
                <th class="text-right">Admin Override</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="!filteredStudents.length">
                <td colspan="8" class="py-8 text-center text-xs text-gray-500">No students match the current filter.</td>
              </tr>
              <tr v-for="st in filteredStudents" :key="st.student">
                <td class="font-mono text-xs font-semibold text-brand">{{ st.hall_ticket_no }}</td>
                <td>
<div class="flex items-center gap-3">
                  <PersonAvatar :name="st.student_name" />
                  <div class="min-w-0"><div class="font-semibold text-gray-900 text-xs">{{ st.student_name }}</div>
                  <div class="text-2xs text-gray-400 font-mono">{{ st.student }}</div>
                  </div>
                  </div>
                </td>
                <td class="text-xs text-gray-700">{{ st.section || '—' }} <span v-if="st.roll_number" class="text-gray-400">· #{{ st.roll_number }}</span></td>
                <td class="text-center text-xs font-semibold tabular-nums" :class="(st.attendance_pct ?? 100) < (activeProgram.config.min_attendance_pct || 75) ? 'text-rose-600' : 'text-emerald-700'">
                  {{ st.attendance_pct ?? 100 }}%
                </td>
                <td class="text-center">
                  <span class="odoo-pill" :class="feePillClass(st.fee_status)">
                    {{ st.fee_status }}
                  </span>
                </td>
                <td class="text-right text-xs font-semibold tabular-nums" :class="st.outstanding_amount > 0 ? 'text-rose-600' : 'text-gray-400'">
                  ₹{{ Number(st.outstanding_amount || 0).toLocaleString('en-IN') }}
                </td>
                <td class="text-center">
                  <span v-if="st.can_download" class="odoo-pill odoo-pill-success">
                    {{ st.is_paid ? 'Ready' : 'Allowed (Override)' }}
                  </span>
                  <span v-else-if="activeProgram.config.released && !st.eligible" class="odoo-pill odoo-pill-danger">
                    Blocked — Fees Due
                  </span>
                  <span v-else class="odoo-pill bg-gray-100 text-gray-600">
                    {{ st.eligible ? 'Eligible (Draft)' : 'Pending Fees (Draft)' }}
                  </span>
                </td>
                <td class="text-right">
                  <span v-if="st.is_paid" class="text-2xs text-emerald-700 font-medium">Auto (Paid)</span>
                  <span v-else-if="st.class_override && !st.admin_override" class="text-2xs text-tide font-medium">Class Override ON</span>
                  <button
                    v-else-if="!st.admin_override"
                    type="button"
                    @click="toggleStudentOverride(st, true)"
                    class="odoo-btn-primary !py-1 !px-2.5 !text-2xs"
                  >
                    Allow Unpaid
                  </button>
                  <button
                    v-else
                    type="button"
                    @click="toggleStudentOverride(st, false)"
                    class="rounded-md border border-rose-200 bg-rose-50 px-2.5 py-1 text-2xs font-semibold text-rose-700 hover:bg-rose-100"
                  >
                    Revoke Override
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import PersonAvatar from '@/components/PersonAvatar.vue'
import StatCard from '@/components/StatCard.vue'
import { computed, onMounted, reactive, ref } from 'vue'
import { Clock, Save, Send, Users, CheckCircle2, AlertTriangle, Ticket } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const data = ref({ programs: [] })
const selectedProgram = ref('')
const studentSearch = ref('')
const feeFilter = ref('All')
const error = ref('')
const toast = ref('')
const saving = ref(false)
const releasing = ref(false)

const form = reactive({
  exam_title: '',
  session_label: 'Morning',
  start_time: '09:30',
  end_time: '12:30',
  venue: '',
  instructionsText: '',
  exam_schedule: [],
})

const activeProgram = computed(() =>
  (data.value.programs || []).find((p) => p.program === selectedProgram.value) || null
)

const filteredStudents = computed(() => {
  const list = activeProgram.value?.students || []
  const q = studentSearch.value.trim().toLowerCase()
  return list.filter((st) => {
    if (feeFilter.value === 'Paid' && !st.is_paid) return false
    if (feeFilter.value === 'Unpaid' && st.is_paid) return false
    if (feeFilter.value === 'Override' && !st.admin_override) return false
    if (q) {
      const hay = `${st.student_name} ${st.student} ${st.section} ${st.hall_ticket_no}`.toLowerCase()
      if (!hay.includes(q)) return false
    }
    return true
  })
})

function syncFormFromActive() {
  const cfg = activeProgram.value?.config
  if (!cfg) return
  form.exam_title = cfg.exam_title || ''
  form.session_label = cfg.session_label || 'Morning'
  form.start_time = cfg.start_time || '09:30'
  form.end_time = cfg.end_time || '12:30'
  form.venue = cfg.venue || 'Main Examination Block'
  form.instructionsText = (cfg.instructions || []).join('\n')
  form.exam_schedule = (cfg.exam_schedule || []).map((r) => ({ ...r }))
  sessionSlot = slotLabel(form.start_time, form.end_time)
}

function selectProgram(prog) {
  selectedProgram.value = prog
  syncFormFromActive()
}

function applyDefaultSessionTime() {
  if (form.session_label === 'Afternoon') {
    form.start_time = '13:30'
    form.end_time = '16:30'
  } else {
    form.start_time = '09:30'
    form.end_time = '12:30'
  }
  moveScheduleToSession()
}

const slotLabel = (start, end) => `${format12h(start)} – ${format12h(end)}`
const STANDARD_SLOTS = [slotLabel('09:30', '12:30'), slotLabel('13:30', '16:30')]
let sessionSlot = ''

// Exam rows on the session's own time move with it. Times typed by hand stay as they are.
function moveScheduleToSession() {
  if (!form.start_time || !form.end_time) return
  const slot = slotLabel(form.start_time, form.end_time)
  for (const row of form.exam_schedule) {
    if (!row.time_slot || row.time_slot === sessionSlot || STANDARD_SLOTS.includes(row.time_slot)) row.time_slot = slot
  }
  sessionSlot = slot
}

function addScheduleRow() {
  const slot = slotLabel(form.start_time, form.end_time)
  form.exam_schedule.push({ course: '', date: '', time_slot: slot, room: 'Main Exam Hall' })
}

function format12h(t) {
  if (!t) return ''
  const [h, m] = t.split(':').map(Number)
  const suffix = h < 12 ? 'AM' : 'PM'
  const h12 = h % 12 || 12
  return `${String(h12).padStart(2, '0')}:${String(m || 0).padStart(2, '0')} ${suffix}`
}

function feePillClass(st) {
  if (st === 'Paid') return 'odoo-pill-success'
  if (st === 'Overdue') return 'odoo-pill-danger'
  if (st === 'Not Paid') return 'odoo-pill-warning'
  return 'bg-gray-100 text-gray-600'
}

async function loadData(keepSelection = true) {
  error.value = ''
  try {
    data.value = await portalCall('get_admin_hall_tickets')
    if (!keepSelection || !selectedProgram.value || !activeProgram.value) {
      selectedProgram.value = data.value.programs?.[0]?.program || ''
    }
    syncFormFromActive()
  } catch (err) {
    error.value = err.message || 'Failed to load hall tickets'
  }
}

async function saveConfig() {
  if (!selectedProgram.value) return
  saving.value = true
  error.value = ''
  try {
    await portalCall('save_hall_ticket_config', {
      program: selectedProgram.value,
      exam_title: form.exam_title,
      session_label: form.session_label,
      start_time: form.start_time,
      end_time: form.end_time,
      venue: form.venue,
      instructions: form.instructionsText.split('\n').map((l) => l.trim()).filter(Boolean),
      exam_schedule: form.exam_schedule,
    })
    toast.value = `Saved hall ticket settings & schedule for ${selectedProgram.value}.`
    await loadData(true)
  } catch (err) {
    error.value = err.message || 'Failed to save hall ticket settings'
  } finally {
    saving.value = false
  }
}

async function setReleased(released) {
  if (!selectedProgram.value) return
  releasing.value = true
  error.value = ''
  try {
    await portalCall('release_hall_ticket', {
      program: selectedProgram.value,
      released: released ? 1 : 0,
    })
    toast.value = released
      ? `Hall tickets RELEASED for ${selectedProgram.value}. Eligible students can now download them.`
      : `Hall tickets unreleased for ${selectedProgram.value}.`
    await loadData(true)
  } catch (err) {
    error.value = err.message || 'Failed to update release status'
  } finally {
    releasing.value = false
  }
}

async function toggleClassAllowUnpaid(checked) {
  if (!selectedProgram.value) return
  error.value = ''
  try {
    await portalCall('release_hall_ticket', {
      program: selectedProgram.value,
      released: activeProgram.value.config.released ? 1 : 0,
      allow_unpaid: checked ? 1 : 0,
    })
    toast.value = checked
      ? `Unpaid students in ${selectedProgram.value} are now ALLOWED to download hall tickets.`
      : `Unpaid fee restriction restored for ${selectedProgram.value}.`
    await loadData(true)
  } catch (err) {
    error.value = err.message || 'Failed to update unpaid override'
  }
}

async function toggleAttendanceGate(checked) {
  if (!selectedProgram.value) return
  error.value = ''
  try {
    await portalCall('release_hall_ticket', {
      program: selectedProgram.value,
      released: activeProgram.value.config.released ? 1 : 0,
      enforce_attendance: checked ? 1 : 0,
      min_attendance_pct: 75,
    })
    toast.value = checked
      ? `Attendance requirement (≥75%) ENABLED for ${selectedProgram.value} hall tickets.`
      : `Attendance requirement disabled for ${selectedProgram.value} hall tickets.`
    await loadData(true)
  } catch (err) {
    error.value = err.message || 'Failed to update attendance rule'
  }
}

async function toggleStudentOverride(st, allow) {
  error.value = ''
  try {
    await portalCall('set_student_hall_ticket_override', {
      program: selectedProgram.value,
      student: st.student,
      allow: allow ? 1 : 0,
    })
    toast.value = allow
      ? `Allowed ${st.student_name} to download hall ticket (unpaid override).`
      : `Revoked override for ${st.student_name}.`
    await loadData(true)
  } catch (err) {
    error.value = err.message || 'Failed to update student override'
  }
}

onMounted(() => loadData(false))
</script>
