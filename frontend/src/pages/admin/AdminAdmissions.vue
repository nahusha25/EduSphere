<template>
  <div class="space-y-4">
    <!-- Odoo Control Panel -->
    <OdooControlPanel
      title="Admissions Pipeline"
      breadcrumb="Admissions"
      :searchable="true"
      v-model:search="search"
      search-placeholder="Search applicant name, email, ID..."
      :active-filters="activeFilterChips"
      :record-count="`${$plural(applicants.length, 'record')}`"
      :views="[
        { key: 'kanban', label: 'Kanban', icon: Kanban },
        { key: 'list', label: 'List', icon: List },
      ]"
      v-model:view-mode="viewMode"
      @update:search="debouncedLoad"
      @remove-filter="handleRemoveFilter"
    >
      <template #primary-action>
        <router-link to="/apply" target="_blank" class="odoo-btn-primary">
          <ExternalLink class="h-3.5 w-3.5" />
          Apply Form
        </router-link>
      </template>

      <template #filters>
        <select
          v-model="programFilter"
          class="odoo-input !w-auto !py-1 !text-xs"
        >
          <option value="All">All Programs</option>
          <option v-for="p in programs" :key="p" :value="p">{{ p }}</option>
        </select>
      </template>

      <template #actions>
        <button type="button" @click="loadAdmissions" class="odoo-btn-secondary !py-1.5">
          <RefreshCw class="h-3.5 w-3.5" />
          <span class="hidden sm:inline">Refresh</span>
        </button>
      </template>

      <template #bottom>
        <div class="flex flex-wrap items-center gap-1.5">
          <button
            v-for="tab in statusTabs"
            :key="tab"
            type="button"
            @click="activeStatus = tab; loadAdmissions()"
            class="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition border"
            :class="
              activeStatus === tab
                ? 'bg-brand text-white border-brand'
                : 'bg-panel text-gray-600 border-line hover:bg-gray-100'
            "
          >
            <span>{{ tab }}</span>
            <span
              class="rounded px-1.5 py-0.2 text-3xs font-semibold tabular-nums"
              :class="activeStatus === tab ? 'bg-white/20 text-white' : 'bg-white text-gray-700 border border-line-soft'"
            >
              {{ counts[tab] ?? 0 }}
            </span>
          </button>
        </div>
      </template>
    </OdooControlPanel>

    <!-- Loading -->
    <SkeletonRows v-if="loading" />

    <!-- Kanban Board View -->
    <div
      v-else-if="viewMode === 'kanban'"
      class="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4 items-start"
    >
      <div
        v-for="col in kanbanColumns"
        :key="col.status"
        class="rounded-lg border border-line bg-panel flex flex-col max-h-[calc(100vh-240px)]"
      >
        <!-- Column Header -->
        <div class="px-3.5 py-2.5 border-b border-line bg-white rounded-t-lg flex items-center justify-between">
          <div class="flex items-center gap-2">
            <span class="h-2.5 w-2.5 rounded-full" :class="col.dotClass" />
            <span class="text-xs font-bold text-gray-900">{{ col.status }}</span>
          </div>
          <span class="odoo-pill odoo-pill-neutral tabular-nums !py-0 !text-2xs">
            {{ col.items.length }}
          </span>
        </div>

        <!-- Cards -->
        <div class="p-2.5 space-y-2.5 overflow-y-auto">
          <div
            v-if="!col.items.length"
            class="rounded-md border border-dashed border-line bg-white/60 py-6 text-center text-2xs text-gray-400"
          >
            No {{ col.status.toLowerCase() }} applications
          </div>

          <div
            v-for="app in col.items"
            :key="app.name"
            class="odoo-card p-3 space-y-2.5 hover:border-brand/40 transition"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <div class="text-xs font-bold text-gray-900 truncate">{{ app.full_name }}</div>
                <div class="text-2xs font-mono text-gray-400 truncate">{{ app.name }}</div>
              </div>
              <span
                class="odoo-pill !py-0 !text-3xs shrink-0"
                :class="app.program === 'BCA' ? 'odoo-pill-info' : 'odoo-pill-plum'"
              >
                {{ app.program }}
              </span>
            </div>

            <div class="text-2xs text-gray-600 space-y-0.5">
              <div class="truncate">{{ app.student_email_id || '—' }}</div>
              <div class="text-gray-400 flex items-center justify-between">
                <span>{{ app.academic_year }}</span>
                <span>{{ $date(app.application_date) || '—' }}</span>
              </div>
            </div>

            <!-- Quick Actions -->
            <div v-if="app.application_status === 'Applied'" class="pt-2 border-t border-line-soft flex items-center gap-1.5">
              <button
                type="button"
                :disabled="busyId === app.name"
                @click="changeStatus(app, 'Approved')"
                class="flex-1 rounded bg-emerald-600 hover:bg-emerald-700 py-1 text-2xs font-semibold text-white disabled:opacity-50 transition"
              >
                Approve
              </button>
              <button
                type="button"
                :disabled="busyId === app.name"
                @click="changeStatus(app, 'Rejected')"
                class="flex-1 rounded border border-rose-200 bg-rose-50 hover:bg-rose-100 py-1 text-2xs font-semibold text-rose-700 disabled:opacity-50 transition"
              >
                Reject
              </button>
            </div>
            <div v-else-if="app.application_status === 'Approved'" class="pt-2 border-t border-line-soft">
              <button
                type="button"
                @click="openEnrollModal(app)"
                class="w-full odoo-btn-primary !py-1 !text-2xs"
              >
                <UserPlus class="h-3 w-3" />
                Enroll Student
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- List View -->
    <div v-else class="odoo-card overflow-hidden">
      <div v-if="!filteredApplicants.length" class="p-10 text-center text-xs text-gray-500">
        No applicants found for the selected filter.
      </div>
      <div v-else class="overflow-x-auto">
        <table class="odoo-table">
          <thead>
            <tr>
              <th>Applicant</th>
              <th>Contact</th>
              <th>Program</th>
              <th>Applied</th>
              <th>Status</th>
              <th class="text-right">Actions</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="app in filteredApplicants" :key="app.name">
              <td>
