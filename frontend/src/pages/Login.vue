<template>
  <div class="min-h-screen w-full odoo-auth-bg flex flex-col justify-between p-4 sm:p-6">
    <!-- Top subtle bar -->
    <div class="max-w-5xl w-full mx-auto flex items-center justify-between text-xs text-gray-500">
      <div class="flex items-center gap-2 font-medium text-gray-700">
        <span class="h-2 w-2 rounded-full bg-[#714B67]" />
        <span>{{ schoolName }} · Academic Portal</span>
      </div>
      <span>2026–27 · Fall 2026</span>
    </div>

    <!-- Centered Odoo Auth Card -->
    <div class="w-full max-w-[440px] mx-auto my-8 bg-white rounded-xl border border-[#DEE2E6] shadow-xl shadow-gray-200/60 overflow-hidden">
      <!-- Top Plum Accent Bar -->
      <div class="h-1.5 w-full bg-gradient-to-r from-[#714B67] via-[#8B5D7F] to-[#017E84]" />

      <div class="p-7 sm:p-8">
        <!-- Brand Emblem -->
        <div class="flex items-center gap-3 mb-6">
          <div class="h-11 w-11 rounded-xl bg-[#714B67] text-white flex items-center justify-center shadow-sm shrink-0">
            <GraduationCap class="h-6 w-6" />
          </div>
          <div>
            <h1 class="text-lg font-bold tracking-tight text-gray-900">{{ schoolName }}</h1>
            <p class="text-xs text-gray-500">{{ portalMeta.subtitle }}</p>
          </div>
        </div>

        <!-- 3-Role Segmented Tab Bar -->
        <div class="grid grid-cols-3 gap-1 p-1 bg-[#F5F6F8] border border-[#E5E7EB] rounded-lg mb-5">
          <button
            type="button"
            @click="selectPortal('student')"
            class="flex items-center justify-center gap-1.5 py-2 px-2 rounded-md text-xs font-semibold transition-all"
            :class="
              activePortal === 'student'
                ? 'bg-white text-[#714B67] shadow-xs border border-[#DEE2E6]'
                : 'text-gray-600 hover:text-gray-900'
            "
          >
            <GraduationCap class="h-3.5 w-3.5" />
            Student
          </button>
          <button
            type="button"
            @click="selectPortal('teacher')"
            class="flex items-center justify-center gap-1.5 py-2 px-2 rounded-md text-xs font-semibold transition-all"
            :class="
              activePortal === 'teacher'
                ? 'bg-white text-[#714B67] shadow-xs border border-[#DEE2E6]'
                : 'text-gray-600 hover:text-gray-900'
            "
          >
            <BookOpen class="h-3.5 w-3.5" />
            Teacher
          </button>
          <button
            type="button"
            @click="selectPortal('admin')"
            class="flex items-center justify-center gap-1.5 py-2 px-2 rounded-md text-xs font-semibold transition-all"
            :class="
              activePortal === 'admin'
                ? 'bg-white text-[#017E84] shadow-xs border border-[#DEE2E6]'
                : 'text-gray-600 hover:text-gray-900'
            "
          >
            <ShieldCheck class="h-3.5 w-3.5" />
            Admin
          </button>
        </div>

        <p class="text-xs text-gray-500 mb-4 leading-relaxed">
          {{ portalMeta.description }}
        </p>

        <!-- Login Form -->
        <form class="space-y-4" @submit.prevent="submit">
          <div>
            <label class="block text-xs font-semibold text-gray-700 mb-1">
              {{ portalMeta.emailLabel }}
            </label>
            <div class="relative">
              <Mail class="h-4 w-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                v-model="email"
                required
                name="email"
                type="email"
                :placeholder="portalMeta.placeholder"
                autocomplete="username"
                class="odoo-input !pl-9 !py-2"
              />
            </div>
          </div>

          <div>
            <div class="flex items-center justify-between mb-1">
              <label class="block text-xs font-semibold text-gray-700">
                Password
              </label>
              <button
                type="button"
                @click="openForgotModal"
                class="text-[11px] font-semibold text-[#017E84] hover:text-[#01666B] hover:underline"
              >
                Forgot password?
              </button>
            </div>
            <div class="relative">
              <Lock class="h-4 w-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                v-model="password"
                required
                name="password"
                :type="showPassword ? 'text' : 'password'"
                placeholder="••••••••"
                autocomplete="current-password"
                class="odoo-input !pl-9 !pr-10 !py-2"
              />
              <button
                type="button"
                @click="showPassword = !showPassword"
                class="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                :aria-label="showPassword ? 'Hide password' : 'Show password'"
              >
                <EyeOff v-if="showPassword" class="h-4 w-4" />
                <Eye v-else class="h-4 w-4" />
              </button>
            </div>
          </div>

          <div
            v-if="auth.loginError"
            class="rounded-md bg-rose-50 border border-rose-200 px-3 py-2 text-xs font-medium text-rose-700"
          >
            {{ auth.loginError }}
          </div>

          <button
            type="submit"
            :disabled="auth.loading"
            class="w-full odoo-btn-primary !py-2.5 !text-sm justify-center"
          >
            <span>{{ auth.loading ? 'Signing in...' : portalMeta.buttonText }}</span>
            <ArrowRight v-if="!auth.loading" class="h-4 w-4" />
          </button>
        </form>

        <!-- One-click Demo Credentials Chip -->
        <div class="mt-5 pt-4 border-t border-[#E5E7EB] flex items-center justify-between gap-2">
          <div class="text-[11px] text-gray-500 truncate">
            Demo: <span class="font-medium text-gray-700">{{ portalMeta.demoName }}</span>
          </div>
          <button
            type="button"
            @click="fillDemo"
            class="shrink-0 inline-flex items-center gap-1 rounded-full bg-[#F6EFF4] hover:bg-[#EDE0EA] border border-[#E4D3DF] px-2.5 py-1 text-[11px] font-semibold text-[#714B67] transition"
          >
            <Sparkles class="h-3 w-3" />
            Fill Demo Credentials
          </button>
        </div>
      </div>

      <!-- Footer CTA -->
      <div class="bg-[#F8F9FA] border-t border-[#E5E7EB] px-7 py-3.5 flex items-center justify-between text-xs">
        <span class="text-gray-500">Prospective student?</span>
        <router-link
          to="/apply"
          class="font-semibold text-[#017E84] hover:text-[#01666B] inline-flex items-center gap-1 transition"
        >
          Apply for Admission
          <ArrowRight class="h-3.5 w-3.5" />
        </router-link>
      </div>
    </div>

    <div class="text-center text-[11px] text-gray-400">
      Powered by Education Portal · Unified Campus Workspace
    </div>

    <!-- Forgot Password Modal -->
    <div v-if="forgotOpen" class="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-sm w-full p-6 shadow-xl border border-[#DEE2E6]">
        <h3 class="text-base font-bold text-gray-900">Reset Password</h3>
        <p class="text-xs text-gray-500 mt-1">
          Enter your registered portal email address. If your account is active, we'll send a password reset link.
        </p>
        <form class="mt-4 space-y-3" @submit.prevent="submitForgot">
          <input
            v-model="forgotEmail"
            type="email"
            required
            placeholder="you@demo.edu"
            class="odoo-input !text-xs"
          />
          <div v-if="forgotMsg" class="rounded-md bg-emerald-50 border border-emerald-200 px-3 py-2 text-xs text-emerald-800">
            {{ forgotMsg }}
          </div>
          <div v-if="forgotError" class="rounded-md bg-rose-50 border border-rose-200 px-3 py-2 text-xs text-rose-700">
            {{ forgotError }}
          </div>
          <div class="flex justify-end gap-2 pt-1">
            <button type="button" @click="forgotOpen = false" class="odoo-btn-secondary">Close</button>
            <button type="submit" :disabled="forgotLoading" class="odoo-btn-primary">
              {{ forgotLoading ? 'Sending...' : 'Send Reset Link' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  GraduationCap,
  BookOpen,
  ShieldCheck,
  Mail,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  Sparkles,
} from 'lucide-vue-next'
import { useAuthStore } from '@/stores/auth'
import { portalCall } from '@/lib/api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const email = ref('')
const password = ref('')
const showPassword = ref(false)
const schoolName = ref('Demo University')

const forgotOpen = ref(false)
const forgotEmail = ref('')
const forgotLoading = ref(false)
const forgotMsg = ref('')
const forgotError = ref('')

function openForgotModal() {
  forgotEmail.value = email.value || ''
  forgotMsg.value = ''
  forgotError.value = ''
  forgotOpen.value = true
}

async function submitForgot() {
  forgotLoading.value = true
  forgotMsg.value = ''
  forgotError.value = ''
  try {
    const res = await portalCall('request_password_reset', { email: forgotEmail.value })
    forgotMsg.value = res?.message || 'If an active account exists, a password reset link has been sent.'
  } catch (err) {
    forgotError.value = err.message || 'Unable to send reset link'
  } finally {
    forgotLoading.value = false
  }
}

const activePortal = ref(resolvePortalFromRoute())

function resolvePortalFromRoute() {
  if (route.path.endsWith('/teacher')) return 'teacher'
  if (route.path.endsWith('/admin')) return 'admin'
  return 'student'
}

watch(
  () => route.path,
  () => {
    activePortal.value = resolvePortalFromRoute()
  }
)

onMounted(async () => {
  try {
    const info = await portalCall('get_school_info')
    if (info?.name) schoolName.value = info.name
  } catch {
    // keep default
  }
})

function selectPortal(portalType) {
  activePortal.value = portalType
  auth.loginError = ''
  router.replace(`/login/${portalType}`)
}

const portalMeta = computed(() => {
  if (activePortal.value === 'teacher') {
    return {
      subtitle: 'Faculty & Teaching Workspace',
      description: 'Access your teaching timetable, mark class attendance, review leave requests, and publish grades.',
      emailLabel: 'Teacher Email',
      placeholder: 'teacher1@demo.edu',
      buttonText: 'Sign in as Teacher',
      demoName: 'Prof. Rajesh Kulkarni',
      demoEmail: 'teacher1@demo.edu',
    }
  }
  if (activePortal.value === 'admin') {
    return {
      subtitle: 'Campus Administration & ERP',
      description: 'Manage admissions, academic master data, timetables, exams, and fee invoicing.',
      emailLabel: 'Admin Email',
      placeholder: 'admin@demo.edu',
      buttonText: 'Sign in as Admin',
      demoName: 'Campus Administrator',
      demoEmail: 'admin@demo.edu',
    }
  }
  return {
    subtitle: 'Student Self-Service Portal',
    description: 'View your timetable, track attendance, check transcripts, and pay semester fees.',
    emailLabel: 'Student Email',
    placeholder: 'student1@demo.edu',
    buttonText: 'Sign in as Student',
    demoName: 'Aaradhya Sharma (BCA-A)',
    demoEmail: 'student1@demo.edu',
  }
})

function fillDemo() {
  email.value = portalMeta.value.demoEmail
  password.value = 'Demo@1234'
}

async function submit() {
  try {
    const profile = await auth.login(email.value.trim(), password.value, activePortal.value)
    router.replace(auth.homePathForRole(profile.role))
  } catch {
    // error displayed via auth.loginError
  }
}
</script>
