<template>
  <div class="space-y-4">
    <OdooControlPanel
      title="Mark Attendance"
      breadcrumb="Attendance"
      subtitle="Select a date, section, or scheduled class session to record Student Attendance."
      :record-count="`${$plural(roster.length, 'student')}`"
    >
      <template #primary-action>
        <button
          type="button"
          @click="submitAttendance"
          :disabled="submitting || isBlocked || !roster.length"
          class="odoo-btn-primary"
        >
          <Loader2 v-if="submitting" class="h-3.5 w-3.5 animate-spin" />
          <Save v-else class="h-3.5 w-3.5" />
          {{ submitting ? 'Submitting...' : rosterData.already_submitted ? 'Update Attendance' : 'Submit Attendance' }}
        </button>
      </template>

      <template #actions>
        <router-link to="/teacher/timetable" class="odoo-btn-secondary">
          <Calendar class="h-3.5 w-3.5" />
          <span class="hidden sm:inline">Back to Timetable</span>
        </router-link>
      </template>
    </OdooControlPanel>

    <!-- Filters Bar -->
    <div class="odoo-card p-4 grid grid-cols-1 md:grid-cols-3 gap-4">
      <div>
        <label class="block text-xs font-semibold text-gray-600 mb-1">Date</label>
        <input v-model="selectedDate" type="date" :max="localDateStr()" @change="onDateChange" class="odoo-input" />
      </div>

      <div>
        <label class="block text-xs font-semibold text-gray-600 mb-1">Section (Student Group)</label>
        <select v-model="selectedGroup" @change="onGroupChange" class="odoo-input">
          <option v-for="sec in options.sections" :key="sec.name" :value="sec.name">
            {{ sec.student_group_name }} ({{ sec.program }})
          </option>
        </select>
      </div>

      <div>
        <label class="block text-xs font-semibold text-gray-600 mb-1">Class Session (Optional)</label>
        <select v-model="selectedSchedule" @change="loadRoster" class="odoo-input">
          <option value="">Section-level Attendance (Full Day)</option>
          <option v-for="cs in filteredSchedules" :key="cs.name" :value="cs.name">
            {{ cs.from_time }}–{{ cs.to_time }} · {{ cs.course_name }} ({{ cs.student_group }}){{ cs.attendance_marked ? ' · Marked' : '' }}
          </option>
        </select>
      </div>
    </div>

    <!-- Status Banners -->
    <div v-if="rosterData.is_frozen" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-800 flex items-center gap-2.5">
      <Lock class="h-4 w-4 shrink-0 text-rose-600" />
      <span>
        Attendance is frozen on or before <strong>{{ $date(rosterData.freeze_date) }}</strong>. Edits are blocked for this date.
      </span>
    </div>

    <div v-else-if="rosterData.is_future" class="rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 text-sm text-amber-800 flex items-center gap-2.5">
      <AlertTriangle class="h-4 w-4 shrink-0 text-amber-600" />
      <span>Attendance cannot be marked for a future date.</span>
    </div>
    <div v-else-if="rosterData.is_holiday" class="rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 text-sm text-amber-800 flex items-center gap-2.5">
      <AlertTriangle class="h-4 w-4 shrink-0 text-amber-600" />
      <span>
        <strong>{{ $date(rosterData.date) }}</strong> is marked as a holiday in the institution Holiday List. Attendance cannot be submitted for holidays.
      </span>
    </div>

    <div v-else-if="rosterData.already_submitted" class="rounded-xl bg-indigo-50 border border-indigo-200 px-4 py-3 text-sm text-indigo-800 flex items-center gap-2.5">
      <CheckCircle2 class="h-4 w-4 shrink-0 text-indigo-600" />
      <span>
        Attendance has already been submitted for <strong>{{ rosterData.student_group }}</strong> on <strong>{{ $date(rosterData.date) }}</strong>
        ({{ rosterData.submitted_count }} records). You can update statuses below and re-submit.
      </span>
    </div>

    <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
      {{ error }}
    </div>

    <div v-if="successMsg" class="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm text-emerald-800 flex items-center gap-2">
      <CheckCircle2 class="h-4 w-4 text-emerald-600 shrink-0" />
      <span>{{ successMsg }}</span>
    </div>

    <!-- Quick Action Toolbar & Roster -->
    <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
      <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-2">
          <button
            type="button"
            @click="markAll('Present')"
            :disabled="isBlocked || !roster.length"
            class="rounded-lg border border-emerald-200 bg-emerald-50 hover:bg-emerald-100 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-emerald-800 transition"
          >
            Mark All Present
          </button>
          <button
            type="button"
            @click="markAll('Absent')"
            :disabled="isBlocked || !roster.length"
            class="rounded-lg border border-rose-200 bg-rose-50 hover:bg-rose-100 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-rose-800 transition"
          >
            Mark All Absent
          </button>
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <span
            v-if="rosterData.already_submitted"
            class="rounded-full bg-emerald-100 border border-emerald-300 px-2.5 py-1 text-xs font-semibold text-emerald-800"
          >
            ✓ Marked
          </span>
          <span class="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-1 text-xs font-semibold text-emerald-700">
            Present: {{ counts.Present }}
          </span>
          <span class="rounded-full bg-rose-50 border border-rose-200 px-2.5 py-1 text-xs font-semibold text-rose-700">
            Absent: {{ counts.Absent }}
          </span>
          <span class="rounded-full bg-amber-50 border border-amber-200 px-2.5 py-1 text-xs font-semibold text-amber-700">
            On Leave: {{ counts.Leave }}
          </span>
          <button
            type="button"
            @click="submitAttendance"
            :disabled="submitting || isBlocked || !roster.length"
            class="ml-2 inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white shadow-sm transition"
          >
            <Loader2 v-if="submitting" class="h-3.5 w-3.5 animate-spin" />
            <Save v-else class="h-3.5 w-3.5" />
            {{ submitting ? 'Submitting...' : rosterData.already_submitted ? 'Update Attendance' : 'Submit Attendance' }}
          </button>
        </div>
      </div>

      <SkeletonRows v-if="loading" />

      <div v-else-if="!roster.length" class="p-10 text-center text-sm text-slate-500">
        No active students found in this section.
      </div>

      <div v-else class="overflow-x-auto max-h-[600px] overflow-y-auto">
        <table class="odoo-table">
          <thead class="sticky top-0 z-10">
            <tr>
              <th class="w-20">Roll No.</th>
              <th>Student Name</th>
              <th>Student ID</th>
              <th>Leave Status</th>
              <th class="text-right">Attendance</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in roster" :key="row.student">
              <td class="font-mono text-xs text-gray-600 tabular-nums">{{ row.roll_number || '—' }}</td>
              <td class="font-semibold text-gray-900"><span class="flex items-center gap-3"><PersonAvatar :name="row.student_name" />{{ row.student_name }}</span></td>
              <td class="font-mono text-xs text-gray-500">{{ row.student }}</td>
              <td class="px-4 py-3">
                <span
                  v-if="row.approved_leave"
                  class="inline-flex items-center gap-1 rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-xs font-semibold text-amber-800"
                  :title="row.approved_leave.reason"
                >
                  <Lock class="h-3 w-3" />
                  Approved Leave
                </span>
                <span v-else class="text-xs text-slate-400">—</span>
              </td>
              <td class="px-4 py-3 text-right">
                <div class="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                  <button
                    v-for="opt in ['Present', 'Absent', 'Leave']"
                    :key="opt"
                    type="button"
                    :disabled="isBlocked"
                    @click="row.status = opt"
                    class="rounded-md px-3 py-1 text-xs font-semibold transition"
                    :class="segmentClass(row.status, opt)"
                  >
                    {{ opt }}
                  </button>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import PersonAvatar from '@/components/PersonAvatar.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { portalCall } from '@/lib/api'
