<template>
  <div class="max-w-6xl mx-auto flex flex-col gap-5">
    <!-- Odoo Clean White Header Strip -->
    <div class="odoo-card px-5 py-4 flex flex-wrap items-center justify-between gap-4">
      <div class="flex items-center gap-3.5">
        <img
          v-if="profileImage && !avatarError"
          :src="profileImage"
          :alt="data.profile?.full_name || 'Student'"
          @error="avatarError = true"
          class="h-12 w-12 rounded-xl object-cover border border-[#DEE2E6] shrink-0 bg-slate-100"
        />
        <div
          v-else
          class="h-12 w-12 rounded-xl bg-[#714B67] text-white font-bold text-base flex items-center justify-center shrink-0"
        >
          {{ authorInitials(data.profile?.full_name || auth.user?.full_name || 'ST') }}
        </div>
        <div>
          <div class="flex items-center gap-2 text-xs font-medium text-[#714B67]">
            <span class="h-2 w-2 rounded-full bg-[#017E84]" />
            <span>{{ data.profile?.program || 'Student' }} · {{ data.profile?.section || '' }} · Academic Year 2026–27</span>
          </div>
          <h2 class="mt-1 text-xl font-bold tracking-tight text-gray-900">
            Welcome, {{ data.profile?.full_name || 'Student' }}
          </h2>
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <button type="button" @click="openIdCard" class="odoo-btn-secondary">
          <IdCard class="h-3.5 w-3.5 text-[#714B67]" />
          View ID Card
        </button>
        <router-link to="/student/grades" class="odoo-btn-secondary">
          <Printer class="h-3.5 w-3.5 text-[#017E84]" />
          Print Transcript
        </router-link>
        <router-link to="/student/fees" class="odoo-btn-primary">
          <Banknote class="h-3.5 w-3.5" />
          Pay Fees
        </router-link>
      </div>
    </div>

    <div v-if="error" class="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
      {{ error }}
    </div>

    <!-- KPI Cards -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <router-link to="/student/attendance" class="odoo-card border-t-2 border-t-[#017E84] p-4 hover:shadow-md transition">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Attendance</span>
          <div class="h-8 w-8 rounded-lg bg-[#E6F4F5] text-[#017E84] flex items-center justify-center">
            <UserCheck class="h-4 w-4" />
          </div>
        </div>
        <p class="mt-2 text-2xl font-bold text-gray-900 tabular-nums">{{ data.attendance?.percentage ?? 0 }}%</p>
        <p class="mt-1 text-xs text-gray-500 tabular-nums">
          {{ data.attendance?.present ?? 0 }} present out of {{ data.attendance?.total ?? 0 }} classes
        </p>
      </router-link>

      <router-link to="/student/grades" class="odoo-card border-t-2 border-t-[#714B67] p-4 hover:shadow-md transition">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Mid-Term Avg / GPA</span>
          <div class="h-8 w-8 rounded-lg bg-[#F6EFF4] text-[#714B67] flex items-center justify-center">
            <GraduationCap class="h-4 w-4" />
          </div>
        </div>
        <p class="mt-2 text-2xl font-bold text-gray-900 tabular-nums">
          {{ data.academics?.gpa ?? 0 }} <span class="text-sm font-semibold text-gray-400">/ 10</span>
        </p>
        <p class="mt-1 text-xs text-gray-500 tabular-nums">
          {{ data.academics?.average_percentage ?? 0 }}% across {{ data.academics?.graded_courses ?? 0 }} course(s)
        </p>
      </router-link>

      <router-link to="/student/fees" class="odoo-card border-t-2 border-t-amber-500 p-4 hover:shadow-md transition">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Pending Fees</span>
          <div class="h-8 w-8 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center">
            <Banknote class="h-4 w-4" />
          </div>
        </div>
        <p
          class="mt-2 text-2xl font-bold tabular-nums"
          :class="(data.fees?.pending_amount || 0) > 0 ? 'text-amber-600' : 'text-emerald-600'"
        >
          ₹{{ formatCurrency(data.fees?.pending_amount ?? 0) }}
        </p>
        <p class="mt-1 text-xs text-gray-500 tabular-nums">
          {{ data.fees?.unpaid_count ?? 0 }} unpaid invoice(s)
        </p>
      </router-link>
    </div>

    <!-- Two-Column Detail -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <!-- Today's Classes Timeline -->
      <div class="lg:col-span-2 odoo-card overflow-hidden">
        <div class="px-5 py-3 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
          <h3 class="text-sm font-semibold text-gray-900">Today's Classes</h3>
          <div class="flex items-center gap-3">
            <span class="text-xs text-gray-500">{{ todayLabel }}</span>
            <router-link to="/student/timetable" class="text-xs font-semibold text-[#714B67] hover:underline">
              Full Timetable →
            </router-link>
          </div>
        </div>
        <div v-if="data.today_classes?.length" class="divide-y divide-[#E5E7EB]">
          <div
            v-for="cls in data.today_classes"
            :key="cls.name"
            class="px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 hover:bg-[#F9FAFB] transition"
          >
            <div>
              <div class="text-sm font-semibold text-gray-900">{{ cls.course_name }}</div>
              <div class="text-xs text-gray-500 mt-0.5">{{ cls.instructor_name }}</div>
            </div>
            <div class="flex items-center gap-2">
              <span
                v-if="cls.attendance_status"
                class="odoo-pill"
                :class="cls.attendance_status === 'Present' ? 'odoo-pill-success' : cls.attendance_status === 'Absent' ? 'odoo-pill-danger' : 'odoo-pill-warning'"
              >
                {{ cls.attendance_status }}
              </span>
              <span
                class="odoo-pill"
                :class="cls.is_lab ? 'odoo-pill-info' : 'odoo-pill-neutral'"
              >
                {{ cls.room }}
              </span>
              <span class="odoo-pill odoo-pill-plum tabular-nums">
                {{ cls.from_time?.slice(0, 5) }} – {{ cls.to_time?.slice(0, 5) }}
              </span>
            </div>
          </div>
        </div>
        <div v-else class="px-5 py-8 text-center text-xs text-gray-500">
          No classes scheduled for today.
        </div>
      </div>

      <!-- Announcements & Exam Alerts -->
      <div class="odoo-card overflow-hidden">
        <div class="px-4 py-3 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center gap-2">
          <Bell class="h-4 w-4 text-[#017E84]" />
          <h3 class="text-sm font-semibold text-gray-900">Alerts & Announcements</h3>
        </div>
        <div v-if="data.announcements?.length" class="divide-y divide-[#E5E7EB]">
          <div v-for="(item, idx) in data.announcements" :key="idx" class="p-4">
            <div class="flex items-center justify-between gap-2">
              <span
                class="odoo-pill !py-0 !text-[10px]"
                :class="item.type === 'Exam' ? 'odoo-pill-plum' : 'odoo-pill-warning'"
              >
                {{ item.type }}
              </span>
              <span class="text-[11px] text-gray-400">{{ item.date }}</span>
            </div>
            <div class="mt-1.5 text-xs font-semibold text-gray-900">{{ item.title }}</div>
            <div class="text-xs text-gray-500 mt-0.5">{{ item.detail }}</div>
          </div>
        </div>
        <div v-else class="px-5 py-8 text-center text-xs text-gray-500">
          No upcoming alerts.
        </div>
      </div>
    </div>

    <!-- Campus Chatter Feed -->
    <div class="odoo-card overflow-hidden print:hidden">
      <div class="px-5 py-3 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
        <div class="flex items-center gap-2">
          <MessageSquare class="h-4 w-4 text-[#714B67]" />
          <h3 class="text-sm font-semibold text-gray-900">Campus Chatter</h3>
        </div>
        <span class="text-xs text-gray-500 tabular-nums">{{ notices.length }} notice(s)</span>
      </div>
      <div v-if="notices.length" class="divide-y divide-[#E5E7EB]">
        <div v-for="n in notices" :key="n.name" class="p-4 flex gap-3 hover:bg-[#F9FAFB] transition">
          <div
            class="h-8 w-8 rounded-full flex items-center justify-center text-[11px] font-bold shrink-0"
            :class="n.priority === 'Important' ? 'bg-rose-100 text-rose-700' : 'bg-[#F6EFF4] text-[#714B67]'"
          >
            {{ authorInitials(n.author) }}
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center justify-between gap-2">
              <div class="flex flex-wrap items-center gap-1.5">
                <span class="text-xs font-semibold text-gray-900">{{ n.author || 'Campus Admin' }}</span>
                <span
                  class="odoo-pill !py-0 !text-[10px]"
                  :class="n.priority === 'Important' ? 'odoo-pill-danger' : 'odoo-pill-info'"
                >
                  {{ n.priority }}
                </span>
                <span class="odoo-pill odoo-pill-neutral !py-0 !text-[10px]">{{ n.audience }}</span>
              </div>
              <span class="text-[11px] text-gray-400 shrink-0">{{ n.date }}</span>
            </div>
            <div class="mt-1 text-xs font-semibold text-gray-900">{{ n.title }}</div>
            <p class="text-xs text-gray-600 mt-0.5 leading-relaxed">{{ n.content }}</p>
          </div>
        </div>
      </div>
      <div v-else class="px-5 py-6 text-center text-xs text-gray-500">No campus notices.</div>
    </div>

    <StudentIdCardModal :card="idCard" @close="idCard = null" />
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { portalCall, resolveFileUrl } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'
import StudentIdCardModal from '@/components/StudentIdCardModal.vue'
import { UserCheck, GraduationCap, Banknote, CreditCard as IdCard, Printer, Bell, MessageSquare } from 'lucide-vue-next'

