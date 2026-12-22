<template>
  <div class="max-w-6xl mx-auto flex flex-col gap-5">
    <!-- Odoo Clean White Header Strip -->
    <div class="odoo-card px-5 py-4 flex flex-wrap items-center justify-between gap-4">
      <div>
        <div class="flex items-center gap-2 text-xs font-medium text-[#714B67]">
          <span class="h-2 w-2 rounded-full bg-[#017E84]" />
          <span>Campus Administration · {{ auth.schoolInfo?.academic_year || '2026-27' }} · {{ auth.schoolInfo?.academic_term_label || auth.schoolInfo?.academic_term || 'Fall 2026' }}</span>
        </div>
        <h2 class="mt-1 text-xl font-bold tracking-tight text-gray-900">
          {{ auth.schoolInfo?.name || 'Demo University' }} — Executive Overview
        </h2>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <router-link to="/admin/admissions" class="odoo-btn-primary">
          <UserPlus class="h-3.5 w-3.5" />
          Enroll Student
        </router-link>
        <router-link to="/admin/timetable" class="odoo-btn-secondary">
          <Calendar class="h-3.5 w-3.5 text-[#017E84]" />
          Schedule Class
        </router-link>
        <router-link to="/admin/fees" class="odoo-btn-secondary">
          <Banknote class="h-3.5 w-3.5 text-emerald-600" />
          Record Payment
        </router-link>
        <a
          href="/desk/education"
          target="_blank"
          rel="noopener noreferrer"
          class="odoo-btn-secondary"
          title="Open Frappe Desk"
        >
          <ExternalLink class="h-3.5 w-3.5" />
          Desk
        </a>
      </div>
    </div>

    <div v-if="error" class="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
      {{ error }}
    </div>

    <!-- Top KPI Cards with Odoo Accent Indicators -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <router-link
        to="/admin/academics"
        class="odoo-card border-t-2 border-t-[#714B67] p-4 hover:shadow-md transition group"
      >
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Active Students</span>
          <div class="h-8 w-8 rounded-lg bg-[#F6EFF4] text-[#714B67] flex items-center justify-center">
            <Users class="h-4 w-4" />
          </div>
        </div>
        <p class="mt-2 text-2xl font-bold text-gray-900 tabular-nums">{{ data.students?.total ?? 0 }}</p>
        <p class="mt-1 text-xs text-gray-500 flex items-center justify-between">
          <span>{{ data.students?.bca ?? 0 }} BCA · {{ data.students?.bba ?? 0 }} BBA</span>
          <ArrowRight class="h-3.5 w-3.5 text-gray-400 group-hover:text-[#714B67] transition" />
        </p>
      </router-link>

      <router-link
        to="/admin/academics"
        class="odoo-card border-t-2 border-t-[#017E84] p-4 hover:shadow-md transition group"
      >
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Active Faculty</span>
          <div class="h-8 w-8 rounded-lg bg-[#E6F4F5] text-[#017E84] flex items-center justify-center">
            <BookOpen class="h-4 w-4" />
          </div>
        </div>
        <p class="mt-2 text-2xl font-bold text-gray-900 tabular-nums">{{ data.faculty_count ?? 0 }}</p>
        <p class="mt-1 text-xs text-gray-500 flex items-center justify-between">
          <span>Across BCA & BBA departments</span>
          <ArrowRight class="h-3.5 w-3.5 text-gray-400 group-hover:text-[#017E84] transition" />
        </p>
      </router-link>

      <router-link
        to="/admin/attendance"
        class="odoo-card border-t-2 border-t-indigo-500 p-4 hover:shadow-md transition group"
      >
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Campus Attendance</span>
          <div class="h-8 w-8 rounded-lg bg-indigo-50 text-indigo-700 flex items-center justify-center">
            <UserCheck class="h-4 w-4" />
          </div>
        </div>
        <p class="mt-2 text-2xl font-bold text-indigo-700 tabular-nums">{{ data.attendance?.percentage ?? 0 }}%</p>
        <p class="mt-1 text-xs text-gray-500 flex items-center justify-between">
          <span class="tabular-nums">{{ data.attendance?.present ?? 0 }} / {{ data.attendance?.total ?? 0 }} ({{ data.attendance?.date || 'Today' }})</span>
          <ArrowRight class="h-3.5 w-3.5 text-gray-400 group-hover:text-indigo-700 transition" />
        </p>
      </router-link>

      <router-link
        to="/admin/admissions"
        class="odoo-card border-t-2 border-t-emerald-600 p-4 hover:shadow-md transition group"
      >
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Admissions Pipeline</span>
          <div class="h-8 w-8 rounded-lg bg-emerald-50 text-emerald-700 flex items-center justify-center">
            <GraduationCap class="h-4 w-4" />
          </div>
        </div>
        <p class="mt-2 text-2xl font-bold text-emerald-700 tabular-nums">{{ data.admissions?.total ?? 0 }}</p>
        <p class="mt-1 text-xs text-gray-500 flex items-center justify-between">
          <span class="tabular-nums">{{ data.admissions?.applied ?? 0 }} Applied · {{ data.admissions?.approved ?? 0 }} Approved</span>
          <ArrowRight class="h-3.5 w-3.5 text-gray-400 group-hover:text-emerald-700 transition" />
        </p>
      </router-link>
    </div>

    <!-- Fee Collection Summary -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <router-link
        to="/admin/fees"
        class="odoo-card border-l-4 border-l-emerald-500 p-4 hover:shadow-md transition flex items-center justify-between"
      >
        <div>
          <p class="text-[11px] font-semibold text-emerald-700 uppercase tracking-wider">Fees Collected</p>
          <p class="mt-1.5 text-xl font-bold text-gray-900 tabular-nums">₹{{ formatCurrency(data.fees?.collected_amount ?? 0) }}</p>
          <p class="mt-0.5 text-xs text-gray-500 tabular-nums">{{ data.fees?.paid_count ?? 0 }} paid invoice(s)</p>
        </div>
        <span class="odoo-pill odoo-pill-success">Collected</span>
      </router-link>

      <router-link
        to="/admin/fees"
        class="odoo-card border-l-4 border-l-amber-500 p-4 hover:shadow-md transition flex items-center justify-between"
      >
        <div>
          <p class="text-[11px] font-semibold text-amber-700 uppercase tracking-wider">Pending Fees</p>
          <p class="mt-1.5 text-xl font-bold text-gray-900 tabular-nums">₹{{ formatCurrency(data.fees?.pending_amount ?? 0) }}</p>
          <p class="mt-0.5 text-xs text-gray-500 tabular-nums">{{ data.fees?.pending_count ?? 0 }} pending invoice(s)</p>
        </div>
        <span class="odoo-pill odoo-pill-warning">Pending</span>
      </router-link>

      <router-link
        to="/admin/fees"
        class="odoo-card border-l-4 border-l-rose-500 p-4 hover:shadow-md transition flex items-center justify-between"
      >
        <div>
          <p class="text-[11px] font-semibold text-rose-700 uppercase tracking-wider">Overdue Fees</p>
          <p class="mt-1.5 text-xl font-bold text-gray-900 tabular-nums">₹{{ formatCurrency(data.fees?.overdue_amount ?? 0) }}</p>
          <p class="mt-0.5 text-xs text-gray-500 tabular-nums">{{ data.fees?.overdue_count ?? 0 }} overdue invoice(s)</p>
        </div>
        <span class="odoo-pill odoo-pill-danger">Overdue</span>
      </router-link>
    </div>

    <!-- Section-wise Quick Stats + Campus Chatter Feed -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <!-- Section-wise Quick Stats -->
      <div class="lg:col-span-2 odoo-card overflow-hidden">
        <div class="px-5 py-3 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
          <h3 class="text-sm font-semibold text-gray-900">Section-wise Quick Stats</h3>
          <router-link to="/admin/academics" class="text-xs font-semibold text-[#714B67] hover:underline">
            View All Sections →
          </router-link>
        </div>
        <div class="overflow-x-auto">
          <table class="odoo-table">
            <thead>
              <tr>
                <th>Section</th>
                <th>Program</th>
                <th>Students</th>
                <th>Attendance %</th>
                <th class="text-right">Pending / Overdue</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="sec in data.sections || []" :key="sec.name">
                <td class="font-semibold text-gray-900">{{ sec.name }}</td>
                <td>
                  <span
                    class="odoo-pill"
                    :class="sec.program === 'BCA' ? 'odoo-pill-info' : 'odoo-pill-plum'"
                  >
                    {{ sec.program }}
                  </span>
                </td>
                <td class="tabular-nums text-gray-700">{{ sec.student_count }}</td>
                <td>
                  <span class="odoo-pill odoo-pill-neutral tabular-nums font-semibold">
                    {{ sec.attendance_pct }}%
                  </span>
                </td>
                <td class="text-right font-semibold text-gray-900 tabular-nums">
                  ₹{{ formatCurrency(sec.pending_fees) }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Odoo Chatter-Style Campus Notices Feed -->
      <div class="odoo-card overflow-hidden flex flex-col">
        <div class="px-4 py-3 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
          <div class="flex items-center gap-2">
            <MessageSquare class="h-4 w-4 text-[#714B67]" />
            <h3 class="text-sm font-semibold text-gray-900">Campus Chatter</h3>
          </div>
          <button
            type="button"
            @click="showNoticeModal = true"
            class="odoo-btn-primary !py-1 !px-2.5 !text-xs"
          >
            + Post Notice
          </button>
        </div>

        <div v-if="notices.length" class="divide-y divide-[#E5E7EB] max-h-[420px] overflow-y-auto">
          <div v-for="n in notices" :key="n.name" class="p-4 flex gap-3 hover:bg-[#F9FAFB] transition">
            <div
              class="h-8 w-8 rounded-full flex items-center justify-center text-[11px] font-bold shrink-0"
              :class="n.priority === 'Important' ? 'bg-rose-100 text-rose-700' : 'bg-[#F6EFF4] text-[#714B67]'"
            >
              {{ authorInitials(n.author) }}
            </div>
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-semibold text-gray-900 truncate">{{ n.author || 'Admin' }}</span>
                <span class="text-[11px] text-gray-400 shrink-0">{{ n.date }}</span>
              </div>
              <div class="mt-1 flex flex-wrap items-center gap-1.5">
                <span
                  class="odoo-pill !py-0 !text-[10px]"
                  :class="n.priority === 'Important' ? 'odoo-pill-danger' : 'odoo-pill-info'"
                >
                  {{ n.priority }}
                </span>
                <span class="odoo-pill odoo-pill-neutral !py-0 !text-[10px]">{{ n.audience }}</span>
              </div>
              <div class="mt-1.5 text-xs font-semibold text-gray-900">{{ n.title }}</div>
              <p class="text-xs text-gray-600 mt-0.5 leading-relaxed">{{ n.content }}</p>
              <div class="mt-2 flex justify-end">
                <button
                  type="button"
                  @click="removeNotice(n.name)"
                  class="text-[11px] font-medium text-rose-600 hover:text-rose-800 hover:underline"
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="px-5 py-8 text-center text-xs text-gray-500">
          No campus notices posted yet.
        </div>
      </div>
    </div>

    <!-- Post Notice Modal -->
    <div v-if="showNoticeModal" class="fixed inset-0 z-50 bg-gray-900/50 backdrop-blur-[1px] flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-md w-full shadow-2xl border border-[#DEE2E6] overflow-hidden">
        <div class="px-5 py-3.5 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
          <h3 class="text-sm font-bold text-gray-900">Post Campus Notice</h3>
          <button type="button" @click="showNoticeModal = false" class="text-gray-400 hover:text-gray-600">
            <X class="h-4 w-4" />
          </button>
        </div>
        <div class="p-5 space-y-3.5 text-xs">
          <div>
            <label class="block font-semibold text-gray-700 mb-1">Title *</label>
            <input v-model="noticeForm.title" type="text" class="odoo-input" placeholder="e.g., Mid-Term Schedule Published" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block font-semibold text-gray-700 mb-1">Audience</label>
              <select v-model="noticeForm.audience" class="odoo-input">
                <option value="All">All Campus</option>
                <option value="Students">All Students</option>
                <option value="Teachers">Faculty Only</option>
                <option value="BCA">BCA</option>
                <option value="BBA">BBA</option>
              </select>
            </div>
            <div>
              <label class="block font-semibold text-gray-700 mb-1">Priority</label>
              <select v-model="noticeForm.priority" class="odoo-input">
                <option value="Normal">Normal</option>
                <option value="Important">Important</option>
              </select>
            </div>
          </div>
          <div>
            <label class="block font-semibold text-gray-700 mb-1">Message *</label>
            <textarea v-model="noticeForm.content" rows="3" class="odoo-input" placeholder="Write announcement details..." />
          </div>
        </div>
        <div class="px-5 py-3 bg-[#F8F9FA] border-t border-[#E5E7EB] flex justify-end gap-2">
          <button type="button" @click="showNoticeModal = false" class="odoo-btn-secondary">Cancel</button>
          <button type="button" @click="postNotice" class="odoo-btn-primary">Post Notice</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { portalCall } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import {
  Users,
  BookOpen,
  UserCheck,
  GraduationCap,
  UserPlus,
  Calendar,
  Banknote,
  ExternalLink,
  ArrowRight,
  MessageSquare,
  X,
} from 'lucide-vue-next'

const auth = useAuthStore()
const toast = useToastStore()

const data = ref({})
const notices = ref([])
const showNoticeModal = ref(false)
const noticeForm = reactive({ title: '', audience: 'All', priority: 'Normal', content: '' })
const error = ref('')

function formatCurrency(val) {
  return Number(val || 0).toLocaleString('en-IN')
}

function authorInitials(name) {
  return (name || 'AD')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')
}

async function postNotice() {
  error.value = ''
  try {
    await portalCall('create_notice', { ...noticeForm })
    showNoticeModal.value = false
    noticeForm.title = ''
    noticeForm.content = ''
    notices.value = await portalCall('get_notices')
    toast.success('Campus notice posted to feed')
  } catch (err) {
    error.value = err.message || 'Failed to post notice'
    toast.error(error.value)
  }
}

async function removeNotice(name) {
  error.value = ''
  try {
    await portalCall('delete_notice', { name })
    notices.value = await portalCall('get_notices')
    toast.info('Notice removed')
  } catch (err) {
    error.value = err.message || 'Failed to delete notice'
    toast.error(error.value)
  }
}

onMounted(async () => {
  try {
    const [ov, nList] = await Promise.all([
      portalCall('get_admin_overview'),
      portalCall('get_notices'),
    ])
    data.value = ov
    notices.value = nList || []
  } catch (err) {
    error.value = err.message || 'Failed to load admin overview'
  }
})
</script>
