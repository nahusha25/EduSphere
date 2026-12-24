<template>
  <div class="space-y-4">
    <OdooControlPanel
      title="Student Leave Requests"
      breadcrumb="Leaves"
      subtitle="Approving a leave automatically updates native Student Attendance records."
      :record-count="`${$plural(requests.length, 'request')}`"
    >
      <template #filters>
        <select v-model="selectedSection" @change="loadLeaves()" class="odoo-input !w-auto !py-1 !text-xs">
          <option value="">All Assigned Sections</option>
          <option v-for="sec in sections" :key="sec.name" :value="sec.name">
            {{ sec.student_group_name }}
          </option>
        </select>
      </template>

      <template #bottom>
        <div class="flex flex-wrap items-center gap-1.5">
          <button
            v-for="tab in tabs"
            :key="tab"
            type="button"
            @click="selectedStatus = tab; loadLeaves()"
            class="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition border"
            :class="
              selectedStatus === tab
                ? 'bg-brand text-white border-brand'
                : 'bg-panel text-gray-600 border-line hover:bg-gray-100'
            "
          >
            <span>{{ tab }}</span>
            <span
              class="rounded px-1.5 py-0.2 text-3xs font-semibold tabular-nums"
              :class="selectedStatus === tab ? 'bg-white/20 text-white' : 'bg-white text-gray-700 border border-line-soft'"
            >
              {{ counts[tab] ?? 0 }}
            </span>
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

    <!-- Requests Table -->
    <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
      <SkeletonRows v-if="loading" />

      <div v-else-if="!requests.length" class="p-10 text-center text-sm text-slate-500">
        No {{ selectedStatus.toLowerCase() }} leave requests found.
      </div>

      <div v-else class="overflow-x-auto">
        <table class="odoo-table">
          <thead>
            <tr>
              <th>Student</th>
              <th>Section</th>
              <th>Date Range</th>
              <th>Reason</th>
              <th>Status</th>
              <th class="text-right">Action</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="req in requests" :key="req.name" class="hover:bg-slate-50/60">
              <td class="px-4 py-3.5">
<div class="flex items-center gap-3">
                <PersonAvatar :name="req.student_name" />
                <div class="min-w-0"><div class="font-semibold text-slate-900">{{ req.student_name }}</div>
                <div class="text-xs font-mono text-slate-500">{{ req.student }}</div>
                </div>
                </div>
              </td>
              <td class="px-4 py-3.5">
                <span class="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                  {{ req.student_group || '—' }}
                </span>
              </td>
              <td class="px-4 py-3.5 text-xs text-slate-700">
                <div class="font-medium">{{ $date(req.from_date) }} → {{ $date(req.to_date) }}</div>
                <div class="text-slate-500">{{ $plural(req.total_leave_days, 'day') }}</div>
              </td>
              <td class="px-4 py-3.5 text-xs text-slate-700 max-w-xs">
                <div>{{ req.reason }}</div>
                <div v-if="req.remark" class="mt-1 text-2xs text-slate-500 italic">{{ req.remark }}</div>
              </td>
              <td class="px-4 py-3.5">
                <span class="rounded-full px-2.5 py-0.5 text-xs font-semibold" :class="statusBadge(req.status)">
                  {{ req.status }}
                </span>
              </td>
              <td class="px-4 py-3.5 text-right">
                <div v-if="req.status === 'Pending'" class="inline-flex items-center gap-2">
                  <button
                    type="button"
                    :disabled="busyId === req.name"
                    @click="handleReview(req, 'approve')"
                    class="rounded-lg bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-white transition"
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    :disabled="busyId === req.name"
                    @click="rejecting = req"
                    class="rounded-lg border border-rose-200 bg-rose-50 hover:bg-rose-100 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-rose-700 transition"
                  >
                    Reject
                  </button>
                </div>
                <span v-else class="text-xs text-slate-400">Processed</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <RejectLeaveModal
      :request="rejecting"
      :busy="Boolean(busyId)"
      @close="rejecting = null"
      @confirm="(remark) => handleReview(rejecting, 'reject', remark)"
    />
  </div>
</template>

<script setup>
import PersonAvatar from '@/components/PersonAvatar.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import { onMounted, ref } from 'vue'
import { portalCall } from '@/lib/api'
import RejectLeaveModal from '@/components/RejectLeaveModal.vue'
import { CheckCircle2 } from 'lucide-vue-next'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const tabs = ['Pending', 'Approved', 'Rejected', 'All']
const selectedStatus = ref('Pending')
const selectedSection = ref('')
const loading = ref(true)
const busyId = ref('')
const error = ref('')
const feedback = ref('')

const requests = ref([])
const counts = ref({ Pending: 0, Approved: 0, Rejected: 0, All: 0 })
const sections = ref([])

function statusBadge(status) {
  if (status === 'Approved') return 'bg-emerald-50 text-emerald-700 border border-emerald-200'
  if (status === 'Rejected') return 'bg-rose-50 text-rose-700 border border-rose-200'
  return 'bg-amber-50 text-amber-700 border border-amber-200'
}

async function loadLeaves() {
  loading.value = true
  error.value = ''
  try {
    const res = await portalCall('get_leave_requests', {
      status: selectedStatus.value,
      student_group: selectedSection.value || undefined,
    })
    requests.value = res.requests || []
    counts.value = res.counts || counts.value
    sections.value = res.sections || []
  } catch (err) {
    error.value = err.message || 'Failed to load leave requests'
  } finally {
    loading.value = false
  }
}

const rejecting = ref(null)

async function handleReview(req, action, remark = '') {
  busyId.value = req.name
  error.value = ''
  feedback.value = ''
  try {
    const res = await portalCall('review_leave_request', { name: req.name, action, remark })
    feedback.value =
      action === 'approve'
        ? `Approved leave request ${res.name} for ${req.student_name}. Student Attendance has been updated.`
        : `Rejected leave request ${res.name} for ${req.student_name}.`
    await loadLeaves()
  } catch (err) {
    error.value = err.message || 'Failed to process leave request'
  } finally {
    rejecting.value = null
    busyId.value = ''
  }
}

onMounted(loadLeaves)
</script>
