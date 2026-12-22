<template>
  <div class="max-w-7xl mx-auto flex flex-col gap-5">
    <OdooControlPanel
      :title="isAdmin ? 'Audit Logs' : 'My Activity Logs'"
      :breadcrumb="isAdmin ? 'Governance' : 'Teacher Portal'"
      :subtitle="
        isAdmin
          ? 'Track every change made by Teachers and Administrators across the portal.'
          : 'History of changes you have made across attendance, leaves, gradebook, and schedules.'
      "
      :searchable="true"
      v-model:search="filters.search"
      search-placeholder="Search action, person, record ID, or details..."
      :record-count="`${logs.length} log(s)`"
      @update:search="debouncedLoad"
    >
      <template #filters>
        <select
          v-if="isAdmin"
          v-model="filters.role"
          @change="loadLogs"
          class="odoo-input !w-auto !py-1 !text-xs"
        >
          <option value="All">All Actors</option>
          <option value="teacher">Teachers Only</option>
          <option value="admin">Admins Only</option>
        </select>
        <select
          v-model="filters.module"
          @change="loadLogs"
          class="odoo-input !w-auto !py-1 !text-xs"
        >
          <option value="All">All Modules</option>
          <option v-for="mod in availableModules" :key="mod" :value="mod">
            {{ mod }}
          </option>
        </select>
        <button
          type="button"
          @click="loadLogs"
          class="odoo-btn-secondary !py-1 !px-2.5 !text-xs"
          :disabled="loading"
        >
          <RefreshCw class="h-3.5 w-3.5" :class="loading ? 'animate-spin' : ''" />
          Refresh
        </button>
      </template>
    </OdooControlPanel>

    <div v-if="error" class="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
      {{ error }}
    </div>

    <!-- Summary KPI Strip -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <div class="odoo-card border-t-2 border-t-[#714B67] p-4">
        <p class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Shown Entries</p>
        <p class="mt-1.5 text-2xl font-bold text-gray-900 tabular-nums">{{ summary.total ?? 0 }}</p>
      </div>
      <div v-if="isAdmin" class="odoo-card border-t-2 border-t-[#017E84] p-4">
        <p class="text-[11px] font-semibold text-[#017E84] uppercase tracking-wider">Teacher Changes</p>
        <p class="mt-1.5 text-2xl font-bold text-[#017E84] tabular-nums">{{ summary.teacher_actions ?? 0 }}</p>
      </div>
      <div v-if="isAdmin" class="odoo-card border-t-2 border-t-indigo-500 p-4">
        <p class="text-[11px] font-semibold text-indigo-700 uppercase tracking-wider">Admin Changes</p>
        <p class="mt-1.5 text-2xl font-bold text-indigo-700 tabular-nums">{{ summary.admin_actions ?? 0 }}</p>
      </div>
    </div>

    <!-- Audit Logs Table -->
    <div class="odoo-card overflow-hidden">
      <div class="overflow-x-auto">
        <table class="odoo-table">
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Changed By</th>
              <th>Module</th>
              <th>Action &amp; Summary</th>
              <th>Record</th>
              <th class="text-right">Details</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="loading && !logs.length">
              <td colspan="6" class="py-10 text-center text-xs text-gray-500">Loading audit logs...</td>
            </tr>
            <tr v-else-if="!logs.length">
              <td colspan="6" class="py-10 text-center text-xs text-gray-500">
                No audit log entries match the current filters yet. Changes made by teachers or admins will appear here automatically.
              </td>
            </tr>
            <template v-for="log in logs" :key="log.name">
              <tr class="hover:bg-gray-50/70">
                <td class="text-xs text-gray-600 whitespace-nowrap tabular-nums">
                  {{ formatTimestamp(log.timestamp) }}
                </td>
                <td>
                  <div class="flex items-center gap-2">
                    <span
                      class="odoo-pill"
                      :class="log.actor_role === 'teacher' ? 'odoo-pill-info' : 'odoo-pill-plum'"
                    >
                      {{ log.actor_role === 'teacher' ? 'Teacher' : 'Admin' }}
                    </span>
                    <div class="min-w-0">
                      <div class="text-xs font-semibold text-gray-900 truncate">{{ log.actor_name }}</div>
                      <div class="text-[11px] text-gray-400 truncate">{{ log.actor_email }}</div>
                    </div>
                  </div>
                </td>
                <td>
                  <span class="rounded-md bg-gray-100 px-2 py-0.5 text-[11px] font-semibold text-gray-700">
                    {{ log.module }}
                  </span>
                </td>
                <td class="text-xs text-gray-800 max-w-md">
                  <div class="font-medium text-gray-900">{{ log.summary }}</div>
                </td>
                <td class="text-xs text-gray-600 whitespace-nowrap">
                  <span v-if="log.ref_name" class="font-mono text-[11px] text-[#714B67] font-semibold">
                    {{ log.ref_name }}
                  </span>
                  <span v-else class="text-gray-400">—</span>
                  <div v-if="log.ref_doctype" class="text-[10px] text-gray-400">{{ log.ref_doctype }}</div>
                </td>
                <td class="text-right whitespace-nowrap">
                  <button
                    v-if="hasDetails(log)"
                    type="button"
                    @click="toggleExpand(log.name)"
                    class="rounded-md border border-gray-200 px-2 py-1 text-[11px] font-semibold text-gray-700 hover:bg-gray-50"
                  >
                    {{ expanded[log.name] ? 'Hide' : 'View' }}
                  </button>
                  <span v-else class="text-[11px] text-gray-400">—</span>
                </td>
              </tr>
              <tr v-if="expanded[log.name]" class="bg-[#F8F9FA]">
                <td colspan="6" class="px-5 py-3">
                  <pre class="text-[11px] text-gray-700 font-mono whitespace-pre-wrap break-all leading-relaxed">{{ formatJson(log.details) }}</pre>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { RefreshCw } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const auth = useAuthStore()
const isAdmin = computed(() => auth.isAdmin)

const filters = reactive({
  role: 'All',
  module: 'All',
  search: '',
})

const logs = ref([])
const summary = ref({ total: 0, teacher_actions: 0, admin_actions: 0 })
const availableModules = ref([])
const loading = ref(false)
const error = ref('')
const expanded = reactive({})

let searchTimer = null

function debouncedLoad() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(loadLogs, 250)
}

function hasDetails(log) {
  return log.details && Object.keys(log.details).length > 0
}

function toggleExpand(name) {
  expanded[name] = !expanded[name]
}

function formatJson(obj) {
  try {
    return JSON.stringify(obj, null, 2)
  } catch {
    return String(obj || '')
  }
}

function formatTimestamp(ts) {
  if (!ts) return '—'
  return String(ts).replace('T', ' ').slice(0, 19)
}

async function loadLogs() {
  loading.value = true
  error.value = ''
  try {
    const res = await portalCall('get_audit_logs', {
      role: isAdmin.value ? filters.role : 'All',
      module: filters.module,
      search: filters.search,
      limit: 150,
    })
    logs.value = res.logs || []
    summary.value = res.summary || { total: 0, teacher_actions: 0, admin_actions: 0 }
    if (res.modules?.length) {
      const merged = new Set([...availableModules.value, ...res.modules])
      availableModules.value = Array.from(merged).sort()
    }
  } catch (err) {
    error.value = err.message || 'Failed to load audit logs'
  } finally {
    loading.value = false
  }
}

onMounted(loadLogs)
</script>
