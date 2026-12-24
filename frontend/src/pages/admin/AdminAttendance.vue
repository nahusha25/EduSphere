<template>
  <div class="space-y-4">
    <OdooControlPanel
      title="Campus Attendance & Defaulters"
      breadcrumb="Attendance"
      subtitle="Monitor daily attendance across sections, track defaulters, and manage campus leave requests."
    >
      <template v-if="activeTab === 'defaulters'" #actions>
        <button
          type="button"
          @click="downloadCsv"
          :disabled="exporting || !overview.defaulters?.length"
          class="odoo-btn-secondary"
        >
          <Download class="h-3.5 w-3.5" />
          {{ exporting ? 'Exporting...' : 'Export CSV' }}
        </button>
      </template>

      <template #bottom>
        <div class="flex flex-wrap items-center gap-1.5">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            type="button"
            @click="activeTab = tab.id"
            class="rounded-md px-3 py-1.5 text-xs font-medium border transition"
            :class="
              activeTab === tab.id
                ? 'bg-brand text-white border-brand'
                : 'bg-panel text-gray-600 border-line hover:bg-gray-100'
            "
          >
            {{ tab.label }}
          </button>
        </div>
      </template>
    </OdooControlPanel>

    <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
      {{ error }}
    </div>
    <div v-if="feedback" class="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm text-emerald-800 flex items-center gap-2">
      <CheckCircle2 class="h-4 w-4 text-emerald-600 shrink-0" />
      <span>{{ feedback }}</span>
    </div>

    <!-- TAB 1: Daily Campus Monitor -->
    <div v-if="activeTab === 'monitor'" class="space-y-5">
      <div class="bg-white border border-slate-200/80 rounded-xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div class="flex items-center gap-3">
          <label class="text-xs font-semibold text-slate-600">Date:</label>
          <input
            v-model="selectedDate"
            type="date"
            @change="loadOverview(true)"
            class="rounded-lg border border-slate-200 px-3 py-1.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
          />
          <span v-if="overview.effective_date" class="text-xs text-slate-500">
            Showing records for <strong>{{ $date(overview.effective_date) }}</strong>
          </span>
        </div>

        <div class="flex flex-wrap items-center gap-3 text-xs font-semibold">
          <span class="rounded-full bg-indigo-50 text-indigo-700 px-3 py-1">
            Campus: {{ overview.kpis?.campus_pct ?? 0 }}%
          </span>
          <span class="rounded-full bg-emerald-50 text-emerald-700 px-3 py-1">
            Present: {{ overview.kpis?.present ?? 0 }}
          </span>
          <span class="rounded-full bg-rose-50 text-rose-700 px-3 py-1">
            Absent: {{ overview.kpis?.absent ?? 0 }}
          </span>
          <span class="rounded-full bg-amber-50 text-amber-700 px-3 py-1">
            Leave: {{ overview.kpis?.leave ?? 0 }}
          </span>
        </div>
      </div>

      <!-- Section-wise Cards -->
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div
          v-for="sec in overview.sections"
          :key="sec.name"
          class="bg-white border border-slate-200/80 rounded-xl p-4 shadow-sm space-y-2"
        >
          <div class="flex items-center justify-between">
            <span class="text-sm font-bold text-slate-900">{{ sec.student_group_name }}</span>
            <span class="rounded-md bg-slate-100 px-2 py-0.5 text-2xs font-semibold text-slate-600">
              {{ sec.program }}
            </span>
          </div>
          <div class="flex items-baseline justify-between">
            <span class="text-2xl font-bold" :class="sec.day_pct < 75 && sec.marked_count > 0 ? 'text-rose-600' : 'text-emerald-600'">
              {{ sec.marked_count ? sec.day_pct + '%' : '—' }}
            </span>
            <span class="text-xs text-slate-500">{{ sec.marked_count }}/{{ sec.student_count }} marked</span>
          </div>
          <div class="text-2xs text-slate-500 flex items-center justify-between pt-1 border-t border-slate-100">
            <span>P: {{ sec.present }} · A: {{ sec.absent }} · L: {{ sec.leave }}</span>
            <span>Overall: {{ sec.overall_pct }}%</span>
          </div>
        </div>
      </div>

      <!-- Today's Absentees Table -->
      <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <h3 class="text-sm font-semibold text-slate-900">
            Absentees on {{ $date(overview.effective_date) || 'Selected Date' }} ({{ overview.absentees?.length ?? 0 }})
          </h3>
        </div>

        <div v-if="!overview.absentees?.length" class="p-8 text-center text-sm text-slate-500">
          No absentees recorded for {{ $date(overview.effective_date) || 'this date' }}.
        </div>

        <div v-else class="overflow-x-auto">
          <table class="min-w-full divide-y divide-slate-200 text-sm">
            <thead class="bg-slate-50/70">
              <tr>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Student</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Section</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Email</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Overall %</th>
                <th class="px-4 py-3 text-right text-xs font-semibold text-slate-500">Desk</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 bg-white">
              <tr v-for="row in overview.absentees" :key="row.attendance_name" class="hover:bg-slate-50/60">
                <td class="px-4 py-3">
