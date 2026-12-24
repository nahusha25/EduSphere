<template>
  <div class="min-h-screen w-full bg-white lg:grid lg:grid-cols-[1.15fr_1fr]">
    <!-- Brand panel -->
    <aside class="relative overflow-hidden hero text-white flex flex-col justify-between px-6 py-5 sm:px-10 lg:px-14 lg:py-10 h-60 lg:h-auto lg:min-h-screen">
      <div class="absolute -right-24 -top-8 h-[330px] w-[330px] lg:right-auto lg:left-1/2 lg:top-[41%] lg:-translate-x-1/2 lg:-translate-y-1/2 lg:h-[min(92vh,46vw,860px)] lg:w-[min(92vh,46vw,860px)]">
        <CampusSphere :labels="['Students', 'Teachers', 'Admin']" :active="portalIndex" />
      </div>

      <div class="relative flex items-center gap-3">
        <div class="h-10 w-10 rounded-xl bg-gold text-navy flex items-center justify-center shrink-0">
          <GraduationCap class="h-5 w-5" />
        </div>
        <span class="font-display text-xl font-bold">{{ schoolName }}</span>
      </div>

      <div class="relative max-w-md">
        <h1 class="font-display text-2xl lg:text-[44px] lg:leading-[1.05] font-bold">{{ portalMeta.headline }}</h1>
        <p class="hidden lg:block mt-4 text-base text-indigo-200">{{ portalMeta.description }}</p>
      </div>
    </aside>

    <!-- Sign-in panel -->
    <main class="flex flex-col items-center justify-center px-5 py-8 sm:px-10 lg:py-10">
      <div class="w-full max-w-[400px]">
        <div class="mb-6">
          <h2 class="text-2xl font-bold text-gray-900">Sign in</h2>
          <p class="mt-1.5 text-sm text-gray-500">{{ portalMeta.subtitle }}<template v-if="termLabel"> · {{ termLabel }}</template></p>
        </div>

        <!-- 3-Role Segmented Tab Bar -->
        <div class="grid grid-cols-3 gap-1 p-1 bg-canvas rounded-xl mb-6">
          <button
            type="button"
            @click="selectPortal('student')"
            class="flex items-center justify-center gap-1.5 py-2.5 px-2 rounded-lg text-sm font-semibold transition-all"
            :class="
              activePortal === 'student'
                ? 'bg-white text-brand shadow-md'
                : 'text-gray-600 hover:text-gray-900'
            "
          >
            <GraduationCap class="h-3.5 w-3.5" />
            Student
          </button>
          <button
            type="button"
            @click="selectPortal('teacher')"
            class="flex items-center justify-center gap-1.5 py-2.5 px-2 rounded-lg text-sm font-semibold transition-all"
            :class="
              activePortal === 'teacher'
                ? 'bg-white text-brand shadow-md'
                : 'text-gray-600 hover:text-gray-900'
            "
          >
            <BookOpen class="h-3.5 w-3.5" />
            Teacher
          </button>
          <button
            type="button"
            @click="selectPortal('admin')"
            class="flex items-center justify-center gap-1.5 py-2.5 px-2 rounded-lg text-sm font-semibold transition-all"
            :class="
              activePortal === 'admin'
                ? 'bg-white text-brand shadow-md'
                : 'text-gray-600 hover:text-gray-900'
            "
          >
            <ShieldCheck class="h-3.5 w-3.5" />
            Admin
          </button>
        </div>

        <!-- Login Form -->
        <form class="space-y-4" @submit.prevent="submit">
          <div>
            <label class="block text-sm font-semibold text-gray-700 mb-1.5">
              {{ portalMeta.emailLabel }}
            </label>
            <div class="relative">
              <Mail class="h-4 w-4 text-gray-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                v-model="email"
                required
                name="email"
                type="email"
                :placeholder="portalMeta.placeholder"
                autocomplete="username"
                class="odoo-input !pl-10 !py-2.5 !text-sm"
              />
            </div>
          </div>

          <div>
            <div class="flex items-center justify-between mb-1">
              <label class="block text-sm font-semibold text-gray-700">
                Password
              </label>
              <button
                type="button"
                @click="openForgotModal"
                class="text-2xs font-semibold text-tide hover:text-tide-hover hover:underline"
              >
                Forgot password?
              </button>
            </div>
            <div class="relative">
              <Lock class="h-4 w-4 text-gray-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                v-model="password"
                required
                name="password"
                :type="showPassword ? 'text' : 'password'"
                placeholder="••••••••"
                autocomplete="current-password"
                class="odoo-input !pl-10 !pr-10 !py-2.5 !text-sm"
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
            class="w-full odoo-btn-primary !py-3 !text-sm justify-center"
          >
            <span>{{ auth.loading ? 'Signing in...' : portalMeta.buttonText }}</span>
            <ArrowRight v-if="!auth.loading" class="h-4 w-4" />
          </button>
        </form>

        <!-- One-click demo credentials -->
        <button
          type="button"
          @click="fillDemo"
          class="mt-5 w-full flex items-center justify-between gap-3 rounded-xl bg-gold-soft hover:bg-gold/30 px-4 py-3 text-left transition"
        >
          <span class="min-w-0">
            <span class="block text-sm font-semibold text-navy">Fill demo credentials</span>
            <span class="block text-xs text-gray-600 truncate">{{ portalMeta.demoName }}</span>
          </span>
          <Sparkles class="h-4 w-4 text-navy shrink-0" />
        </button>

        <p class="mt-8 text-sm text-gray-500 flex flex-wrap items-center gap-x-1.5">
          Prospective student?
          <router-link to="/apply" class="font-semibold text-brand hover:text-brand-hover inline-flex items-center gap-1">
            Apply for admission
            <ArrowRight class="h-3.5 w-3.5" />
          </router-link>
        </p>
      </div>
    </main>

    <!-- Shown between signing in and the first screen -->
    <div v-if="welcomeName" class="launch hero fixed inset-0 z-[120] flex items-center justify-center overflow-hidden text-white" role="status">
      <div class="launch-globe absolute left-1/2 top-1/2 h-[230vmin] w-[230vmin]">
        <CampusSphere :density="1500" :glow="1.5" />
      </div>
      <div class="launch-text relative text-center px-6">
        <p class="text-base text-indigo-200">Welcome back</p>
        <p class="mt-2 font-display text-3xl sm:text-[56px] sm:leading-none font-bold">{{ welcomeName }}</p>
      </div>
    </div>

    <!-- Forgot Password Modal -->
    <div v-if="forgotOpen" class="fixed inset-0 z-50 bg-slate-900/50 modal-scrim flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-sm w-full p-6 shadow-xl border border-line">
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
import CampusSphere from '@/components/CampusSphere.vue'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const email = ref('')
const password = ref('')
const showPassword = ref(false)
const schoolName = ref('Demo University')
const termLabel = ref('')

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
    termLabel.value = [info?.academic_year, info?.academic_term_label].filter(Boolean).join(' · ')
  } catch {
    // keep default
  }
})

