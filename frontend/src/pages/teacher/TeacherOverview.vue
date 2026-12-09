<template>
  <div class="max-w-6xl mx-auto flex flex-col gap-5">
    <!-- Odoo Clean White Header Strip -->
    <div class="odoo-card px-5 py-4 flex flex-wrap items-center justify-between gap-4">
      <div class="flex items-center gap-3.5">
        <img
          v-if="profileImage && !avatarError"
          :src="profileImage"
          :alt="data.profile?.full_name || 'Instructor'"
          @error="avatarError = true"
          class="h-12 w-12 rounded-xl object-cover border border-[#DEE2E6] shrink-0 bg-slate-100"
        />
        <div
          v-else
          class="h-12 w-12 rounded-xl bg-[#017E84] text-white font-bold text-base flex items-center justify-center shrink-0"
        >
          {{ authorInitials(data.profile?.full_name || auth.user?.full_name || 'FC') }}
        </div>
        <div>
          <div class="flex items-center gap-2 text-xs font-medium text-[#714B67]">
            <span class="h-2 w-2 rounded-full bg-[#017E84]" />
            <span>{{ data.profile?.program || 'Faculty' }} · Fall 2026</span>
          </div>
          <h2 class="mt-1 text-xl font-bold tracking-tight text-gray-900">
            Welcome, {{ data.profile?.full_name || 'Instructor' }}
          </h2>
          <p class="text-xs text-gray-500 mt-0.5 tabular-nums">
            {{ data.today_classes?.length ?? 0 }} class(es) today · {{ data.assigned_sections?.length ?? 0 }} assigned section(s)
          </p>
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <router-link to="/teacher/attendance" class="odoo-btn-primary">
          <ClipboardCheck class="h-3.5 w-3.5" />
          Mark Attendance
        </router-link>
        <router-link to="/teacher/gradebook" class="odoo-btn-secondary">
          <GraduationCap class="h-3.5 w-3.5 text-[#017E84]" />
          Open Gradebook
        </router-link>
      </div>
    </div>

    <div v-if="error" class="rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
      {{ error }}
    </div>

    <!-- KPI Cards -->
    <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
      <router-link to="/teacher/timetable" class="odoo-card border-t-2 border-t-[#714B67] p-4 hover:shadow-md transition">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Today's Classes</span>
          <div class="h-8 w-8 rounded-lg bg-[#F6EFF4] text-[#714B67] flex items-center justify-center">
            <Calendar class="h-4 w-4" />
          </div>
        </div>
        <p class="mt-2 text-2xl font-bold text-gray-900 tabular-nums">{{ data.today_classes?.length ?? 0 }}</p>
        <p class="mt-1 text-xs text-gray-500">{{ todayLabel }}</p>
      </router-link>

      <router-link to="/teacher/attendance" class="odoo-card border-t-2 border-t-amber-500 p-4 hover:shadow-md transition">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Awaiting Attendance</span>
          <div class="h-8 w-8 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center">
            <ClipboardCheck class="h-4 w-4" />
          </div>
        </div>
        <p
          class="mt-2 text-2xl font-bold tabular-nums"
          :class="(data.awaiting_attendance || 0) > 0 ? 'text-amber-600' : 'text-emerald-600'"
        >
          {{ data.awaiting_attendance ?? 0 }}
        </p>
        <p class="mt-1 text-xs text-gray-500">Classes unmarked today</p>
      </router-link>

      <router-link to="/teacher/leaves" class="odoo-card border-t-2 border-t-[#017E84] p-4 hover:shadow-md transition">
        <div class="flex items-center justify-between">
          <span class="text-[11px] font-semibold text-gray-500 uppercase tracking-wider">Pending Leaves</span>
          <div class="h-8 w-8 rounded-lg bg-[#E6F4F5] text-[#017E84] flex items-center justify-center">
            <FileText class="h-4 w-4" />
          </div>
        </div>
        <p class="mt-2 text-2xl font-bold text-[#017E84] tabular-nums">{{ data.pending_leaves_count ?? 0 }}</p>
        <p class="mt-1 text-xs text-gray-500">Across your assigned sections →</p>
      </router-link>
    </div>

    <!-- Today's Schedule + Campus Chatter -->
    <div class="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <div class="lg:col-span-2 flex flex-col gap-5">
        <!-- Today's Teaching Schedule -->
        <div class="odoo-card overflow-hidden">
          <div class="px-5 py-3 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
            <h3 class="text-sm font-semibold text-gray-900">Today's Teaching Schedule</h3>
            <router-link to="/teacher/timetable" class="text-xs font-semibold text-[#714B67] hover:underline">
              My Timetable →
            </router-link>
          </div>
          <div v-if="data.today_classes?.length" class="divide-y divide-[#E5E7EB]">
            <div
              v-for="cls in data.today_classes"
              :key="cls.name"
              class="px-5 py-3.5 flex flex-wrap items-center justify-between gap-3 hover:bg-[#F9FAFB] transition"
            >
              <div>
                <div class="text-sm font-semibold text-gray-900">{{ cls.course_name }}</div>
                <div class="text-xs text-gray-500 mt-0.5">Section: {{ cls.student_group }}</div>
              </div>
              <div class="flex items-center gap-2">
                <span
                  class="odoo-pill"
                  :class="cls.is_lab ? 'odoo-pill-info' : 'odoo-pill-neutral'"
                >
                  {{ cls.room }}
                </span>
                <span class="odoo-pill odoo-pill-plum tabular-nums">
                  {{ cls.from_time?.slice(0, 5) }} – {{ cls.to_time?.slice(0, 5) }}
                </span>
                <router-link
                  :to="`/teacher/attendance?schedule=${cls.name}`"
                  class="odoo-pill transition"
                  :class="cls.attendance_marked ? 'odoo-pill-success' : 'odoo-pill-warning hover:bg-amber-100'"
                >
                  {{ cls.attendance_marked ? 'Marked' : 'Mark Now →' }}
                </router-link>
              </div>
            </div>
          </div>
          <div v-else class="px-5 py-8 text-center text-xs text-gray-500">
            No classes scheduled for today.
          </div>
        </div>

        <!-- Assigned Sections & Subjects -->
        <div class="odoo-card overflow-hidden">
          <div class="px-5 py-3 bg-[#F8F9FA] border-b border-[#DEE2E6]">
            <h3 class="text-sm font-semibold text-gray-900">Assigned Sections & Subjects</h3>
          </div>
          <div v-if="data.assigned_sections?.length" class="grid grid-cols-1 md:grid-cols-2 gap-3.5 p-4">
            <div
              v-for="sec in data.assigned_sections"
              :key="sec.name"
              class="rounded-lg border border-[#DEE2E6] bg-white p-3.5 flex flex-col gap-2"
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
        <div v-if="notices.length" class="divide-y divide-[#E5E7EB] max-h-[500px] overflow-y-auto">
          <div v-for="n in notices" :key="n.name" class="p-4 flex gap-3 hover:bg-[#F9FAFB] transition">
            <div
              class="h-8 w-8 rounded-full flex items-center justify-center text-[11px] font-bold shrink-0"
              :class="n.priority === 'Important' ? 'bg-rose-100 text-rose-700' : 'bg-[#F6EFF4] text-[#714B67]'"
            >
              {{ authorInitials(n.author) }}
            </div>
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <span class="text-xs font-semibold text-gray-900 truncate">{{ n.author || 'Faculty' }}</span>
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
            </div>
          </div>
        </div>
        <div v-else class="px-5 py-8 text-center text-xs text-gray-500">No campus notices.</div>
      </div>
    </div>

    <!-- Post Notice Modal -->
    <div v-if="showNoticeModal" class="fixed inset-0 z-50 bg-gray-900/50 backdrop-blur-[1px] flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-md w-full shadow-2xl border border-[#DEE2E6] overflow-hidden">
        <div class="px-5 py-3.5 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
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
            <textarea v-model="noticeForm.content" rows="3" class="odoo-input" />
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
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { portalCall, resolveFileUrl } from '@/lib/api'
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