<div class="flex items-center gap-3">
                  <PersonAvatar :name="row.student_name" />
                  <div class="min-w-0"><div class="font-semibold text-slate-900">{{ row.student_name }}</div>
                  <div class="text-xs font-mono text-slate-500">{{ row.student }}</div>
                  </div>
                  </div>
                </td>
                <td class="px-4 py-3 text-xs font-medium text-slate-700">{{ row.student_group }}</td>
                <td class="px-4 py-3 text-xs text-slate-600">{{ row.email || '—' }}</td>
                <td class="px-4 py-3">
                  <span class="font-semibold text-xs" :class="row.overall_pct < 75 ? 'text-rose-600' : 'text-slate-700'">
                    {{ row.overall_pct }}%
                  </span>
                </td>
                <td class="px-4 py-3 text-right">
                  <a
                    :href="`/desk/student-attendance/${row.attendance_name}`"
                    target="_blank"
                    class="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline"
                  >
                    Open in Desk ↗
                  </a>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- TAB 2: Defaulters Report -->
    <div v-if="activeTab === 'defaulters'" class="space-y-4">
      <div class="bg-white border border-slate-200/80 rounded-xl p-4 shadow-sm flex flex-wrap items-end justify-between gap-4">
        <div class="flex flex-wrap items-end gap-4">
          <div>
            <label class="block text-xs font-semibold text-slate-600 mb-1">Threshold (&lt; %)</label>
            <input
              v-model.number="threshold"
              type="number"
              min="1"
              max="100"
              @change="loadOverview(false)"
              class="w-24 rounded-lg border border-slate-200 px-3 py-1.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
            />
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-600 mb-1">Program</label>
            <select
              v-model="filterProgram"
              @change="loadOverview(false)"
              class="rounded-lg border border-slate-200 bg-white pl-3 pr-8 py-1.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
            >
              <option value="">All Programs</option>
              <option v-for="p in overview.programs" :key="p" :value="p">{{ p }}</option>
            </select>
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-600 mb-1">Section</label>
            <select
              v-model="filterSection"
              @change="loadOverview(false)"
              class="rounded-lg border border-slate-200 bg-white pl-3 pr-8 py-1.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none"
            >
              <option value="">All Sections</option>
              <option v-for="s in overview.all_sections" :key="s" :value="s">{{ s }}</option>
            </select>
          </div>
        </div>

        <button
          type="button"
          @click="downloadCsv"
          :disabled="exporting || !overview.defaulters?.length"
          class="inline-flex items-center gap-1.5 rounded-lg bg-brand hover:bg-brand-hover disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white transition"
        >
          <Download class="h-3.5 w-3.5" />
          {{ exporting ? 'Exporting...' : 'Export CSV' }}
        </button>
      </div>

      <div class="odoo-card overflow-hidden">
        <div class="px-5 py-3 bg-panel border-b border-line flex flex-wrap items-center justify-between gap-3">
          <h3 class="text-sm font-semibold text-gray-900 tabular-nums">
            Attendance Defaulters (&lt; {{ threshold }}%) — {{ $plural(overview.defaulters?.length ?? 0, 'student') }}
          </h3>
          <!-- Contextual Bulk Action Bar -->
          <div
            v-if="selectedDefaulters.length"
            class="flex items-center gap-2 rounded-md bg-brand-soft border border-brand-line px-3 py-1 text-xs"
          >
            <span class="font-semibold text-brand tabular-nums">{{ selectedDefaulters.length }} selected</span>
            <button type="button" @click="downloadCsv" class="font-semibold text-tide hover:underline">
              Export CSV
            </button>
            <button type="button" @click="selectedDefaulters = []" class="text-gray-500 hover:text-gray-800">
              Clear
            </button>
          </div>
        </div>

        <div v-if="!overview.defaulters?.length" class="p-8 text-center text-xs text-gray-500">
          No students are below {{ threshold }}% attendance for the selected filters.
        </div>

        <div v-else class="overflow-x-auto">
          <table class="odoo-table">
            <thead>
              <tr>
                <th class="w-10">
                  <input
                    type="checkbox"
                    :checked="allDefaultersSelected"
                    @change="toggleAllDefaulters"
                    class="rounded border-gray-300 text-brand focus:ring-brand"
                  />
                </th>
                <th>Student</th>
                <th>Program / Section</th>
                <th>Classes Attended</th>
                <th class="w-56">Attendance %</th>
                <th class="text-right">Desk</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="d in overview.defaulters" :key="d.student">
                <td>
                  <input
                    type="checkbox"
                    :value="d.student"
                    v-model="selectedDefaulters"
                    class="rounded border-gray-300 text-brand focus:ring-brand"
                  />
                </td>
                <td>