function selectPortal(portalType) {
  activePortal.value = portalType
  auth.loginError = ''
  router.replace(`/login/${portalType}`)
}

const portalIndex = computed(() => ['student', 'teacher', 'admin'].indexOf(activePortal.value))

const portalMeta = computed(() => {
  if (activePortal.value === 'teacher') {
    return {
      headline: 'Your classes, marked and graded in minutes.',
      subtitle: 'Faculty workspace',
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
      headline: 'The whole campus, on one screen.',
      subtitle: 'Campus administration',
      description: 'Manage admissions, academic master data, timetables, exams, and fee invoicing.',
      emailLabel: 'Admin Email',
      placeholder: 'admin@demo.edu',
      buttonText: 'Sign in as Admin',
      demoName: 'Campus Administrator',
      demoEmail: 'admin@demo.edu',
    }
  }
  return {
    headline: 'Your semester, all in one place.',
    subtitle: 'Student portal',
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

const welcomeName = ref('')

async function submit() {
  try {
    const profile = await auth.login(email.value.trim(), password.value, activePortal.value)
    if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      welcomeName.value = profile.full_name || schoolName.value
      await new Promise((resolve) => setTimeout(resolve, 1300))
    }
    router.replace(auth.homePathForRole(profile.role))
  } catch {
    // error displayed via auth.loginError
  }
}
</script>
