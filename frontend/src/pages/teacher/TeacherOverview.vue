<template>
  <div class="arrive flex flex-col gap-5">
    <DashboardHero
      :eyebrow="[data.profile?.program || 'Faculty', auth.schoolInfo?.academic_term_label].filter(Boolean).join(' · ')"
      :title="`${greeting}, ${data.profile?.full_name || auth.user?.full_name || 'Instructor'}`"
      :subtitle="`${$plural(data.today_classes?.length ?? 0, 'class')} today · ${$plural(data.assigned_sections?.length, 'assigned section')}`"
    >
      <template #avatar>
        <img
          v-if="profileImage && !avatarError"
          :src="profileImage"
          :alt="data.profile?.full_name || 'Faculty'"
          @error="avatarError = true"
          class="mb-5 h-14 w-14 rounded-2xl object-cover bg-navy-soft"
        />
        <div v-else class="mb-5 h-14 w-14 rounded-2xl bg-gold text-navy font-display font-bold text-xl flex items-center justify-center">
          {{ authorInitials(data.profile?.full_name || auth.user?.full_name || 'Fa') }}
        </div>
      </template>
      <template #actions>
        <router-link to="/teacher/attendance" class="btn-gold">
          <ClipboardCheck class="h-4 w-4" />
          Mark Attendance
        </router-link>
        <router-link to="/teacher/gradebook" class="btn-ghost">
          <GraduationCap class="h-4 w-4" />
          Open Gradebook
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
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <StatCard :icon="Calendar" label="Classes today" :value="data.today_classes?.length ?? 0" tone="brand" to="/teacher/timetable" :hint="todayLabel" />
      <StatCard :icon="ClipboardCheck" label="Attendance to mark" :value="data.awaiting_attendance ?? 0" :tone="data.awaiting_attendance ? 'warn' : 'good'" to="/teacher/attendance" :meter="data.today_classes?.length ? ((data.today_classes.length - data.awaiting_attendance) / data.today_classes.length) * 100 : 100" :hint="data.awaiting_attendance ? `${(data.today_classes?.length ?? 0) - data.awaiting_attendance} of ${data.today_classes?.length ?? 0} marked today` : 'All caught up'" />
      <StatCard :icon="FileText" label="Leave requests" :value="data.pending_leaves_count ?? 0" tone="tide" to="/teacher/leaves" :hint="data.pending_leaves_count ? 'Waiting for your decision' : 'Nothing waiting'" />
    </div>

    <!-- Today's Schedule + Campus Chatter -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <div class="lg:col-span-2 flex flex-col gap-5">
        <!-- Today's Teaching Schedule -->
        <div class="odoo-card overflow-hidden">
        <div class="px-5 pt-5 pb-3 flex items-center justify-between gap-3">
          <h3 class="text-lg font-bold text-gray-900">Today's Teaching Schedule</h3>
          <router-link to="/teacher/timetable" class="text-sm font-semibold text-brand hover:underline">My timetable</router-link>
        </div>
          <ol v-if="data.today_classes?.length" class="px-5 pb-5">
            <li v-for="cls in data.today_classes" :key="cls.name" :class="phase(cls) === 'done' && cls.attendance_marked ? 'opacity-60' : ''" class="group grid grid-cols-[58px_1fr] gap-x-4">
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
                    <div class="text-xs text-gray-600">Section {{ cls.student_group }} · {{ cls.room }}</div>
                  </div>
                  <router-link
                    :to="`/teacher/attendance?schedule=${cls.name}`"
                    :class="cls.attendance_marked ? 'odoo-pill odoo-pill-success' : 'odoo-btn-primary !py-1.5 !text-xs'"
                  >
                    {{ cls.attendance_marked ? 'Marked' : 'Mark Now' }}
                  </router-link>
                </div>
              </div>
            </li>
          </ol>
          <div v-else class="px-5 pt-4 pb-10 text-center text-sm text-gray-500">
            No classes scheduled for today.
          </div>
        </div>

        <!-- Assigned Sections & Subjects -->
        <div class="odoo-card overflow-hidden">
          <div class="px-5 pt-5 pb-1">
            <h3 class="text-lg font-bold text-gray-900">Assigned Sections & Subjects</h3>
          </div>
          <div v-if="data.assigned_sections?.length" class="grid grid-cols-1 md:grid-cols-2 gap-3.5 p-4">
            <div
              v-for="sec in data.assigned_sections"
              :key="sec.name"
              class="rounded-lg border border-line bg-white p-3.5 flex flex-col gap-2"
            >
              <div class="flex items-center justify-between">
                <div>
                  <div class="text-sm font-semibold text-gray-900">{{ sec.student_group_name }}</div>
                  <div class="text-xs text-gray-500">{{ sec.program }} · {{ sec.academic_year }}</div>
                </div>
                <span class="odoo-pill odoo-pill-neutral tabular-nums">
                  {{ sec.student_count }} students
                </span>
              </div>
              <div v-if="sec.attendance_pct != null" class="flex items-center gap-3 text-xs text-gray-600">
                <span class="flex-1 h-1.5 rounded-full bg-gray-100 overflow-hidden">
                  <span class="block h-full rounded-full" :class="sec.attendance_pct >= 75 ? 'bg-emerald-600' : 'bg-rose-500'" :style="{ width: `${sec.attendance_pct}%` }" />
                </span>
                {{ sec.attendance_pct }}% attendance
              </div>
              <div class="flex flex-wrap gap-1.5 pt-1">
                <span
                  v-for="course in sec.courses"
                  :key="course"
                  class="odoo-pill odoo-pill-plum"
                >
                  {{ course }}
                </span>
              </div>
            </div>
          </div>
          <div v-else class="px-5 py-8 text-center text-xs text-gray-500">
            No sections assigned.
          </div>
        </div>
      </div>

      <!-- Campus Chatter Feed -->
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
        <div v-if="notices.length" class="divide-y divide-line-soft max-h-[500px] overflow-y-auto">
          <div v-for="n in notices" :key="n.name" class="px-5 py-4 flex gap-3 hover:bg-panel transition">
            <div
              class="h-9 w-9 rounded-xl flex items-center justify-center text-xs font-bold shrink-0"
              :class="n.priority === 'Important' ? 'bg-rose-100 text-rose-700' : 'bg-brand-soft text-brand'"
            >
              {{ authorInitials(n.author) }}
            </div>
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-semibold text-gray-900 truncate">{{ n.author || 'Faculty' }}</span>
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
            </div>
          </div>
        </div>
        <div v-else class="px-5 py-8 text-center text-xs text-gray-500">No campus notices.</div>
      </div>
    </div>

    <!-- Post Notice Modal -->
    <div v-if="showNoticeModal" class="fixed inset-0 z-50 bg-gray-900/50 modal-scrim flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-md w-full shadow-2xl border border-line overflow-hidden">
        <div class="px-5 py-3.5 bg-panel border-b border-line flex items-center justify-between">
          <h3 class="text-sm font-bold text-gray-900">Post Student Notice</h3>
          <button type="button" @click="showNoticeModal = false" class="text-gray-400 hover:text-gray-600">
            <X class="h-4 w-4" />
          </button>
        </div>
        <div class="p-5 space-y-3.5 text-xs">
          <div>
            <label class="block font-semibold text-gray-700 mb-1">Title *</label>
            <input v-model="noticeForm.title" type="text" class="odoo-input" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block font-semibold text-gray-700 mb-1">Audience</label>
              <select v-model="noticeForm.audience" class="odoo-input">
                <option value="Students">All Students</option>
                <option v-for="p in data.notice_programs || []" :key="p" :value="p">{{ p }}</option>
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
            <textarea v-model="noticeForm.content" rows="3" class="odoo-input" />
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
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { portalCall, resolveFileUrl } from '@/lib/api'
import DashboardHero from '@/components/DashboardHero.vue'
import StatCard from '@/components/StatCard.vue'
import LivePanel from '@/components/LivePanel.vue'
import { minutesNow, toMinutes } from '@/lib/clock'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { Calendar, ClipboardCheck, FileText, GraduationCap, MessageSquare, X } from 'lucide-vue-next'

const auth = useAuthStore()
const toast = useToastStore()
const data = ref({})
const notices = ref([])
const showNoticeModal = ref(false)
const noticeForm = reactive({ title: '', audience: 'Students', priority: 'Normal', content: '' })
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

function authorInitials(name) {
  return (name || 'FC')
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
    toast.success('Student notice posted')
  } catch (err) {
    error.value = err.message || 'Failed to post notice'
    toast.error(error.value)
  }
}

async function loadOverview() {
  try {
    const [ov, nList] = await Promise.all([
      portalCall('get_teacher_overview'),
      portalCall('get_notices'),
    ])
    data.value = ov
    if (ov?.profile) {
      auth.user = ov.profile
    }
    notices.value = nList || []
  } catch (err) {
    error.value = err.message || 'Failed to load teacher overview'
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