<div class="flex items-center gap-3">
                <PersonAvatar :name="app.full_name" />
                <div class="min-w-0"><div class="font-semibold text-gray-900">{{ app.full_name }}</div>
                <div class="text-2xs font-mono text-gray-400">{{ app.name }}</div>
                </div>
                </div>
              </td>
              <td>
                <div class="text-xs text-gray-800">{{ app.student_email_id || '—' }}</div>
                <div class="text-2xs text-gray-400">{{ app.student_mobile_number || '—' }}</div>
              </td>
              <td>
                <span
                  class="odoo-pill"
                  :class="app.program === 'BCA' ? 'odoo-pill-info' : 'odoo-pill-plum'"
                >
                  {{ app.program }}
                </span>
                <div class="text-2xs text-gray-400 mt-0.5">{{ app.academic_year }}</div>
              </td>
              <td class="text-xs text-gray-600 tabular-nums">
                {{ $date(app.application_date) || '—' }}
              </td>
              <td>
                <span class="odoo-pill" :class="statusBadgeClass(app.application_status)">
                  {{ app.application_status }}
                </span>
              </td>
              <td class="text-right">
                <div v-if="app.application_status === 'Applied'" class="inline-flex items-center gap-1.5">
                  <button
                    type="button"
                    :disabled="busyId === app.name"
                    @click="changeStatus(app, 'Approved')"
                    class="rounded bg-emerald-600 px-2.5 py-1 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50 transition"
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    :disabled="busyId === app.name"
                    @click="changeStatus(app, 'Rejected')"
                    class="rounded border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50 transition"
                  >
                    Reject
                  </button>
                </div>
                <div v-else-if="app.application_status === 'Approved'" class="inline-flex items-center">
                  <button
                    type="button"
                    @click="openEnrollModal(app)"
                    class="odoo-btn-primary !py-1 !px-2.5 !text-xs"
                  >
                    <UserPlus class="h-3.5 w-3.5" />
                    Enroll Student
                  </button>
                </div>
                <span v-else-if="app.application_status === 'Admitted'" class="text-xs font-medium text-emerald-700">
                  Enrolled
                </span>
                <span v-else class="text-xs text-gray-400">Closed</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Enroll Student Modal -->
    <div
      v-if="enrollModal.open"
      class="fixed inset-0 z-50 flex items-center justify-center bg-gray-900/50 modal-scrim p-4"
    >
      <div class="w-full max-w-lg bg-white rounded-xl border border-line shadow-2xl overflow-hidden">
        <div class="px-5 py-3.5 bg-panel border-b border-line flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 class="text-sm font-bold text-gray-900">Enroll Student</h3>
            <p class="text-2xs text-gray-500">Creates Student profile, Portal User & Section assignment.</p>
          </div>
          <div class="flex items-center gap-2">
            <OdooStatusBar :stages="['Applied', 'Approved', 'Admitted']" current="Approved" />
            <button type="button" @click="enrollModal.open = false" class="text-gray-400 hover:text-gray-600 ml-1">
              <X class="h-4 w-4" />
            </button>
          </div>
        </div>

        <form class="p-5 space-y-4" @submit.prevent="submitEnroll">
          <div class="rounded-lg bg-panel border border-line p-3.5 text-xs space-y-1">
            <div class="font-bold text-gray-900">{{ enrollModal.applicant?.full_name }}</div>
            <div class="text-gray-500">{{ enrollModal.applicant?.student_email_id }}</div>
            <div class="text-brand font-semibold pt-1">
              Program: {{ enrollModal.applicant?.program }} · {{ enrollModal.applicant?.academic_year }}
            </div>
          </div>

          <div>
            <label class="block text-xs font-semibold text-gray-700 mb-1">Target Section (Student Group) *</label>
            <select v-model="enrollModal.student_group" required class="odoo-input">
              <option value="" disabled>Select section</option>
              <option v-for="sec in availableSectionsForModal" :key="sec.name" :value="sec.name">
                {{ sec.student_group_name }} ({{ sec.student_count }}/{{ sec.max_strength }} students)
              </option>
            </select>
          </div>

          <div>
            <label class="block text-xs font-semibold text-gray-700 mb-1">Initial Portal Password *</label>
            <input v-model="enrollModal.password" required type="text" class="odoo-input" />
          </div>

          <div
            v-if="enrollModal.error"
            class="rounded-md bg-rose-50 border border-rose-200 px-3 py-2 text-xs text-rose-700"
          >
            {{ enrollModal.error }}
          </div>

          <div class="flex items-center justify-end gap-2 pt-2 border-t border-line-soft">
            <button type="button" @click="enrollModal.open = false" class="odoo-btn-secondary">Cancel</button>
            <button type="submit" :disabled="enrollModal.submitting" class="odoo-btn-primary">
              {{ enrollModal.submitting ? 'Enrolling...' : 'Confirm Enrollment' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import PersonAvatar from '@/components/PersonAvatar.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import { computed, onMounted, reactive, ref } from 'vue'
import { UserPlus, X, Kanban, List, RefreshCw, ExternalLink } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import { useToastStore } from '@/stores/toast'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'
import OdooStatusBar from '@/components/odoo/OdooStatusBar.vue'

const toast = useToastStore()

const statusTabs = ['All', 'Applied', 'Approved', 'Admitted', 'Rejected']
const activeStatus = ref('All')
const programFilter = ref('All')
const viewMode = ref('kanban')
const search = ref('')
const loading = ref(true)
const applicants = ref([])
const counts = ref({})
const sectionsByProgram = ref({})
const programs = ref([])
const busyId = ref('')

const enrollModal = reactive({
  open: false,
  applicant: null,
  student_group: '',
  password: 'Demo@1234',
  submitting: false,
  error: '',
})

const activeFilterChips = computed(() => {
  const chips = []
  if (activeStatus.value !== 'All') {
    chips.push({ key: 'status', prefix: 'Status', label: activeStatus.value })
  }
  if (programFilter.value !== 'All') {
    chips.push({ key: 'program', prefix: 'Program', label: programFilter.value })
  }
  return chips
})

function handleRemoveFilter(key) {
  if (key === 'status') {
    activeStatus.value = 'All'
    loadAdmissions()
  } else if (key === 'program') {
    programFilter.value = 'All'
  }
}

const filteredApplicants = computed(() => {
  if (programFilter.value === 'All') return applicants.value
  return applicants.value.filter((a) => a.program === programFilter.value)
})

const kanbanColumns = computed(() => {
  const cols = [
    { status: 'Applied', dotClass: 'bg-tide' },
    { status: 'Approved', dotClass: 'bg-amber-500' },
    { status: 'Admitted', dotClass: 'bg-emerald-500' },
    { status: 'Rejected', dotClass: 'bg-rose-500' },
  ]
  return cols.map((c) => ({
    ...c,
    items: filteredApplicants.value.filter((a) => a.application_status === c.status),
  }))
})

let searchTimer = null
function debouncedLoad() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadAdmissions, 250)
}