<div class="flex items-center gap-3">
                  <PersonAvatar :name="d.student_name" />
                  <div class="min-w-0"><div class="font-semibold text-gray-900">{{ d.student_name }}</div>
                  <div class="text-2xs text-gray-500">{{ d.email || d.student }}</div>
                  </div>
                  </div>
                </td>
                <td class="text-xs text-gray-700">
                  <span class="font-semibold">{{ d.program }}</span> · {{ d.student_group }}
                </td>
                <td class="text-xs text-gray-700 tabular-nums">
                  {{ d.present }} / {{ d.total_classes }}
                  <span class="text-gray-400">({{ d.absent }} absent)</span>
                </td>
                <td>
                  <div class="flex items-center gap-2">
                    <div class="flex-1 h-2 rounded-full bg-gray-100 overflow-hidden">
                      <div
                        class="h-full rounded-full"
                        :class="d.percentage < 65 ? 'bg-rose-600' : 'bg-amber-500'"
                        :style="{ width: `${Math.min(100, d.percentage)}%` }"
                      />
                    </div>
                    <span class="text-xs font-bold text-rose-600 w-12 text-right tabular-nums">{{ d.percentage }}%</span>
                  </div>
                </td>
                <td class="text-right">
                  <a
                    :href="`/desk/student/${d.student}`"
                    target="_blank"
                    class="text-xs font-semibold text-brand hover:underline"
                  >
                    Open in Desk ↗
                  </a>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- TAB 3: Campus Leave Queue -->
    <div v-if="activeTab === 'leaves'" class="space-y-4">
      <div class="bg-white border border-slate-200/80 rounded-xl p-3 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-1.5">
          <button
            v-for="st in ['Pending', 'Approved', 'Rejected', 'All']"
            :key="st"
            type="button"
            @click="leaveStatus = st; loadLeaves()"
            class="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition"
            :class="leaveStatus === st ? 'bg-brand text-white' : 'text-slate-600 hover:bg-slate-100'"
          >
            <span>{{ st }}</span>
            <span
              class="rounded-full px-1.5 py-0.5 text-3xs font-bold"
              :class="leaveStatus === st ? 'bg-white/20 text-white' : 'bg-slate-200 text-slate-700'"
            >
              {{ leaveCounts[st] ?? 0 }}
            </span>
          </button>
        </div>

        <select
          v-model="leaveSection"
          @change="loadLeaves()"
          class="rounded-lg border border-slate-200 bg-white pl-3 pr-8 py-1.5 text-xs font-medium text-slate-800 focus:border-indigo-500 focus:outline-none"
        >
          <option value="">All Sections</option>
          <option v-for="s in overview.all_sections" :key="s" :value="s">{{ s }}</option>
        </select>
      </div>

      <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div v-if="!leaveRequests.length" class="p-8 text-center text-sm text-slate-500">
          No {{ leaveStatus.toLowerCase() }} leave requests found.
        </div>
        <div v-else class="overflow-x-auto">
          <table class="min-w-full divide-y divide-slate-200 text-sm">
            <thead class="bg-slate-50">
              <tr>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Student</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Section</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Dates</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Reason</th>
                <th class="px-4 py-3 text-left text-xs font-semibold text-slate-500">Status</th>
                <th class="px-4 py-3 text-right text-xs font-semibold text-slate-500">Action</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100 bg-white">
              <tr v-for="req in leaveRequests" :key="req.name" class="hover:bg-slate-50/60">
                <td class="px-4 py-3">