const auth = useAuthStore()
const data = ref({})
const notices = ref([])
const idCard = ref(null)
const error = ref('')
const avatarError = ref(false)
const profileImage = computed(() => resolveFileUrl(data.value?.profile?.image || auth.user?.image || ''))
watch(profileImage, () => {
  avatarError.value = false
})
const todayLabel = new Date().toLocaleDateString(undefined, { weekday: 'long', month: 'short', day: 'numeric' })

function formatCurrency(val) {
  return Number(val || 0).toLocaleString('en-IN')
}

function authorInitials(name) {
  return (name || 'CA')
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')
}

async function openIdCard() {
  try {
    idCard.value = await portalCall('get_student_id_card')
  } catch (err) {
    error.value = err.message || 'Failed to load ID card'
  }
}

async function loadOverview() {
  try {
    const [ov, nList] = await Promise.all([
      portalCall('get_student_overview'),
      portalCall('get_notices'),
    ])
    data.value = ov
    if (ov?.profile) {
      auth.user = ov.profile
    }
    notices.value = nList || []
  } catch (err) {
    error.value = err.message || 'Failed to load student overview'
  }
}

function handleVisibilityChange() {
  if (document.visibilityState === 'visible') {
    loadOverview()
  }
}

onMounted(() => {
  loadOverview()
  document.addEventListener('visibilitychange', handleVisibilityChange)
})

onUnmounted(() => {
  document.removeEventListener('visibilitychange', handleVisibilityChange)
})
</script>