import { localDateStr } from '@/lib/dates'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'
import { Calendar, Lock, AlertTriangle, CheckCircle2, Loader2, Save } from 'lucide-vue-next'

const route = useRoute()

const loading = ref(true)
const submitting = ref(false)
const error = ref('')
const successMsg = ref('')

const options = ref({ sections: [], schedules: [] })
const selectedDate = ref(localDateStr())
const selectedGroup = ref('')
const selectedSchedule = ref('')

const rosterData = ref({
  already_submitted: false,
  submitted_count: 0,
  is_frozen: false,
  freeze_date: '',
  is_holiday: false,
})
const roster = ref([])

const filteredSchedules = computed(() => {
  if (!selectedGroup.value) return options.value.schedules || []
  return (options.value.schedules || []).filter((s) => s.student_group === selectedGroup.value)
})

const isBlocked = computed(() => Boolean(rosterData.value.is_frozen || rosterData.value.is_holiday || rosterData.value.is_future))

const counts = computed(() => {
  const c = { Present: 0, Absent: 0, Leave: 0 }
  for (const r of roster.value) {
    if (c[r.status] !== undefined) c[r.status] += 1
  }
  return c
})

function segmentClass(current, option) {
  if (current !== option) return 'text-slate-600 hover:text-slate-900'
  if (option === 'Present') return 'bg-emerald-600 text-white shadow-xs'
  if (option === 'Absent') return 'bg-rose-600 text-white shadow-xs'
  return 'bg-amber-500 text-white shadow-xs'
}

