<template>
  <div class="flex h-screen w-screen overflow-hidden bg-canvas print:h-auto print:block print:overflow-visible print:bg-white">
    <!-- Sidebar (desktop) -->
    <aside class="hidden lg:flex w-[252px] shrink-0 flex-col sidebar text-white print:hidden">
      <router-link :to="homePath" class="flex items-center gap-3 px-5 pt-5 pb-6">
        <div class="h-9 w-9 rounded-xl bg-gold text-navy flex items-center justify-center shrink-0">
          <GraduationCap class="h-5 w-5" />
        </div>
        <div class="min-w-0">
          <div class="font-display text-lg font-bold truncate">{{ auth.schoolInfo?.name || 'Demo University' }}</div>
          <div class="text-2xs text-indigo-200">{{ roleLabel }}</div>
        </div>
      </router-link>

      <nav class="flex-1 overflow-y-auto no-scrollbar px-3 pb-4 space-y-0.5" aria-label="Main">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="group flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors"
          :class="isActive(item.to) ? 'bg-white text-navy font-semibold' : 'text-indigo-100 hover:bg-white/10 hover:text-white'"
          :aria-current="isActive(item.to) ? 'page' : undefined"
        >
          <component
            :is="item.icon"
            class="h-[18px] w-[18px] shrink-0"
            :class="isActive(item.to) ? 'text-brand' : 'text-indigo-300 group-hover:text-white'"
          />
          <span class="truncate">{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="mx-3 mb-4 rounded-xl bg-white/10 px-4 py-3">
        <div class="text-2xs text-indigo-200">Current term</div>
        <div class="mt-0.5 text-sm font-semibold">
          {{ auth.schoolInfo?.academic_term_label || auth.schoolInfo?.academic_term }}
        </div>
        <div class="text-2xs text-indigo-200 tabular-nums">{{ auth.schoolInfo?.academic_year }}</div>
      </div>
    </aside>

    <div class="flex min-w-0 flex-1 flex-col print:block">
    <!-- Top bar -->
    <header class="h-16 bg-white shrink-0 border-b border-line px-3 sm:px-6 flex items-center justify-between gap-2 z-30 print:hidden">
      <div class="flex items-center gap-1.5 sm:gap-2.5 min-w-0">
        <button
          type="button"
          @click="mobileMenuOpen = !mobileMenuOpen"
          class="lg:hidden h-9 w-9 rounded-md flex items-center justify-center text-gray-700 hover:bg-gray-100 transition shrink-0"
          aria-label="Menu"
          :aria-expanded="mobileMenuOpen"
        >
          <Menu class="h-5 w-5" />
        </button>
        <span class="lg:hidden font-display text-base font-bold text-gray-900 truncate">{{ pageTitle }}</span>

        <!-- 9-Dot App Grid Button -->
        <button
          type="button"
          @click="toggleAppLauncher"
          class="h-9 w-9 rounded-md flex items-center justify-center text-gray-600 hover:bg-gray-100 hover:text-brand transition shrink-0"
          :class="appLauncherOpen ? 'bg-brand-soft text-brand' : ''"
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

        <!-- Ctrl+K Trigger -->
        <button
          type="button"
          @click="commandOpen = true"
          class="hidden sm:inline-flex items-center gap-2 rounded-md bg-white hover:border-gray-300 border border-line px-3 py-2 text-xs text-gray-500 transition"
          title="Quick Command Palette (Ctrl+K)"
        >
          <Search class="h-3.5 w-3.5 text-gray-400" />
          <span class="hidden md:inline pr-10 xl:pr-24">Search...</span>
          <kbd class="rounded bg-gray-100 px-1.5 py-0.5 text-3xs font-semibold text-gray-500">⌘K</kbd>
        </button>

      </div>

      <!-- Right: Ctrl+K, Term Pill, Role Badge, Desk Link (Admin), User Avatar Dropdown -->
      <div class="flex items-center gap-1.5 sm:gap-2 shrink-0">

        <!-- Open Frappe Desk (Admin only) -->
        <a
          v-if="auth.isAdmin"
          href="/desk"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex items-center gap-1 rounded-lg bg-white hover:border-gray-300 border border-line px-2.5 py-2 text-xs font-medium text-gray-700 transition"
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
            class="flex items-center gap-2 rounded-md pl-1.5 pr-2 py-1 hover:bg-gray-100 transition"
          >
            <img
              v-if="auth.user?.image && !avatarError"
              :src="resolveFileUrl(auth.user.image)"
              :alt="auth.user?.full_name || 'User'"
              @error="avatarError = true"
              class="h-8 w-8 rounded-md object-cover shrink-0 bg-gray-100"
            />
            <div
              v-else
              class="h-8 w-8 rounded-md bg-navy text-white text-xs font-bold flex items-center justify-center shrink-0"
            >
              {{ initials }}
            </div>
            <span class="hidden md:inline text-xs font-semibold text-gray-800 max-w-[140px] truncate">
              {{ auth.user?.full_name }}
            </span>
            <ChevronDown class="h-3.5 w-3.5 text-gray-400" />
          </button>

          <!-- Dropdown Menu -->
          <div
            v-if="userMenuOpen"
            class="absolute right-0 mt-1.5 w-64 rounded-lg border border-line bg-white text-gray-800 shadow-xl py-1.5 z-50"
          >
            <div class="px-3.5 py-2.5 border-b border-line-soft">
              <div class="text-xs font-bold text-gray-900 truncate">{{ auth.user?.full_name }}</div>
              <div class="text-2xs text-gray-500 truncate">{{ auth.user?.email || auth.user?.user }}</div>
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
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-medium text-gray-700 hover:bg-brand-soft hover:text-brand transition text-left"
              >
                <IdCard class="h-4 w-4" />
                <span>View Student ID Card</span>
              </button>
              <button
                type="button"
                @click="commandOpen = true; userMenuOpen = false"
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-medium text-gray-700 hover:bg-brand-soft hover:text-brand transition text-left"
              >
                <Search class="h-4 w-4" />
                <span>Command Palette (Ctrl+K)</span>
              </button>
              <button
                type="button"
                @click="openChangePassword"
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-medium text-gray-700 hover:bg-brand-soft hover:text-brand transition text-left"
              >
                <KeyRound class="h-4 w-4" />
                <span>Change Password</span>
              </button>
              <a
                v-if="auth.isAdmin"
                href="/desk"
                target="_blank"
                rel="noopener noreferrer"
                class="w-full flex items-center gap-2.5 px-3.5 py-2 text-xs font-medium text-gray-700 hover:bg-brand-soft hover:text-brand transition text-left"
              >
                <ExternalLink class="h-4 w-4" />
                <span>Open Frappe Desk ↗</span>
              </a>
            </div>

            <div class="border-t border-line-soft pt-1">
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

    <!-- Mobile menu -->
    <div v-if="mobileMenuOpen" class="lg:hidden bg-navy px-3 py-3 grid grid-cols-2 gap-1 shrink-0 print:hidden">
      <router-link
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        @click="mobileMenuOpen = false"
        class="flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm font-medium transition"
        :class="isActive(item.to) ? 'bg-white text-navy' : 'text-indigo-100 hover:bg-white/10'"
      >
        <component :is="item.icon" class="h-4 w-4 shrink-0" />
        <span class="truncate">{{ item.shortLabel || item.label }}</span>
      </router-link>
    </div>

    <!-- Scrollable Page Body -->
    <main class="flex-1 min-h-0 overflow-y-auto px-4 sm:px-6 lg:px-8 pb-10 print:overflow-visible print:p-0">
      <div class="mx-auto w-full max-w-[1320px] pt-5 print:max-w-none print:pt-0">
        <router-view v-slot="{ Component, route: current }">
          <transition name="page">
            <component :is="Component" :key="current.path" />
          </transition>
        </router-view>
      </div>
    </main>
    </div>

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
        class="fixed inset-0 top-16 lg:left-[252px] z-40 bg-canvas backdrop-blur-md overflow-y-auto p-6 sm:p-10 print:hidden"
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
                class="w-full rounded-xl border border-line bg-white pl-10 pr-10 py-2.5 text-sm text-gray-900 shadow-sm focus:border-brand focus:outline-none focus:ring-2 focus:ring-brand/20"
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
                <div class="text-xs font-semibold text-gray-800 group-hover:text-brand">
                  {{ app.label }}
                </div>
                <div class="text-2xs text-gray-500 mt-0.5 line-clamp-1">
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
      :search-students="auth.isAdmin"
      @close="commandOpen = false"
    />

    <!-- Student ID Card Modal (accessible from User Menu) -->
    <StudentIdCardModal :card="studentIdCard" @close="studentIdCard = null" />

    <!-- Change Password Modal (accessible from User Menu) -->
    <div v-if="pwModalOpen" class="fixed inset-0 z-50 bg-slate-900/50 modal-scrim flex items-center justify-center p-4 print:hidden">
      <div class="bg-white rounded-xl max-w-sm w-full p-6 shadow-xl border border-line">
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
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch, provide } from 'vue'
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
        tileClass: 'bg-brand-soft border-brand-line',
        iconClass: 'text-brand',
      },
      {
        label: 'Timetable',
        shortLabel: 'Timetable',
        description: 'Weekly class & exam schedule',
        to: '/student/timetable',
        icon: Calendar,
        tileClass: 'bg-tide-soft border-tide-line',
        iconClass: 'text-tide',
      },
      {
        label: 'My Courses',
        shortLabel: 'Courses',
        description: 'Syllabus, faculty & next class',
        to: '/student/courses',
        icon: BookOpen,
        tileClass: 'bg-sky-50 border-sky-200',
        iconClass: 'text-sky-700',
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
        tileClass: 'bg-brand-soft border-brand-line',
        iconClass: 'text-brand',
      },
      {
        label: 'My Timetable',
        shortLabel: 'Timetable',
        description: 'Teaching schedule & rooms',
        to: '/teacher/timetable',
        icon: Calendar,
        tileClass: 'bg-tide-soft border-tide-line',
        iconClass: 'text-tide',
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
      tileClass: 'bg-brand-soft border-brand-line',
      iconClass: 'text-brand',
    },
    {
      label: 'Admissions',
      shortLabel: 'Admissions',
      description: 'Applicant pipeline & enrollment',
      to: '/admin/admissions',
      icon: Users,
      tileClass: 'bg-tide-soft border-tide-line',
      iconClass: 'text-tide',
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

const initials = computed(() => {
  const name = auth.user?.full_name || 'U'
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')
})

provide(
  'portalPage',
  computed(() => navItems.value.find((i) => isActive(i.to)))
)

function isActive(path) {
  return route.path.replace(/\/$/, '') === path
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
