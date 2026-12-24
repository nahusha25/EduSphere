<template>
  <div class="arrive flex flex-col gap-5">
    <DashboardHero
      :eyebrow="[data.profile?.program, data.profile?.section, auth.schoolInfo?.academic_year].filter(Boolean).join(' · ')"
      :title="`${greeting}, ${(data.profile?.full_name || auth.user?.full_name || 'Student').split(' ')[0]}`"
      :subtitle="`${todayLabel} · ${$plural(data.today_classes?.length ?? 0, 'class')} today`"
    >
      <template #avatar>
        <img
          v-if="profileImage && !avatarError"
          :src="profileImage"
          :alt="data.profile?.full_name || 'Student'"
          @error="avatarError = true"
          class="mb-5 h-14 w-14 rounded-2xl object-cover bg-navy-soft"
        />
        <div v-else class="mb-5 h-14 w-14 rounded-2xl bg-gold text-navy font-display font-bold text-xl flex items-center justify-center">
          {{ authorInitials(data.profile?.full_name || auth.user?.full_name || 'St') }}
        </div>
      </template>
      <template #actions>
        <router-link to="/student/fees" class="btn-gold">
          <Banknote class="h-4 w-4" />
          Pay Fees
        </router-link>
        <button type="button" @click="openIdCard" class="btn-ghost">
          <IdCard class="h-4 w-4" />
          View ID Card
        </button>
        <router-link to="/student/grades" class="btn-ghost">
          <Printer class="h-4 w-4" />
          Print Transcript
        </router-link>
      </template>
      <template v-if="data.today_classes" #live>
        <LivePanel :classes="data.today_classes" />
      </template>
    </DashboardHero>

    <div v-if="error" class="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
      {{ error }}
    </div>

    <!-- Key figures -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4 print:hidden">
      <StatCard :icon="UserCheck" label="Attendance" :value="data.attendance?.percentage ?? 0" :tone="(data.attendance?.percentage ?? 100) >= 75 ? 'good' : 'bad'" suffix="%" to="/student/attendance" :meter="data.attendance?.percentage ?? 0" :hint="`${data.attendance?.present ?? 0} of ${$plural(data.attendance?.total, 'session')}`" />
      <StatCard :icon="GraduationCap" label="GPA" :value="data.academics?.gpa ?? 0" tone="brand" :out-of="10" to="/student/grades" :meter="(data.academics?.gpa ?? 0) * 10" :hint="`${data.academics?.average_percentage ?? 0}% across ${$plural(data.academics?.graded_courses, 'course')}`" />
      <StatCard :icon="Banknote" label="Fees to pay" :value="data.fees?.pending_amount ?? 0" :tone="data.fees?.pending_amount ? 'warn' : 'good'" prefix="₹" to="/student/fees" :meter="feesPaidPct" :hint="data.fees?.pending_amount ? `${feesPaidPct}% paid, ${$plural(data.fees?.unpaid_count, 'unpaid invoice')}` : 'All fees are paid'" />
    </div>

    <!-- Two-Column Detail -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-5 print:hidden">
      <!-- Today's Classes Timeline -->
      <div class="lg:col-span-2 odoo-card overflow-hidden">
        <div class="px-5 pt-5 pb-3 flex items-center justify-between gap-3">
          <h3 class="text-lg font-bold text-gray-900">Today's Classes</h3>
          <router-link to="/student/timetable" class="text-sm font-semibold text-brand hover:underline">Full timetable</router-link>
        </div>
          <ol v-if="data.today_classes?.length" class="px-5 pb-5">
            <li v-for="cls in data.today_classes" :key="cls.name" :class="phase(cls) === 'done' ? 'opacity-60' : ''" class="group grid grid-cols-[58px_1fr] gap-x-4">
              <div class="pt-3 text-right">
                <div class="font-display text-base font-bold text-gray-900 tabular-nums">{{ clock(cls.from_time) }}</div>
                <div class="text-2xs text-gray-400 tabular-nums">{{ clock(cls.to_time) }}</div>
              </div>
              <div class="relative border-l-2 border-line pl-5 pb-3 group-last:pb-0">
                <span class="absolute -left-[7px] top-[18px] h-3 w-3 rounded-full border-2 border-white" :class="cls.is_lab ? 'bg-tide' : 'bg-brand'" />
                <div class="rounded-xl px-4 py-3 flex flex-wrap items-center justify-between gap-3 transition" :class="[cls.is_lab ? 'bg-tide-soft' : 'bg-brand-soft', phase(cls) === 'now' ? 'ring-2 ring-gold' : '']">
                  <div class="min-w-0">
                    <div class="text-sm font-semibold text-gray-900">
                      {{ cls.course_name }}
                      <span v-if="phase(cls) === 'now'" class="ml-1.5 rounded bg-gold px-1.5 py-0.5 text-3xs font-bold text-navy">Now</span>
                    </div>
                    <div class="text-xs text-gray-600">{{ cls.instructor_name }} · {{ cls.room }}</div>
                  </div>
                  <span
                    v-if="cls.attendance_status"
                    class="odoo-pill"
                    :class="cls.attendance_status === 'Present' ? 'odoo-pill-success' : cls.attendance_status === 'Absent' ? 'odoo-pill-danger' : 'odoo-pill-warning'"
                  >
                    {{ cls.attendance_status }}
                  </span>
                </div>
              </div>
            </li>
          </ol>
          <div v-else class="px-5 pt-4 pb-10 text-center text-sm text-gray-500">
            No classes scheduled for today.
          </div>
      </div>

      <!-- Announcements & Exam Alerts -->
      <div class="odoo-card overflow-hidden">
        <div class="px-5 pt-5 pb-3 flex items-center gap-2">
          <h3 class="text-lg font-bold text-gray-900">Alerts & Announcements</h3>
        </div>
        <div v-if="data.announcements?.length" class="divide-y divide-line-soft">
          <div v-for="(item, idx) in data.announcements" :key="idx" class="px-5 py-4">
            <div class="flex items-center justify-between gap-2">
              <span
                class="odoo-pill !py-0 !text-3xs"
                :class="item.type === 'Exam' ? 'odoo-pill-plum' : 'odoo-pill-warning'"
              >
                {{ item.type }}
              </span>
              <span class="text-2xs text-gray-400">{{ $date(item.date) }}</span>
            </div>
            <div class="mt-1.5 text-sm font-semibold text-gray-900">{{ item.title }}</div>
            <div class="text-xs text-gray-500 mt-0.5">{{ item.detail }}</div>
          </div>
        </div>
        <div v-else class="px-5 py-8 text-center text-xs text-gray-500">
          No upcoming alerts.
        </div>
      </div>
    </div>

    <!-- Campus Chatter Feed -->
    <div v-if="scoreBars.length" class="odoo-card p-5 sm:p-6 print:hidden">
      <div class="flex items-start justify-between gap-3 mb-5">
        <div>
          <h3 class="text-lg font-bold text-gray-900">Your marks</h3>
          <p class="text-sm text-gray-500">Average percentage in each course</p>
        </div>
        <router-link to="/student/grades" class="text-sm font-semibold text-brand hover:underline">All grades</router-link>
      </div>
      <ColumnChart :bars="scoreBars" :max="100" :height="180" label="Your marks by course" />
    </div>

    <div class="odoo-card overflow-hidden print:hidden">
      <div class="px-5 pt-5 pb-3 flex items-center justify-between">
        <div class="flex items-center gap-2">
          <h3 class="text-lg font-bold text-gray-900">Campus Chatter</h3>
        </div>
        <span class="text-xs text-gray-500 tabular-nums">{{ $plural(notices.length, 'notice') }}</span>
      </div>
      <div v-if="notices.length" class="divide-y divide-line-soft">
        <div v-for="n in notices" :key="n.name" class="px-5 py-4 flex gap-3 hover:bg-panel transition">
          <div
            class="h-9 w-9 rounded-xl flex items-center justify-center text-xs font-bold shrink-0"
            :class="n.priority === 'Important' ? 'bg-rose-100 text-rose-700' : 'bg-brand-soft text-brand'"
          >
            {{ authorInitials(n.author) }}
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center justify-between gap-2">
              <div class="flex flex-wrap items-center gap-1.5">
                <span class="text-xs font-semibold text-gray-900">{{ n.author || 'Campus Admin' }}</span>
                <span
                  class="odoo-pill !py-0 !text-3xs"
                  :class="n.priority === 'Important' ? 'odoo-pill-danger' : 'odoo-pill-info'"
                >
                  {{ n.priority }}
                </span>
                <span class="odoo-pill odoo-pill-neutral !py-0 !text-3xs">{{ n.audience }}</span>
              </div>
              <span class="text-2xs text-gray-400 shrink-0">{{ $date(n.date) }}</span>
            </div>
            <div class="mt-1 text-sm font-semibold text-gray-900">{{ n.title }}</div>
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
import DashboardHero from '@/components/DashboardHero.vue'
import StatCard from '@/components/StatCard.vue'
import LivePanel from '@/components/LivePanel.vue'
import ColumnChart from '@/components/ColumnChart.vue'
import { minutesNow, toMinutes } from '@/lib/clock'
import { plural } from '@/lib/format'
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
// Times arrive as "9:00:00" or "09:00:00"
function clock(value) {
  return (value || '').split(':').slice(0, 2).join(':')
}
const feesPaidPct = computed(() => {
  const { paid_amount: paid = 0, pending_amount: pending = 0 } = data.value.fees || {}
  return paid + pending ? Math.round((paid / (paid + pending)) * 100) : 100
})
const scoreBars = computed(() =>
  (data.value.academics?.scores || []).map((s) => ({
    label: s.course_name.split(' ')[0],
    full: s.course_name,
    value: s.percentage,
    text: `${s.percentage}%`,
    note: plural(s.exams, 'exam'),
    tone: s.percentage < 40 ? 'bad' : '',
  }))
)
/** done, now or later, for the timeline */
function phase(cls) {
  const now = minutesNow()
  if (toMinutes(cls.to_time) <= now) return 'done'
  return toMinutes(cls.from_time) <= now ? 'now' : 'later'
}
const greeting = (() => {
  const h = new Date().getHours()
  return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening'
})()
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