async function loadOptions(scheduleParam = '') {
  error.value = ''
  try {
    const res = await portalCall('get_teacher_attendance_options', {
      date: selectedDate.value,
      schedule: scheduleParam || undefined,
    })
    options.value = {
      sections: res.sections || [],
      schedules: res.schedules || [],
    }
    selectedDate.value = res.date || selectedDate.value
    if (res.selected_student_group && (!selectedGroup.value || scheduleParam)) {
      selectedGroup.value = res.selected_student_group
    } else if (!selectedGroup.value && options.value.sections.length) {
      selectedGroup.value = options.value.sections[0].name
    }
    if (scheduleParam && res.selected_schedule) {
      selectedSchedule.value = res.selected_schedule
    } else if (!filteredSchedules.value.some((s) => s.name === selectedSchedule.value)) {
      selectedSchedule.value = ''
    }
  } catch (err) {
    error.value = err.message || 'Failed to load attendance options'
  }
}

async function loadRoster() {
  if (!selectedGroup.value && !selectedSchedule.value) {
    loading.value = false
    return
  }
  loading.value = true
  error.value = ''
  successMsg.value = ''
  try {
    const res = await portalCall('get_attendance_roster', {
      student_group: selectedGroup.value,
      date: selectedDate.value,
      course_schedule: selectedSchedule.value || undefined,
    })
    rosterData.value = res
    roster.value = res.roster || []
  } catch (err) {
    error.value = err.message || 'Failed to load roster'
    roster.value = []
  } finally {
    loading.value = false
  }
}

async function onDateChange() {
  selectedSchedule.value = ''
  await loadOptions()
  await loadRoster()
}

async function onGroupChange() {
  selectedSchedule.value = ''
  await loadRoster()
}

function markAll(status) {
  for (const r of roster.value) {
    if (!r.approved_leave) {
      r.status = status
    }
  }
}

async function submitAttendance() {
  submitting.value = true
  error.value = ''
  successMsg.value = ''
  try {
    const entries = roster.value.map((r) => ({ student: r.student, status: r.status }))
    const res = await portalCall('mark_batch_attendance', {
      student_group: selectedGroup.value,
      date: selectedDate.value,
      course_schedule: selectedSchedule.value || undefined,
      entries,
    })
    successMsg.value = `Attendance marked for ${res.student_group} on ${res.date}: ${res.present} Present, ${res.absent} Absent, ${res.leave} Leave.`
    await Promise.all([loadOptions(), loadRoster()])
  } catch (err) {
    error.value = err.message || 'Failed to submit attendance'
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  const scheduleParam = typeof route.query.schedule === 'string' ? route.query.schedule : ''
  await loadOptions(scheduleParam)
  await loadRoster()
})
</script>