const availableSectionsForModal = computed(() => {
  const prog = enrollModal.applicant?.program
  return sectionsByProgram.value[prog] || []
})

function statusBadgeClass(st) {
  if (st === 'Applied') return 'odoo-pill-info'
  if (st === 'Approved') return 'odoo-pill-warning'
  if (st === 'Admitted') return 'odoo-pill-success'
  if (st === 'Rejected') return 'odoo-pill-danger'
  return 'odoo-pill-neutral'
}

async function loadAdmissions() {
  loading.value = true
  try {
    const res = await portalCall('get_admissions_list', {
      status: activeStatus.value,
      search: search.value,
    })
    applicants.value = res.applicants || []
    counts.value = res.counts || {}
    sectionsByProgram.value = res.sections_by_program || {}
    programs.value = res.programs || []
  } catch (err) {
    toast.error(err.message || 'Failed to load admissions')
  } finally {
    loading.value = false
  }
}

async function changeStatus(app, newStatus) {
  busyId.value = app.name
  try {
    await portalCall('update_applicant_status', {
      applicant_id: app.name,
      status: newStatus,
    })
    toast.success(`${app.full_name} marked as ${newStatus}`)
    await loadAdmissions()
  } catch (err) {
    toast.error(err.message || 'Action failed')
  } finally {
    busyId.value = ''
  }
}

function openEnrollModal(app) {
  enrollModal.applicant = app
  enrollModal.error = ''
  enrollModal.password = 'Demo@1234'
  const secs = sectionsByProgram.value[app.program] || []
  enrollModal.student_group = secs[0]?.name || ''
  enrollModal.open = true
}

async function submitEnroll() {
  enrollModal.error = ''
  enrollModal.submitting = true
  try {
    const res = await portalCall('enroll_applicant', {
      applicant_id: enrollModal.applicant.name,
      student_group: enrollModal.student_group,
      password: enrollModal.password,
    })
    enrollModal.open = false
    toast.success(`Enrolled ${res.student_name} into ${res.student_group}`)
    await loadAdmissions()
  } catch (err) {
    enrollModal.error = err.message || 'Enrollment failed'
  } finally {
    enrollModal.submitting = false
  }
}

onMounted(loadAdmissions)
</script>