<div class="flex items-center gap-3">
                  <PersonAvatar :name="req.student_name" />
                  <div class="min-w-0"><div class="font-semibold text-slate-900">{{ req.student_name }}</div>
                  <div class="text-xs font-mono text-slate-500">{{ req.student }}</div>
                  </div>
                  </div>
                </td>
                <td class="px-4 py-3 text-xs font-medium text-slate-700">{{ req.student_group || '—' }}</td>
                <td class="px-4 py-3 text-xs text-slate-700">
                  {{ $date(req.from_date) }} → {{ $date(req.to_date) }} ({{ req.total_leave_days }}d)
                </td>
                <td class="px-4 py-3 text-xs text-slate-700 max-w-xs">{{ req.reason }}</td>
                <td class="px-4 py-3">
                  <span class="rounded-full px-2.5 py-0.5 text-xs font-semibold" :class="leaveBadge(req.status)">
                    {{ req.status }}
                  </span>
                </td>
                <td class="px-4 py-3 text-right space-x-2">
                  <template v-if="req.status === 'Pending'">
                    <button
                      type="button"
                      :disabled="busyLeave === req.name"
                      @click="reviewLeave(req, 'approve')"
                      class="rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 px-2.5 py-1 text-xs font-semibold text-white"
                    >
                      Approve
                    </button>
                    <button
                      type="button"
                      :disabled="busyLeave === req.name"
                      @click="rejecting = req"
                      class="rounded-lg border border-rose-200 bg-rose-50 hover:bg-rose-100 disabled:opacity-50 px-2.5 py-1 text-xs font-semibold text-rose-700"
                    >
                      Reject
                    </button>
                  </template>
                  <a
                    :href="`/desk/student-leave-application/${req.name}`"
                    target="_blank"
                    class="text-xs font-semibold text-indigo-600 hover:underline"
                  >
                    Open in Desk ↗
                  </a>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
    <RejectLeaveModal
      :request="rejecting"
      :busy="Boolean(busyLeave)"
      @close="rejecting = null"
      @confirm="(remark) => reviewLeave(rejecting, 'reject', remark)"
    />
  </div>
</template>

