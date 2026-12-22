<template>
  <div class="flex flex-col h-screen w-screen overflow-hidden bg-[#F5F6F8] print:h-auto print:overflow-visible print:bg-white">
    <!-- Odoo 17/18 Deep Plum Top Navbar -->
    <header class="h-12 bg-[#714B67] text-white shrink-0 border-b border-[#5D3D55] px-3 sm:px-4 flex items-center justify-between gap-2 z-30 print:hidden">
      <!-- Left: 9-Dot Launcher + Brand + Horizontal Module Links -->
      <div class="flex items-center gap-1.5 min-w-0">
        <!-- 9-Dot App Grid Button -->
        <button
          type="button"
          @click="toggleAppLauncher"
          class="h-8 w-8 rounded-md flex items-center justify-center text-white/90 hover:bg-white/15 hover:text-white transition shrink-0"
          :class="appLauncherOpen ? 'bg-white/20 text-white' : ''"
          title="Home Menu (Apps)"
          aria-label="Open App Launcher"
        >
          <svg class="h-4 w-4" viewBox="0 0 16 16" fill="currentColor">
            <circle cx="2.5" cy="2.5" r="1.4" />
            <circle cx="8" cy="2.5" r="1.4" />
            <circle cx="13.5" cy="2.5" r="1.4" />
            <circle cx="2.5" cy="8" r="1.4" />
            <circle cx="8" cy="8" r="1.4" />
            <circle cx="13.5" cy="8" r="1.4" />
            <circle cx="2.5" cy="13.5" r="1.4" />
            <circle cx="8" cy="13.5" r="1.4" />
            <circle cx="13.5" cy="13.5" r="1.4" />
          </svg>
        </button>

        <!-- Active App / Brand -->
        <router-link
          :to="homePath"
          class="flex items-center gap-2 rounded-md px-2 py-1 hover:bg-white/10 transition shrink-0"
        >
          <div class="h-6 w-6 rounded bg-white/15 flex items-center justify-center">
            <GraduationCap class="h-3.5 w-3.5 text-white" />
          </div>
          <span class="text-sm font-semibold tracking-tight text-white truncate max-w-[140px] sm:max-w-none">
            {{ auth.schoolInfo?.name || 'Demo University' }}
          </span>
        </router-link>

        <span class="hidden lg:inline-block h-4 w-px bg-white/20 mx-1 shrink-0" />

        <!-- Horizontal Role Module Links (Desktop) -->
        <nav class="hidden lg:flex items-center gap-0.5 overflow-x-auto no-scrollbar">
          <router-link
            v-for="item in navItems"
            :key="item.to"
            :to="item.to"
            class="px-2.5 py-1.5 rounded-md text-[13px] font-medium whitespace-nowrap transition-colors"
            :class="
              isActive(item.to)
                ? 'bg-white/20 text-white font-semibold shadow-xs'
                : 'text-white/85 hover:bg-white/10 hover:text-white'
            "
          >
            {{ item.shortLabel || item.label }}
          </router-link>
        </nav>

        <!-- Mobile Menu Toggle -->
        <button
          type="button"
          @click="mobileMenuOpen = !mobileMenuOpen"
          class="lg:hidden ml-1 h-8 px-2 rounded-md flex items-center gap-1 text-xs font-medium text-white/90 hover:bg-white/15 transition"
        >
          <Menu class="h-4 w-4" />
          <span class="hidden sm:inline">{{ pageTitle }}</span>
        </button>
      </div>

      <!-- Right: Ctrl+K, Term Pill, Role Badge, Desk Link (Admin), User Avatar Dropdown -->
      <div class="flex items-center gap-1.5 sm:gap-2 shrink-0">
        <!-- Ctrl+K Trigger -->
        <button
          type="button"
          @click="commandOpen = true"
          class="hidden sm:inline-flex items-center gap-2 rounded-md bg-white/10 hover:bg-white/20 border border-white/15 px-2.5 py-1 text-xs text-white/90 transition"
          title="Quick Command Palette (Ctrl+K)"
        >
          <Search class="h-3.5 w-3.5 text-white/75" />
          <span class="hidden xl:inline text-white/80">Search...</span>
          <kbd class="rounded bg-black/20 px-1.5 py-0.2 text-[10px] font-semibold text-white/90">⌘K</kbd>
        </button>

        <!-- Active Term Pill -->
        <div
          class="hidden md:inline-flex items-center gap-1.5 rounded-md bg-white/10 border border-white/15 px-2.5 py-1 text-[11px] font-medium text-white/95"
          :title="`${auth.schoolInfo?.academic_year || '2026-27'} · ${auth.schoolInfo?.academic_term_label || auth.schoolInfo?.academic_term || 'Fall 2026'}`"
        >
          <Calendar class="h-3 w-3 text-white/80" />
          <span>{{ auth.schoolInfo?.academic_year || '2026-27' }} · {{ auth.schoolInfo?.academic_term_label || auth.schoolInfo?.academic_term || 'Fall 2026' }}</span>
        </div>

        <!-- Role Badge -->
        <span
          class="hidden sm:inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-semibold tracking-wide"
          :class="roleBadgeClass"
        >
          {{ roleShortLabel }}
        </span>

        <!-- Open Frappe Desk (Admin only) -->
        <a
          v-if="auth.isAdmin"
          href="/desk"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex items-center gap-1 rounded-md bg-white/10 hover:bg-white/20 border border-white/15 px-2 py-1 text-xs font-medium text-white transition"
          title="Open Frappe Desk"
        >
          <ExternalLink class="h-3.5 w-3.5" />
          <span class="hidden xl:inline">Desk</span>
        </a>

        <!-- User Avatar Dropdown -->
        <div class="relative" ref="userMenuRef">
          <button
            type="button"
            @click="userMenuOpen = !userMenuOpen"
            class="flex items-center gap-2 rounded-md pl-1.5 pr-2 py-1 hover:bg-white/15 transition"
          >
            <img
              v-if="auth.user?.image && !avatarError"
              :src="resolveFileUrl(auth.user.image)"
              :alt="auth.user?.full_name || 'User'"
              @error="avatarError = true"
              class="h-7 w-7 rounded-md object-cover border border-white/25 shrink-0 bg-white/10"
            />
            <div
              v-else
              class="h-7 w-7 rounded-md bg-[#017E84] border border-white/25 text-white text-xs font-bold flex items-center justify-center shrink-0"
            >
              {{ initials }}
            </div>
            <span class="hidden md:inline text-xs font-medium text-white max-w-[120px] truncate">
              {{ auth.user?.full_name }}
            </span>
            <ChevronDown class="h-3.5 w-3.5 text-white/75" />
          </button>

          <!-- Dropdown Menu -->
          <div
            v-if="userMenuOpen"
            class="absolute right-0 mt-1.5 w-64 rounded-lg border border-[#DEE2E6] bg-white text-gray-800 shadow-xl py-1.5 z-50"
          >
            <div class="px-3.5 py-2.5 border-b border-[#E5E7EB]">
              <div class="text-xs font-bold text-gray-900 truncate">{{ auth.user?.full_name }}</div>
              <div class="text-[11px] text-gray-500 truncate">{{ auth.user?.email || auth.user?.user }}</div>
              <div class="mt-1.5 flex flex-wrap items-center gap-1.5">
                <span class="odoo-pill odoo-pill-plum">{{ roleLabel }}</span>
                <span
                  v-if="auth.user?.program && auth.isStudent"
                  class="odoo-pill odoo-pill-info"
                >
                  {{ auth.user.program }} · {{ auth.user.section }}
                </span>
              </div>
            </div>

            <div class="py-1">
              <button
                v-if="auth.isStudent"
                type="button"
                @click="openStudentIdCard"
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-medium text-gray-700 hover:bg-[#F6EFF4] hover:text-[#714B67] transition text-left"
              >
                <IdCard class="h-4 w-4" />
                <span>View Student ID Card</span>
              </button>
              <button
                type="button"
                @click="commandOpen = true; userMenuOpen = false"
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-medium text-gray-700 hover:bg-[#F6EFF4] hover:text-[#714B67] transition text-left"
              >
                <Search class="h-4 w-4" />
                <span>Command Palette (Ctrl+K)</span>
              </button>
              <button
                type="button"
                @click="openChangePassword"
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-medium text-gray-700 hover:bg-[#F6EFF4] hover:text-[#714B67] transition text-left"
              >
                <KeyRound class="h-4 w-4" />
                <span>Change Password</span>
              </button>
              <a
                v-if="auth.isAdmin"
                href="/desk"
                target="_blank"
                rel="noopener noreferrer"
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-medium text-gray-700 hover:bg-[#F6EFF4] hover:text-[#714B67] transition text-left"
              >
                <ExternalLink class="h-4 w-4" />
                <span>Open Frappe Desk ↗</span>
              </a>
            </div>

            <div class="border-t border-[#E5E7EB] pt-1">
              <button
                type="button"
                @click="handleSignOut"
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-semibold text-rose-600 hover:bg-rose-50 transition text-left"
              >
                <LogOut class="h-4 w-4" />
                <span>Sign Out</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </header>

    <!-- Mobile Module Drawer -->
    <div
      v-if="mobileMenuOpen"
      class="lg:hidden bg-white border-b border-[#DEE2E6] px-3 py-2 flex flex-wrap gap-1.5 shrink-0 print:hidden"
    >
      <router-link
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        @click="mobileMenuOpen = false"
        class="inline-flex items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium transition"
        :class="
          isActive(item.to)
            ? 'bg-[#714B67] text-white'
            : 'bg-[#F8F9FA] text-gray-700 hover:bg-[#F6EFF4] hover:text-[#714B67]'
        "
      >
        <component :is="item.icon" class="h-3.5 w-3.5" />
        <span>{{ item.label }}</span>
      </router-link>
    </div>

    <!-- Scrollable Page Body -->
    <main class="flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 py-4 sm:py-5 print:overflow-visible print:p-0">
      <router-view />
    </main>

    <!-- Odoo 9-Dot Full-Screen App Launcher Overlay -->
    <transition
      enter-active-class="transition duration-150 ease-out"
      enter-from-class="opacity-0 scale-[0.99]"
      enter-to-class="opacity-100 scale-100"
      leave-active-class="transition duration-100 ease-in"
      leave-from-class="opacity-100 scale-100"
      leave-to-class="opacity-0 scale-[0.99]"
    >
      <div
        v-if="appLauncherOpen"
        class="fixed inset-0 top-12 z-40 bg-[#F5F6F8]/95 backdrop-blur-md overflow-y-auto p-6 sm:p-10 print:hidden"
        @click.self="appLauncherOpen = false"
      >
        <div class="max-w-4xl mx-auto">
          <!-- Search input -->
          <div class="max-w-md mx-auto mb-8">
            <div class="relative">
              <Search class="h-4 w-4 text-gray-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
              <input
                ref="launcherSearchRef"
                v-model="launcherQuery"
                type="text"
                placeholder="Search apps & views..."
                class="w-full rounded-xl border border-[#DEE2E6] bg-white pl-10 pr-10 py-2.5 text-sm text-gray-900 shadow-sm focus:border-[#714B67] focus:outline-none focus:ring-2 focus:ring-[#714B67]/20"
              />
              <button
                type="button"
                @click="appLauncherOpen = false"
                class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-700"
                title="Close (Esc)"
              >
                <X class="h-4 w-4" />
              </button>
            </div>
          </div>

          <!-- Responsive Grid of Vibrant Squircle App Tiles -->
          <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-5 sm:gap-6">
            <button
              v-for="app in filteredApps"
              :key="app.to"
              type="button"
              @click="launchApp(app.to)"
              class="group flex flex-col items-center gap-2.5 rounded-xl p-4 hover:bg-white/80 hover:shadow-sm transition text-center"
            >
              <div
                class="w-16 h-16 rounded-xl shadow-sm flex items-center justify-center border transition-transform group-hover:-translate-y-0.5 group-hover:shadow-md"
                :class="app.tileClass"
              >
                <component :is="app.icon" class="h-7 w-7" :class="app.iconClass" />
              </div>
              <div>
                <div class="text-xs font-semibold text-gray-800 group-hover:text-[#714B67]">
                  {{ app.label }}
                </div>
                <div class="text-[11px] text-gray-500 mt-0.5 line-clamp-1">
                  {{ app.description }}
                </div>
              </div>
            </button>
          </div>
        </div>
      </div>
    </transition>

    <!-- Global Command Palette (Ctrl+K) -->
    <CommandPalette
      :open="commandOpen"
      :items="navItems"
      @close="commandOpen = false"
    />

    <!-- Student ID Card Modal (accessible from User Menu) -->
    <StudentIdCardModal :card="studentIdCard" @close="studentIdCard = null" />

    <!-- Change Password Modal (accessible from User Menu) -->
    <div v-if="pwModalOpen" class="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4 print:hidden">
      <div class="bg-white rounded-xl max-w-sm w-full p-6 shadow-xl border border-[#DEE2E6]">
        <h3 class="text-base font-bold text-gray-900">Change Password</h3>
        <p class="text-xs text-gray-500 mt-1">Minimum 8 characters required.</p>
        <form class="mt-4 space-y-3 text-xs" @submit.prevent="submitChangePassword">
          <div>
            <label class="block font-semibold text-gray-600 mb-1">Current Password</label>
            <input v-model="pwForm.current_password" type="password" required class="odoo-input !text-xs" />
          </div>
          <div>
            <label class="block font-semibold text-gray-600 mb-1">New Password</label>
            <input v-model="pwForm.new_password" type="password" required minlength="8" class="odoo-input !text-xs" />
          </div>
          <div>
            <label class="block font-semibold text-gray-600 mb-1">Confirm New Password</label>
            <input v-model="pwForm.confirm_password" type="password" required minlength="8" class="odoo-input !text-xs" />
          </div>
          <div v-if="pwError" class="rounded-md bg-rose-50 border border-rose-200 px-3 py-2 text-xs text-rose-700">
            {{ pwError }}
          </div>
          <div class="flex justify-end gap-2 pt-1">
            <button type="button" @click="pwModalOpen = false" class="odoo-btn-secondary">Cancel</button>
            <button type="submit" :disabled="pwSaving" class="odoo-btn-primary">
              {{ pwSaving ? 'Updating...' : 'Update Password' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import { portalCall, resolveFileUrl } from '@/lib/api'
import CommandPalette from '@/components/odoo/CommandPalette.vue'
import StudentIdCardModal from '@/components/StudentIdCardModal.vue'
import {
  LayoutDashboard,
  Calendar,
  UserCheck,
  GraduationCap,
  Banknote,
  FileText,
  BookOpen,
  Users,
  ClipboardCheck,
  Award,
  Settings,
  LogOut,
  Search,
  ChevronDown,
  ExternalLink,
  Menu,
  X,
  CreditCard as IdCard,
  History,
  KeyRound,
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const toast = useToastStore()

const appLauncherOpen = ref(false)
const launcherQuery = ref('')
const launcherSearchRef = ref(null)
const commandOpen = ref(false)
const userMenuOpen = ref(false)
const userMenuRef = ref(null)
const mobileMenuOpen = ref(false)
const studentIdCard = ref(null)
const avatarError = ref(false)
const pwModalOpen = ref(false)
const pwSaving = ref(false)
const pwError = ref('')
const pwForm = ref({ current_password: '', new_password: '', confirm_password: '' })

function openChangePassword() {
  userMenuOpen.value = false
  pwError.value = ''
  pwForm.value = { current_password: '', new_password: '', confirm_password: '' }
  pwModalOpen.value = true
}

async function submitChangePassword() {
  pwError.value = ''
  if (pwForm.value.new_password !== pwForm.value.confirm_password) {
    pwError.value = 'New passwords do not match.'
    return
  }
  pwSaving.value = true
  try {
    await portalCall('change_password', {
      current_password: pwForm.value.current_password,
      new_password: pwForm.value.new_password,
    })
    pwModalOpen.value = false
    toast.success('Password updated successfully.')
  } catch (err) {
    pwError.value = err.message || 'Unable to update password.'
  } finally {
    pwSaving.value = false
  }
}

watch(
  () => auth.user?.image,
  () => {
    avatarError.value = false
  }
)

function handleKeydown(e) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    appLauncherOpen.value = false
    commandOpen.value = !commandOpen.value
  } else if (e.key === 'Escape') {
    if (appLauncherOpen.value) appLauncherOpen.value = false
    if (userMenuOpen.value) userMenuOpen.value = false
  }
}

function handleClickOutside(e) {
  if (userMenuRef.value && !userMenuRef.value.contains(e.target)) {
    userMenuOpen.value = false
  }
}

function handleVisibilityRefresh() {
  if (document.visibilityState === 'visible' && auth.isAuthenticated) {
    auth.fetchMe()
  }
}

onMounted(() => {
  auth.fetchSchoolInfo()
  window.addEventListener('keydown', handleKeydown)
  document.addEventListener('click', handleClickOutside)
  document.addEventListener('visibilitychange', handleVisibilityRefresh)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', handleKeydown)
  document.removeEventListener('click', handleClickOutside)
  document.removeEventListener('visibilitychange', handleVisibilityRefresh)
})

watch(appLauncherOpen, async (open) => {
  if (open) {
    launcherQuery.value = ''
    await nextTick()
    launcherSearchRef.value?.focus()
  }
})

const homePath = computed(() => auth.homePathForRole(auth.role))

const navItems = computed(() => {
  if (auth.isStudent) {
    return [
      {
        label: 'Overview',
        shortLabel: 'Overview',
        description: 'Dashboard, notices & quick links',
        to: '/student',
        icon: LayoutDashboard,
        tileClass: 'bg-[#F6EFF4] border-[#E4D3DF]',
        iconClass: 'text-[#714B67]',
      },
      {
        label: 'Timetable',
        shortLabel: 'Timetable',
        description: 'Weekly class & exam schedule',
        to: '/student/timetable',
        icon: Calendar,
        tileClass: 'bg-[#E6F4F5] border-[#BCE3E5]',
        iconClass: 'text-[#017E84]',
      },
      {
        label: 'Attendance & Leaves',
        shortLabel: 'Attendance',
        description: 'Monthly heatmap & leave requests',
        to: '/student/attendance',
        icon: UserCheck,
        tileClass: 'bg-emerald-50 border-emerald-200',
        iconClass: 'text-emerald-700',
      },
      {
        label: 'Grades & Transcript',
        shortLabel: 'Grades',
        description: 'Results, GPA & printable report card',
        to: '/student/grades',
        icon: GraduationCap,
        tileClass: 'bg-indigo-50 border-indigo-200',
        iconClass: 'text-indigo-700',
      },
      {
        label: 'Fees',
        shortLabel: 'Fees',
        description: 'Invoices, UPI payment & receipts',
        to: '/student/fees',
        icon: Banknote,
        tileClass: 'bg-amber-50 border-amber-200',
        iconClass: 'text-amber-700',
      },
      {
        label: 'Hall Ticket',
        shortLabel: 'Hall Ticket',
        description: 'Download exam admit card',
        to: '/student/hall-ticket',
        icon: FileText,
        tileClass: 'bg-teal-50 border-teal-200',
        iconClass: 'text-teal-700',
      },
    ]
  }
  if (auth.isTeacher) {
    return [
      {
        label: 'Overview',
        shortLabel: 'Overview',
        description: 'Today classes & pending tasks',
        to: '/teacher',
        icon: LayoutDashboard,
        tileClass: 'bg-[#F6EFF4] border-[#E4D3DF]',
        iconClass: 'text-[#714B67]',
      },
      {
        label: 'My Timetable',
        shortLabel: 'Timetable',
        description: 'Teaching schedule & rooms',
        to: '/teacher/timetable',
        icon: Calendar,
        tileClass: 'bg-[#E6F4F5] border-[#BCE3E5]',
        iconClass: 'text-[#017E84]',
      },
      {
        label: 'Mark Attendance',
        shortLabel: 'Attendance',
        description: 'Daily roll call & submissions',
        to: '/teacher/attendance',
        icon: ClipboardCheck,
        tileClass: 'bg-emerald-50 border-emerald-200',
        iconClass: 'text-emerald-700',
      },
      {
        label: 'Leave Requests',
        shortLabel: 'Leaves',
        description: 'Approve or reject student leaves',
        to: '/teacher/leaves',
        icon: FileText,
        tileClass: 'bg-amber-50 border-amber-200',
        iconClass: 'text-amber-700',
      },
      {
        label: 'Gradebook',
        shortLabel: 'Gradebook',
        description: 'Score entry & grade publishing',
        to: '/teacher/gradebook',
        icon: GraduationCap,
        tileClass: 'bg-indigo-50 border-indigo-200',
        iconClass: 'text-indigo-700',
      },
      {
        label: 'Activity Logs',
        shortLabel: 'Logs',
        description: 'History of your portal changes',
        to: '/teacher/audit-logs',
        icon: History,
        tileClass: 'bg-slate-100 border-slate-200',
        iconClass: 'text-slate-700',
      },
    ]
  }
  return [
    {
      label: 'Overview',
      shortLabel: 'Overview',
      description: 'Campus KPIs & chatter feed',
      to: '/admin',
      icon: LayoutDashboard,
      tileClass: 'bg-[#F6EFF4] border-[#E4D3DF]',
      iconClass: 'text-[#714B67]',
    },
    {
      label: 'Admissions',
      shortLabel: 'Admissions',
      description: 'Applicant pipeline & enrollment',
      to: '/admin/admissions',
      icon: Users,
      tileClass: 'bg-[#E6F4F5] border-[#BCE3E5]',
      iconClass: 'text-[#017E84]',
    },
    {
      label: 'Academic Master',
      shortLabel: 'Academics',
      description: 'Students, faculty, programs & courses',
      to: '/admin/academics',
      icon: BookOpen,
      tileClass: 'bg-indigo-50 border-indigo-200',
      iconClass: 'text-indigo-700',
    },
    {
      label: 'Timetable',
      shortLabel: 'Timetable',
      description: 'Master schedule & room conflicts',
      to: '/admin/timetable',
      icon: Calendar,
      tileClass: 'bg-sky-50 border-sky-200',
      iconClass: 'text-sky-700',
    },
    {
      label: 'Attendance & Defaulters',
      shortLabel: 'Attendance',
      description: 'Low-attendance alerts & logs',
      to: '/admin/attendance',
      icon: UserCheck,
      tileClass: 'bg-emerald-50 border-emerald-200',
      iconClass: 'text-emerald-700',
    },
    {
      label: 'Exams & Promotion',
      shortLabel: 'Exams',
      description: 'Assessments, analytics & promotion',
      to: '/admin/exams',
      icon: Award,
      tileClass: 'bg-amber-50 border-amber-200',
      iconClass: 'text-amber-700',
    },
    {
      label: 'Hall Tickets',
      shortLabel: 'Hall Tickets',
      description: 'Class-wise sessions, release & overrides',
      to: '/admin/hall-tickets',
      icon: FileText,
      tileClass: 'bg-fuchsia-50 border-fuchsia-200',
      iconClass: 'text-fuchsia-700',
    },
    {
      label: 'Fees & Finance',
      shortLabel: 'Finance',
      description: 'Invoices, collections & receipts',
      to: '/admin/fees',
      icon: Banknote,
      tileClass: 'bg-teal-50 border-teal-200',
      iconClass: 'text-teal-700',
    },
    {
      label: 'Settings',
      shortLabel: 'Settings',
      description: 'Academic years, terms & defaults',
      to: '/admin/settings',
      icon: Settings,
      tileClass: 'bg-slate-100 border-slate-200',
      iconClass: 'text-slate-700',
    },
    {
      label: 'Audit Logs',
      shortLabel: 'Logs',
      description: 'Track teacher & admin changes',
      to: '/admin/audit-logs',
      icon: History,
      tileClass: 'bg-rose-50 border-rose-200',
      iconClass: 'text-rose-700',
    },
  ]
})

const filteredApps = computed(() => {
  const q = launcherQuery.value.trim().toLowerCase()
  if (!q) return navItems.value
  return navItems.value.filter(
    (a) =>
      a.label.toLowerCase().includes(q) ||
      (a.description || '').toLowerCase().includes(q)
  )
})

const pageTitle = computed(() => route.meta?.title || 'Overview')

const roleLabel = computed(() => {
  if (auth.isTeacher) return 'Teacher Portal'
  if (auth.isAdmin) return 'Admin Portal'
  return 'Student Portal'
})

const roleShortLabel = computed(() => {
  if (auth.isTeacher) return 'Teacher'
  if (auth.isAdmin) return 'Admin'
  return 'Student'
})

const roleBadgeClass = computed(() => {
  if (auth.isTeacher) return 'bg-white/15 text-white border border-white/20'
  if (auth.isAdmin) return 'bg-[#017E84] text-white border border-white/20'
  return 'bg-white/15 text-white border border-white/20'
})

const initials = computed(() => {
  const name = auth.user?.full_name || 'U'
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')
})

function isActive(path) {
  return route.path === path
}

function toggleAppLauncher() {
  appLauncherOpen.value = !appLauncherOpen.value
}

function launchApp(to) {
  appLauncherOpen.value = false
  router.push(to)
}

async function openStudentIdCard() {
  userMenuOpen.value = false
  try {
    studentIdCard.value = await portalCall('get_student_id_card')
  } catch (err) {
    toast.error(err.message || 'Unable to load ID card')
  }
}

async function handleSignOut() {
  userMenuOpen.value = false
  await auth.logout()
  router.replace('/login')
}
</script>
