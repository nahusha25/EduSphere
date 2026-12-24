<template>
  <div class="arrive flex flex-col gap-5">
    <DashboardHero
      :eyebrow="['Campus administration', auth.schoolInfo?.academic_year, auth.schoolInfo?.academic_term_label].filter(Boolean).join(' · ')"
      :title="`${auth.schoolInfo?.name || 'Demo University'} today`"
      :labels="(data.sections || []).map((s) => s.name)"
      :subtitle="`${data.students?.total ?? 0} students · ${data.faculty_count ?? 0} faculty · ${(data.sections || []).length} sections`"
    >
      <template #actions>
        <router-link to="/admin/admissions" class="btn-gold">
          <UserPlus class="h-4 w-4" />
          Enroll Student
        </router-link>
        <router-link to="/admin/timetable" class="btn-ghost">
          <Calendar class="h-4 w-4" />
          Schedule Class
        </router-link>
        <router-link to="/admin/fees" class="btn-ghost">
          <Banknote class="h-4 w-4" />
          Record Payment
        </router-link>
        <a href="/desk/education" target="_blank" rel="noopener noreferrer" class="btn-ghost" title="Open Frappe Desk">
          <ExternalLink class="h-4 w-4" />
          Desk
        </a>
      </template>
      <template v-if="data.today_classes" #live>
        <LivePanel :classes="data.today_classes" campus />
      </template>
    </DashboardHero>

    <div v-if="error" class="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
      {{ error }}
    </div>

    <!-- Key figures -->
    <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
      <StatCard :icon="Users" label="Active students" :value="data.students?.total ?? 0" tone="brand" to="/admin/academics" :hint="`${data.students?.bca ?? 0} BCA and ${data.students?.bba ?? 0} BBA`" />
      <StatCard :icon="BookOpen" label="Active faculty" :value="data.faculty_count ?? 0" tone="tide" to="/admin/academics" :hint="'Teaching this year'" />
      <StatCard :icon="UserCheck" label="Campus attendance" :value="data.attendance?.percentage ?? 0" :tone="(data.attendance?.percentage ?? 100) >= 75 ? 'good' : 'bad'" suffix="%" to="/admin/attendance" :hint="`${data.attendance?.present ?? 0} of ${data.attendance?.total ?? 0} on ${$date(data.attendance?.date)}`" />
      <StatCard :icon="GraduationCap" label="Admissions" :value="data.admissions?.total ?? 0" tone="warn" to="/admin/admissions" :hint="`${data.admissions?.applied ?? 0} to review, ${data.admissions?.approved ?? 0} ready to enroll`" />
    </div>

    <!-- Trends -->
    <div class="grid grid-cols-1 lg:grid-cols-5 gap-5">
      <div class="odoo-card p-5 sm:p-6 lg:col-span-3 min-w-0">
        <h3 class="text-lg font-bold text-gray-900">Attendance trend</h3>
        <p class="text-sm text-gray-500 mb-3">Share of students present on each marked day</p>
        <TrendChart v-if="attendancePoints.length" :points="attendancePoints" />
        <p v-else class="py-16 text-center text-sm text-gray-500">No attendance has been marked yet.</p>
      </div>
      <div class="odoo-card p-5 sm:p-6 lg:col-span-2 min-w-0">
        <h3 class="text-lg font-bold text-gray-900">Fees received</h3>
        <p class="text-sm text-gray-500 mb-5">Payments recorded in each month</p>
        <ColumnChart :bars="collectionBars" :height="196" label="Fees received by month" />
      </div>
    </div>

    <!-- Fee position -->
    <router-link to="/admin/fees" class="odoo-card block p-5 sm:p-6">
      <div class="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h3 class="text-lg font-bold text-gray-900">Fee collection</h3>
          <p class="text-sm text-gray-500 tabular-nums">₹{{ formatCurrency(feeTotal) }} billed in total</p>
        </div>
        <p class="text-3xl font-bold text-gray-900 tabular-nums">
          {{ feeTotal ? Math.round((feeParts[0].amount / feeTotal) * 100) : 0 }}%<span class="text-base font-semibold text-gray-400"> collected</span>
        </p>
      </div>
      <div class="mt-5 flex h-4 gap-[3px]">
        <div
          v-for="f in feeParts.filter((x) => x.amount > 0)"
          :key="f.label"
          class="first:rounded-l-full last:rounded-r-full transition-all duration-700"
          :class="f.bar"
          :style="{ width: `${(f.amount / feeTotal) * 100}%` }"
        />
        <div v-if="!feeTotal" class="w-full rounded-full bg-gray-100" />
      </div>
      <dl class="mt-5 grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div v-for="f in feeParts" :key="f.label">
          <dt class="flex items-center gap-2 text-sm text-gray-500">
            <span class="h-2.5 w-2.5 rounded-sm" :class="f.bar" />
            {{ f.label }}
          </dt>
          <dd class="mt-0.5 text-xl font-bold text-gray-900 tabular-nums">₹{{ formatCurrency(f.amount) }}</dd>
          <dd class="text-xs text-gray-500 tabular-nums">{{ $plural(f.count, 'invoice') }}</dd>
        </div>
      </dl>
    </router-link>

    <!-- Section-wise Quick Stats + Campus Chatter Feed -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <!-- Section-wise Quick Stats -->
      <div class="lg:col-span-2 odoo-card overflow-hidden">
        <div class="px-5 pt-5 pb-4 flex items-center justify-between">
          <h3 class="text-lg font-bold text-gray-900">Sections</h3>
          <router-link to="/admin/academics" class="text-sm font-semibold text-brand hover:underline">
            View all sections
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
                  <div class="flex items-center gap-3">
                    <div class="h-2 w-24 rounded-full bg-gray-100 overflow-hidden">
                      <div
                        class="h-full rounded-full"
                        :class="sec.attendance_pct >= 75 ? 'bg-emerald-600' : 'bg-rose-500'"
                        :style="{ width: `${sec.attendance_pct}%` }"
                      />
                    </div>
                    <span class="font-semibold tabular-nums">{{ sec.attendance_pct }}%</span>
                  </div>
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
        <div class="px-5 pt-5 pb-3 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <h3 class="text-lg font-bold text-gray-900">Campus Chatter</h3>
          </div>
          <button
            type="button"
            @click="showNoticeModal = true"
            class="odoo-btn-primary !py-1 !px-2.5 !text-xs"
          >
            + Post Notice
          </button>
        </div>

        <div v-if="notices.length" class="divide-y divide-line-soft max-h-[420px] overflow-y-auto">
          <div v-for="n in notices" :key="n.name" class="px-5 py-4 flex gap-3 hover:bg-panel transition">
            <div
              class="h-9 w-9 rounded-xl flex items-center justify-center text-xs font-bold shrink-0"
              :class="n.priority === 'Important' ? 'bg-rose-100 text-rose-700' : 'bg-brand-soft text-brand'"
            >
              {{ authorInitials(n.author) }}
            </div>
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-semibold text-gray-900 truncate">{{ n.author || 'Admin' }}</span>
                <span class="text-2xs text-gray-400 shrink-0">{{ $date(n.date) }}</span>
              </div>
              <div class="mt-1 flex flex-wrap items-center gap-1.5">
                <span
                  class="odoo-pill !py-0 !text-3xs"
                  :class="n.priority === 'Important' ? 'odoo-pill-danger' : 'odoo-pill-info'"
                >
                  {{ n.priority }}
                </span>
                <span class="odoo-pill odoo-pill-neutral !py-0 !text-3xs">{{ n.audience }}</span>
              </div>
              <div class="mt-1.5 text-sm font-semibold text-gray-900">{{ n.title }}</div>
              <p class="text-xs text-gray-600 mt-0.5 leading-relaxed">{{ n.content }}</p>
              <div class="mt-2 flex justify-end">
                <button
                  type="button"
                  @click="removeNotice(n.name)"
                  class="text-2xs font-medium text-rose-600 hover:text-rose-800 hover:underline"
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
    <div v-if="showNoticeModal" class="fixed inset-0 z-50 bg-gray-900/50 modal-scrim flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-md w-full shadow-2xl border border-line overflow-hidden">
        <div class="px-5 py-3.5 bg-panel border-b border-line flex items-center justify-between">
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
                <option v-for="p in data.programs || []" :key="p" :value="p">{{ p }}</option>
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
        <div class="px-5 py-3 bg-panel border-t border-line-soft flex justify-end gap-2">
          <button type="button" @click="showNoticeModal = false" class="odoo-btn-secondary">Cancel</button>
          <button type="button" @click="postNotice" class="odoo-btn-primary">Post Notice</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { portalCall } from '@/lib/api'