<script setup>
import PersonAvatar from '@/components/PersonAvatar.vue'
import { computed, onMounted, ref } from 'vue'
import { portalCall } from '@/lib/api'
import RejectLeaveModal from '@/components/RejectLeaveModal.vue'
import { CheckCircle2, Download } from 'lucide-vue-next'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const selectedDefaulters = ref([])
const allDefaultersSelected = computed(() => {
  const list = overview.value?.defaulters || []
  return list.length > 0 && selectedDefaulters.value.length === list.length
})
function toggleAllDefaulters() {
  const list = overview.value?.defaulters || []
  selectedDefaulters.value = allDefaultersSelected.value ? [] : list.map((d) => d.student)
}

const tabs = [
  { id: 'monitor', label: 'Daily Campus Monitor' },
  { id: 'defaulters', label: 'Defaulters Report' },
  { id: 'leaves', label: 'Campus Leave Queue' },
]

const activeTab = ref('monitor')
const selectedDate = ref('')
const threshold = ref(75)
const filterProgram = ref('')
const filterSection = ref('')
const exporting = ref(false)
const error = ref('')
const feedback = ref('')

const overview = ref({
  kpis: {},
  sections: [],
  absentees: [],
  defaulters: [],
  programs: [],
  all_sections: [],
})

const leaveStatus = ref('Pending')
const leaveSection = ref('')
const leaveRequests = ref([])
const leaveCounts = ref({ Pending: 0, Approved: 0, Rejected: 0, All: 0 })
const busyLeave = ref('')

function leaveBadge(status) {
  if (status === 'Approved') return 'bg-emerald-50 text-emerald-700 border border-emerald-200'
  if (status === 'Rejected') return 'bg-rose-50 text-rose-700 border border-rose-200'
  return 'bg-amber-50 text-amber-700 border border-amber-200'
}

async function loadOverview(useDate = false) {
  error.value = ''
  try {
    const res = await portalCall('get_admin_attendance_overview', {
      date: useDate && selectedDate.value ? selectedDate.value : undefined,
      threshold: threshold.value,
      program: filterProgram.value || undefined,
      student_group: filterSection.value || undefined,
    })
    overview.value = res
    if (!selectedDate.value && res.effective_date) {
      selectedDate.value = res.effective_date
    }
  } catch (err) {
    error.value = err.message || 'Failed to load attendance overview'
  }
}

async function downloadCsv() {
  exporting.value = true
  error.value = ''
  try {
    const res = await portalCall('export_defaulters_csv', {
      threshold: threshold.value,
      program: filterProgram.value || undefined,
      student_group: filterSection.value || undefined,
    })
    const blob = new Blob([res.csv], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', res.filename || 'attendance_defaulters.csv')
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
  } catch (err) {
    error.value = err.message || 'Failed to export CSV'
  } finally {
    exporting.value = false
  }
}

async function loadLeaves() {
  error.value = ''
  try {
    const res = await portalCall('get_leave_requests', {
      status: leaveStatus.value,
      student_group: leaveSection.value || undefined,
    })
    leaveRequests.value = res.requests || []
    leaveCounts.value = res.counts || leaveCounts.value
  } catch (err) {
    error.value = err.message || 'Failed to load campus leave queue'
  }
}

const rejecting = ref(null)

async function reviewLeave(req, action, remark = '') {
  busyLeave.value = req.name
  error.value = ''
  feedback.value = ''
  try {
    await portalCall('review_leave_request', { name: req.name, action, remark })
    feedback.value =
      action === 'approve'
        ? `Approved leave request ${req.name} (${req.student_name}).`
        : `Rejected leave request ${req.name} (${req.student_name}).`
    await Promise.all([loadLeaves(), loadOverview(true)])
  } catch (err) {
    error.value = err.message || 'Failed to review leave request'
  } finally {
    rejecting.value = null
    busyLeave.value = ''
  }
}

onMounted(async () => {
  await Promise.all([loadOverview(false), loadLeaves()])
})
</script>
