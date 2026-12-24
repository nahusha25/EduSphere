<template>
  <div class="space-y-5">
    <OdooControlPanel
      title="Attendance & Leaves"
      breadcrumb="Attendance"
      subtitle="Monthly attendance heatmap, course breakdown, and leave applications."
    />
    <!-- Low Attendance Alert -->
    <div
      v-if="summary.overall?.low_attendance"
      class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3.5 text-sm text-rose-800 flex items-start gap-3 shadow-sm"
    >
      <AlertTriangle class="h-5 w-5 text-rose-600 shrink-0 mt-0.5" />
      <div>
        <div class="font-bold">Low Attendance Warning ({{ summary.overall.percentage }}%)</div>
        <div class="text-xs text-rose-700 mt-0.5">
          Your overall attendance is below the required <strong>75%</strong> minimum threshold. Please attend upcoming classes regularly.
        </div>
      </div>
    </div>

    <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
      {{ error }}
    </div>

    <div v-if="feedback" class="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm text-emerald-800 flex items-center gap-2">
      <CheckCircle2 class="h-4 w-4 text-emerald-600 shrink-0" />
      <span>{{ feedback }}</span>
    </div>

    <!-- Where the student stands against the 75% rule -->
    <div v-if="summary.overall?.total" class="odoo-card p-5 sm:p-6 flex flex-col sm:flex-row sm:items-center gap-6">
      <RingGauge :percent="summary.overall.percentage" :size="132" :color="standing.ok ? '#0E9F6E' : '#E0364F'">
        <span class="text-center">
          <span class="block font-display text-2xl font-bold text-gray-900"><CountUp :value="summary.overall.percentage" suffix="%" /></span>
          <span class="block text-xs text-gray-500">overall</span>
        </span>
      </RingGauge>
      <div class="flex-1 min-w-0">
        <h2 class="text-xl font-bold text-gray-900">{{ standing.title }}</h2>
        <p class="mt-1.5 text-sm text-gray-600 max-w-xl">{{ standing.detail }}</p>
        <div class="relative mt-5 mb-7 h-2.5 rounded-full bg-gray-100 max-w-xl">
          <div class="h-full rounded-full transition-all duration-700" :class="standing.ok ? 'bg-emerald-600' : 'bg-rose-500'" :style="{ width: `${summary.overall.percentage}%` }" />
          <span class="absolute -top-1 h-[18px] w-0.5 bg-gray-700" style="left: 75%" />
          <span class="absolute top-5 -translate-x-1/2 text-2xs text-gray-600 whitespace-nowrap" style="left: 75%">75% needed</span>
        </div>
      </div>
    </div>

    <!-- KPI Strip -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <StatCard :icon="CheckCircle2" label="Present" :value="summary.overall?.present ?? 0" tone="good" :hint="`Out of ${$plural(summary.overall?.total, 'session')}`" />
      <StatCard :icon="XCircle" label="Absent" :value="summary.overall?.absent ?? 0" tone="bad" :hint="'Unexcused absences'" />
      <StatCard :icon="CalendarOff" label="On leave" :value="summary.overall?.leave ?? 0" tone="warn" :hint="'Approved leave'" />
    </div>

    <!-- Calendar + Day Detail & Breakdown -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <!-- Monthly Attendance Calendar -->
      <div class="lg:col-span-2 bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <div>
            <h3 class="text-sm font-semibold text-slate-900">Monthly Attendance Calendar</h3>
            <p class="text-2xs text-slate-500">Click any day tile to inspect attendance details</p>
          </div>
          <div class="flex items-center gap-2">
            <button
              type="button"
              @click="shiftMonth(-1)"
              class="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 hover:bg-slate-100"
            >
              <ChevronLeft class="h-4 w-4" />
            </button>
            <span class="text-xs font-semibold text-slate-800 min-w-[110px] text-center">{{ monthLabel }}</span>
            <button
              type="button"
              @click="shiftMonth(1)"
              class="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-600 hover:bg-slate-100"
            >
              <ChevronRight class="h-4 w-4" />
            </button>
          </div>
        </div>

        <div class="p-4">
          <div class="grid grid-cols-7 gap-1.5 text-center text-2xs font-semibold text-slate-500 mb-2">
            <div v-for="d in ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']" :key="d">{{ d }}</div>
          </div>

          <div class="grid grid-cols-7 gap-1.5">
            <div v-for="blank in leadingBlanks" :key="'b-' + blank" class="h-12 rounded-lg bg-transparent" />
            <button
              v-for="day in summary.calendar"
              :key="day.date"
              type="button"
              @click="selectedDay = day"
              class="h-12 rounded-lg border text-left p-1.5 flex flex-col justify-between transition"
              :class="[dayTileClass(day.status), selectedDay?.date === day.date ? 'ring-2 ring-indigo-500' : '']"
            >
              <span class="text-xs font-bold leading-none">{{ day.day }}</span>
              <span class="text-3xs font-semibold leading-none truncate">
                {{ shortDayStatus(day.status) }}
              </span>
            </button>
          </div>

          <!-- Legend -->
          <div class="mt-4 pt-3 border-t border-slate-100 flex flex-wrap items-center gap-4 text-xs text-slate-600">
            <span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-emerald-500" /> Present</span>
            <span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-rose-500" /> Absent</span>
            <span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-amber-400" /> Leave</span>
            <span class="inline-flex items-center gap-1.5"><span class="h-3 w-3 rounded bg-slate-200" /> Weekend / No Class</span>
          </div>
        </div>
      </div>

      <!-- Right Column: Selected Day + Breakdown -->
      <div class="space-y-4">
        <div class="bg-white border border-slate-200/80 rounded-xl p-4 shadow-sm">
          <h4 class="text-xs font-semibold text-slate-500">Day Details</h4>
          <div v-if="selectedDay" class="mt-2 space-y-2">
            <div class="flex items-center justify-between">
              <span class="text-sm font-bold text-slate-900">{{ $date(selectedDay.date) }}</span>
              <span class="rounded-full px-2.5 py-0.5 text-xs font-semibold" :class="dayBadgeClass(selectedDay.status)">
                {{ selectedDay.status }}
              </span>
            </div>
            <div v-if="selectedDay.records?.length" class="space-y-1.5 pt-1">
              <div
                v-for="rec in selectedDay.records"
                :key="rec.name"
                class="rounded-lg bg-slate-50 border border-slate-200/70 px-3 py-2 text-xs flex items-center justify-between"
              >
                <div>
                  <div class="font-semibold text-slate-800">{{ rec.course_name }}</div>
                  <div class="text-2xs text-slate-500">{{ rec.student_group }}</div>
                </div>
                <span class="font-semibold" :class="rec.status === 'Present' ? 'text-emerald-700' : rec.status === 'Absent' ? 'text-rose-700' : 'text-amber-700'">
                  {{ rec.status }}
                </span>
              </div>
            </div>
            <p v-else class="text-xs text-slate-500">No attendance records logged for this date.</p>
          </div>
          <p v-else class="mt-2 text-xs text-slate-500">Select a date on the calendar to view records.</p>
        </div>

        <div class="bg-white border border-slate-200/80 rounded-xl p-4 shadow-sm">
          <h4 class="text-xs font-semibold text-slate-500 mb-3">Subject / Section Breakdown</h4>
          <div v-if="summary.breakdown?.length" class="space-y-3">
            <div v-for="item in summary.breakdown" :key="item.key" class="space-y-1">
              <div class="flex items-center justify-between text-xs">
                <span class="font-semibold text-slate-800 truncate pr-2">{{ item.label }}</span>
                <span class="font-bold" :class="item.percentage < 75 ? 'text-rose-600' : 'text-emerald-600'">
                  {{ item.percentage }}%
                </span>
              </div>
              <div class="h-1.5 w-full rounded-full bg-slate-100 overflow-hidden">
                <div
                  class="h-full rounded-full"
                  :class="item.percentage < 75 ? 'bg-rose-500' : 'bg-emerald-500'"
                  :style="{ width: `${Math.min(100, item.percentage)}%` }"
                />
              </div>
              <div class="text-2xs text-slate-500">
                {{ item.present }}/{{ item.total }} present · {{ item.absent }} absent · {{ item.leave }} leave
              </div>
            </div>
          </div>
          <p v-else class="text-xs text-slate-500">No attendance history yet.</p>
        </div>
      </div>
    </div>

    <!-- My Leave Applications -->
    <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
      <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
        <div>
          <h3 class="text-sm font-semibold text-slate-900">My Leave Applications</h3>
          <p class="text-xs text-slate-500">Track your leave requests or submit a new application</p>
        </div>
        <button
          type="button"
          @click="showModal = true"
          class="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition"
        >
          <Plus class="h-3.5 w-3.5" />
          Apply for Leave
        </button>
      </div>

      <SkeletonRows v-if="leavesLoading" />

      <div v-else-if="!leaves.length" class="p-8 text-center text-sm text-slate-500">
        You haven't submitted any leave applications yet.
      </div>

      <div v-else class="overflow-x-auto">
        <table class="min-w-full divide-y divide-slate-200 text-sm">
          <thead class="bg-slate-50/70">
            <tr>
              <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Dates</th>
              <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Days</th>
              <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Reason</th>
              <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Status</th>
              <th class="px-4 py-3 text-right text-xs font-semibold text-slate-500">Action</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100 bg-white">
            <tr v-for="lv in leaves" :key="lv.name">
              <td class="px-4 py-3 text-xs font-semibold text-slate-800">{{ $date(lv.from_date) }} → {{ $date(lv.to_date) }}</td>
              <td class="px-4 py-3 text-xs text-slate-600">{{ lv.total_leave_days }}</td>
              <td class="px-4 py-3 text-xs text-slate-700 max-w-md">{{ lv.reason }}</td>
              <td class="px-4 py-3">
                <span class="rounded-full px-2.5 py-0.5 text-xs font-semibold" :class="leaveBadge(lv.status)">
                  {{ lv.status }}
                </span>
              </td>
              <td class="px-4 py-3 text-right">
                <button
                  v-if="lv.status === 'Pending'"
                  type="button"
                  :disabled="busyLeave === lv.name"
                  @click="withdrawLeave(lv)"
                  class="rounded-lg border border-rose-200 bg-rose-50 hover:bg-rose-100 disabled:opacity-50 px-3 py-1 text-xs font-semibold text-rose-700 transition"
                >
                  Withdraw
                </button>
                <span v-else class="text-xs text-slate-400">—</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Apply for Leave Modal -->
    <div v-if="showModal" class="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 modal-scrim p-4">
      <div class="w-full max-w-md rounded-2xl bg-white shadow-xl border border-slate-200 overflow-hidden">
        <div class="px-5 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <h3 class="text-sm font-bold text-slate-900">Apply for Leave</h3>
          <button type="button" @click="showModal = false" class="text-slate-400 hover:text-slate-600">
            <X class="h-4 w-4" />
          </button>
        </div>

        <form @submit.prevent="submitLeave" class="p-5 space-y-4">
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block text-xs font-semibold text-slate-600 mb-1">From Date</label>
              <input
                v-model="form.from_date"
                type="date"
                required
                class="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
            <div>
              <label class="block text-xs font-semibold text-slate-600 mb-1">To Date</label>
              <input
                v-model="form.to_date"
                type="date"
                required
                class="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-600 mb-1">Reason</label>
            <textarea
              v-model="form.reason"
              rows="3"
              required
              placeholder="Briefly explain the reason for your leave..."
              class="w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div class="flex items-center justify-end gap-2 pt-2">
            <button
              type="button"
              @click="showModal = false"
              class="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              :disabled="submittingLeave"
              class="rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white"
            >
              {{ submittingLeave ? 'Submitting...' : 'Submit Application' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import SkeletonRows from '@/components/SkeletonRows.vue'
import StatCard from '@/components/StatCard.vue'
import RingGauge from '@/components/RingGauge.vue'
import CountUp from '@/components/CountUp.vue'
import { plural } from '@/lib/format'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { portalCall } from '@/lib/api'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'
import { AlertTriangle, CheckCircle2, ChevronLeft, ChevronRight, Plus, X, XCircle, CalendarOff } from 'lucide-vue-next'

const now = new Date()
const currentYear = ref(now.getFullYear())
const currentMonth = ref(now.getMonth() + 1)

const summary = ref({ overall: {}, calendar: [], breakdown: [] })
const selectedDay = ref(null)

const leaves = ref([])
const leavesLoading = ref(true)
const showModal = ref(false)
const submittingLeave = ref(false)
const busyLeave = ref('')
const error = ref('')
const feedback = ref('')

const todayStr = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
const form = ref({
  from_date: todayStr,
  to_date: todayStr,
  reason: '',
})

const monthLabel = computed(() => {
  const dt = new Date(currentYear.value, currentMonth.value - 1, 1)
  return dt.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
})

// How far above or below the 75% rule the student is, counted in sessions
const standing = computed(() => {
  const { present = 0, total = 0, percentage = 0 } = summary.value.overall || {}
  if (present >= total * 0.75) {
    const spare = Math.floor(present / 0.75 - total)
    return {
      ok: true,
      title: percentage >= 90 ? 'Excellent attendance' : 'You are on track',
      detail: spare
        ? `You can miss ${plural(spare, 'more session')} and still be at 75% or above.`
        : 'You are right at the limit. Missing the next session would take you below 75%.',
    }
  }
  return {
    ok: false,
    title: 'Attendance is below the minimum',
    detail: `Attend the next ${plural(3 * total - 4 * present, 'session')} without a break to get back to 75%.`,
  }
})

const leadingBlanks = computed(() => {
  if (!summary.value.calendar?.length) return 0
  return summary.value.calendar[0].weekday
})

function dayTileClass(status) {
  if (status === 'Present') return 'bg-emerald-50 border-emerald-200 text-emerald-900 hover:bg-emerald-100'
  if (status === 'Absent') return 'bg-rose-50 border-rose-200 text-rose-900 hover:bg-rose-100'
  if (status === 'Leave') return 'bg-amber-50 border-amber-200 text-amber-900 hover:bg-amber-100'
  return 'bg-slate-50 border-slate-200/70 text-slate-500 hover:bg-slate-100'
}

function dayBadgeClass(status) {
  if (status === 'Present') return 'bg-emerald-100 text-emerald-800'
  if (status === 'Absent') return 'bg-rose-100 text-rose-800'
  if (status === 'Leave') return 'bg-amber-100 text-amber-800'
  return 'bg-slate-100 text-slate-600'
}

function shortDayStatus(status) {
  if (status === 'Present') return 'Present'
  if (status === 'Absent') return 'Absent'
  if (status === 'Leave') return 'Leave'
  return '—'
}

function leaveBadge(status) {
  if (status === 'Approved') return 'bg-emerald-50 text-emerald-700 border border-emerald-200'
  if (status === 'Rejected') return 'bg-rose-50 text-rose-700 border border-rose-200'
  if (status === 'Cancelled') return 'bg-slate-100 text-slate-600 border border-slate-200'
  return 'bg-amber-50 text-amber-700 border border-amber-200'
}

async function loadSummary() {
  error.value = ''
  try {
    const res = await portalCall('get_student_attendance_summary', {
      month: currentMonth.value,
      year: currentYear.value,
    })
    summary.value = res
    if (res.calendar?.length) {
      const todayTile = res.calendar.find((d) => d.date === todayStr)
      selectedDay.value = todayTile || res.calendar[res.calendar.length - 1]
    }
  } catch (err) {
    error.value = err.message || 'Failed to load attendance summary'
  }
}

async function loadLeaves() {
  leavesLoading.value = true
  try {
    const res = await portalCall('get_student_leaves')
    leaves.value = res.leaves || []
  } catch (err) {
    error.value = err.message || 'Failed to load leave applications'
  } finally {
    leavesLoading.value = false
  }
}

function shiftMonth(delta) {
  let m = currentMonth.value + delta
  let y = currentYear.value
  if (m < 1) {
    m = 12
    y -= 1
  } else if (m > 12) {
    m = 1
    y += 1
  }
  currentMonth.value = m
  currentYear.value = y
  loadSummary()
}

async function submitLeave() {
  submittingLeave.value = true
  error.value = ''
  feedback.value = ''
  try {
    const res = await portalCall('submit_student_leave', form.value)
    showModal.value = false
    form.value.reason = ''
    feedback.value = `Leave application ${res.name} submitted and awaiting approval.`
    await loadLeaves()
  } catch (err) {
    error.value = err.message || 'Failed to submit leave application'
  } finally {
    submittingLeave.value = false
  }
}

async function withdrawLeave(lv) {
  busyLeave.value = lv.name
  error.value = ''
  feedback.value = ''
  try {
    await portalCall('cancel_student_leave', { name: lv.name })
    feedback.value = `Leave application ${lv.name} withdrawn.`
    await loadLeaves()
  } catch (err) {
    error.value = err.message || 'Failed to withdraw leave application'
  } finally {
    busyLeave.value = ''
  }
}

function handleVisibilityChange() {
  if (document.visibilityState === 'visible') {
    loadSummary()
    loadLeaves()
  }
}

onMounted(() => {
  loadSummary()
  loadLeaves()
  document.addEventListener('visibilitychange', handleVisibilityChange)
})

onUnmounted(() => {
  document.removeEventListener('visibilitychange', handleVisibilityChange)
})
</script>