import DashboardHero from '@/components/DashboardHero.vue'
import StatCard from '@/components/StatCard.vue'
import LivePanel from '@/components/LivePanel.vue'
import TrendChart from '@/components/TrendChart.vue'
import ColumnChart from '@/components/ColumnChart.vue'
import { compactRupees } from '@/lib/format'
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

const attendancePoints = computed(() =>
  (data.value.attendance_trend || []).map((d) => ({
    label: d.date,
    value: d.percentage,
    note: `${d.present} of ${d.total} present`,
  }))
)
const collectionBars = computed(() =>
  (data.value.collections || []).map((c) => {
    const month = new Date(`${c.month}-01T00:00:00`)
    return {
      label: month.toLocaleDateString('en-US', { month: 'short' }),
      full: month.toLocaleDateString('en-US', { month: 'long', year: 'numeric' }),
      value: c.amount,
      text: compactRupees(c.amount),
      exact: `₹${formatCurrency(c.amount)}`,
    }
  })
)

const feeParts = computed(() => {
  const f = data.value.fees || {}
  return [
    { label: 'Collected', amount: f.collected_amount || 0, count: f.paid_count || 0, bar: 'bg-emerald-600' },
    { label: 'Pending', amount: f.pending_amount || 0, count: f.pending_count || 0, bar: 'bg-gold' },
    { label: 'Overdue', amount: f.overdue_amount || 0, count: f.overdue_count || 0, bar: 'bg-rose-500' },
  ]
})
const feeTotal = computed(() => feeParts.value.reduce((sum, f) => sum + f.amount, 0))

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
