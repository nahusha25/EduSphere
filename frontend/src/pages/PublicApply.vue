<template>
  <div class="min-h-screen w-full odoo-auth-bg flex flex-col relative">
    <div class="absolute inset-x-0 top-0 h-[340px] bg-navy overflow-hidden" aria-hidden="true">
      <div class="absolute left-1/2 -translate-x-1/2 -top-10 h-[620px] w-[1100px] max-w-[180vw]">
        <CampusSphere :density="900" :glow="1.4" />
      </div>
    </div>
    <!-- Odoo Slim Plum Top Navbar -->
    <header class="relative h-16 text-white px-4 sm:px-6 flex items-center">
      <div class="max-w-4xl w-full mx-auto flex items-center justify-between">
        <div class="flex items-center gap-2.5">
          <div class="h-9 w-9 rounded-xl bg-gold flex items-center justify-center">
            <GraduationCap class="h-5 w-5 text-navy" />
          </div>
          <span class="font-display text-lg font-bold whitespace-nowrap">{{ auth.schoolInfo.name }}</span>
          <span class="hidden sm:inline text-white/40">·</span>
          <span class="hidden sm:inline text-xs text-white/80">{{ auth.schoolInfo.academic_year }} Admissions</span>
        </div>
        <div class="flex items-center gap-2">
          <button
            type="button"
            @click="openTracker"
            class="btn-ghost !bg-navy-soft"
          >
            <Search class="h-3.5 w-3.5" />
            <span>Track<span class="hidden sm:inline"> Application</span></span>
          </button>
          <router-link
            to="/login"
            class="btn-ghost !bg-navy-soft"
          >
            <ArrowLeft class="h-3.5 w-3.5" />
            <span><span class="hidden sm:inline">Back to </span>Login</span>
          </router-link>
        </div>
      </div>
    </header>

    <!-- Main Sheet -->
    <main class="relative flex-1 flex items-center justify-center p-4 sm:p-8">
      <!-- Confirmation Sheet -->
      <div
        v-if="submittedApp"
        class="w-full max-w-lg odoo-card overflow-hidden"
      >
        <div class="border-b border-line-soft bg-panel px-6 py-3 flex items-center justify-between">
          <span class="text-xs font-semibold text-gray-700">Admission Application</span>
          <OdooStatusBar
            :stages="['Draft', 'Applied', 'Under Review']"
            current="Applied"
          />
        </div>

        <div class="p-7 text-center space-y-5">
          <div class="mx-auto h-12 w-12 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-center text-emerald-600">
            <CheckCircle2 class="h-7 w-7" />
          </div>
          <div>
            <h1 class="text-xl font-bold text-gray-900">Thank you, {{ submittedApp.applicant_name }}!</h1>
            <p class="mt-1 text-xs text-gray-500">
              Your admission application has been received and queued for review.
            </p>
          </div>

          <div class="rounded-lg bg-panel border border-line p-4 text-left space-y-2.5 text-xs">
            <div class="flex items-center justify-between">
              <span class="text-gray-500">Application ID</span>
              <span class="font-mono font-semibold text-gray-900">{{ submittedApp.name }}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-gray-500">Program</span>
              <span class="font-semibold text-brand">{{ submittedApp.program }}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-gray-500">Academic Year</span>
              <span class="font-medium text-gray-800">{{ submittedApp.academic_year }}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-gray-500">Status</span>
              <span class="odoo-pill odoo-pill-info">{{ submittedApp.application_status }}</span>
            </div>
          </div>

          <div class="flex flex-col sm:flex-row gap-2.5 pt-1">
            <router-link to="/login" class="flex-1 odoo-btn-primary !py-2.5 justify-center">
              Go to Portal Login
            </router-link>
            <button type="button" @click="resetForm" class="flex-1 odoo-btn-secondary !py-2.5 justify-center">
              Submit Another
            </button>
          </div>
        </div>
      </div>

      <!-- Application Form Sheet -->
      <div v-else class="w-full max-w-2xl odoo-card overflow-hidden">
        <!-- Sheet Header -->
        <div class="border-b border-line-soft bg-panel px-6 py-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div class="flex items-center gap-2">
              <span class="odoo-pill odoo-pill-plum">{{ auth.schoolInfo.academic_term_label }} Admissions</span>
            </div>
            <h1 class="mt-1.5 text-lg font-bold text-gray-900">Apply for Admission</h1>
            <p class="text-xs text-gray-500">Complete the form below to submit your application to {{ auth.schoolInfo.name }}.</p>
          </div>
          <OdooStatusBar
            :stages="['New', 'Applied', 'Approved']"
            current="New"
          />
        </div>

        <form class="p-6 sm:p-7 space-y-6" @submit.prevent="submitApplication">
          <!-- Section 1: Personal Details -->
          <div>
            <h2 class="text-base font-bold text-gray-900 border-b border-line-soft pb-2 mb-4">
              1. Personal Details
            </h2>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">First Name *</label>
                <input
                  v-model="form.first_name"
                  required
                  type="text"
                  placeholder="e.g., Ananya"
                  class="odoo-input"
                />
              </div>
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">Last Name *</label>
                <input
                  v-model="form.last_name"
                  required
                  type="text"
                  placeholder="e.g., Verma"
                  class="odoo-input"
                />
              </div>
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">Email Address *</label>
                <input
                  v-model="form.student_email_id"
                  required
                  type="email"
                  placeholder="applicant@example.com"
                  class="odoo-input"
                />
              </div>
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">Mobile Number *</label>
                <input
                  v-model="form.student_mobile_number"
                  required
                  type="tel"
                  placeholder="+91 98765 43210"
                  class="odoo-input"
                />
              </div>
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">Gender</label>
                <select v-model="form.gender" class="odoo-input">
                  <option value="">Select gender</option>
                  <option v-for="g in options.genders" :key="g" :value="g">{{ g }}</option>
                </select>
              </div>
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">Date of Birth</label>
                <input v-model="form.date_of_birth" type="date" class="odoo-input" />
              </div>
            </div>
          </div>

          <!-- Section 2: Academic Program -->
          <div>
            <h2 class="text-base font-bold text-gray-900 border-b border-line-soft pb-2 mb-4">
              2. Academic Program
            </h2>
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">Program *</label>
                <select v-model="form.program" required class="odoo-input">
                  <option value="" disabled>Choose program</option>
                  <option v-for="p in options.programs" :key="p.name" :value="p.name">
                    {{ p.program_name || p.name }}
                  </option>
                </select>
              </div>
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">Academic Year *</label>
                <select v-model="form.academic_year" required class="odoo-input">
                  <option v-for="ay in options.academic_years" :key="ay.name" :value="ay.name">
                    {{ ay.academic_year_name || ay.name }}
                  </option>
                </select>
              </div>
              <div>
                <label class="block text-xs font-semibold text-gray-700 mb-1">Academic Term</label>
                <select v-model="form.academic_term" class="odoo-input">
                  <option value="">Select term</option>
                  <option v-for="t in filteredTerms" :key="t.name" :value="t.name">
                    {{ t.term_name || t.name }}
                  </option>
                </select>
              </div>
            </div>
          </div>

          <div
            v-if="errorMsg"
            class="rounded-md bg-rose-50 border border-rose-200 px-3.5 py-2.5 text-xs font-medium text-rose-700"
          >
            {{ errorMsg }}
          </div>

          <div class="pt-2 border-t border-line-soft flex items-center justify-end gap-3">
            <router-link to="/login" class="odoo-btn-secondary">Cancel</router-link>
            <button type="submit" :disabled="submitting" class="odoo-btn-primary !px-5 !py-2">
              <span>{{ submitting ? 'Submitting Application...' : 'Submit Application' }}</span>
              <ArrowRight v-if="!submitting" class="h-4 w-4" />
            </button>
          </div>
        </form>
      </div>
    </main>

    <!-- Track Application Modal -->
    <div v-if="trackOpen" class="fixed inset-0 z-50 bg-slate-900/50 modal-scrim flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-md w-full p-6 shadow-xl border border-line">
        <h3 class="text-base font-bold text-gray-900">Track Your Application</h3>
        <p class="text-xs text-gray-500 mt-1">Use the Application ID from your confirmation and the email you applied with.</p>
        <form class="mt-4 space-y-3 text-xs" @submit.prevent="trackApplication">
          <div>
            <label for="track-id" class="block font-semibold text-gray-600 mb-1">Application ID</label>
            <input id="track-id" v-model="trackForm.application_id" required type="text" placeholder="e.g., EDU-APP-2026-00001" class="odoo-input !text-xs" />
          </div>
          <div>
            <label for="track-email" class="block font-semibold text-gray-600 mb-1">Email Address</label>
            <input id="track-email" v-model="trackForm.email" required type="email" placeholder="applicant@example.com" class="odoo-input !text-xs" />
          </div>

          <div v-if="trackError" class="rounded-md bg-rose-50 border border-rose-200 px-3 py-2 font-medium text-rose-700">
            {{ trackError }}
          </div>
          <div v-if="trackResult" class="rounded-lg bg-panel border border-line p-3.5 space-y-2">
            <div class="flex items-center justify-between gap-3">
              <span class="font-semibold text-gray-900">{{ trackResult.applicant_name }}</span>
              <span class="odoo-pill" :class="trackPillClass(trackResult.application_status)">{{ trackResult.application_status }}</span>
            </div>
            <div class="text-gray-500">
              {{ trackResult.program }} · {{ trackResult.academic_year }} · Applied {{ $date(trackResult.application_date) }}
            </div>
            <p class="text-gray-700">{{ trackResult.message }}</p>
          </div>

          <div class="flex justify-end gap-2 pt-1">
            <button type="button" @click="trackOpen = false" class="odoo-btn-secondary">Close</button>
            <button type="submit" :disabled="tracking" class="odoo-btn-primary">
              {{ tracking ? 'Checking...' : 'Check Status' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import CampusSphere from '@/components/CampusSphere.vue'
import { computed, onMounted, reactive, ref } from 'vue'
import { GraduationCap, ArrowLeft, ArrowRight, CheckCircle2, Search } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'
import OdooStatusBar from '@/components/odoo/OdooStatusBar.vue'

const auth = useAuthStore()

const options = reactive({
  programs: [],
  academic_years: [],
  academic_terms: [],
  genders: ['Male', 'Female', 'Other'],
})

const form = reactive({
  first_name: '',
  last_name: '',
  student_email_id: '',
  student_mobile_number: '',
  gender: '',
  date_of_birth: '',
  program: '',
  academic_year: '',
  academic_term: '',
})

const submitting = ref(false)
const errorMsg = ref('')
const submittedApp = ref(null)

const filteredTerms = computed(() => {
  if (!form.academic_year) return options.academic_terms
  const matches = options.academic_terms.filter((t) => t.academic_year === form.academic_year)
  return matches.length ? matches : options.academic_terms
})

async function loadOptions() {
  try {
    const res = await portalCall('get_admission_options')
    options.programs = res.programs || []
    options.academic_years = res.academic_years || []
    options.academic_terms = res.academic_terms || []
    if (res.genders?.length) options.genders = res.genders
    if (res.defaults?.academic_year) form.academic_year = res.defaults.academic_year
    if (res.defaults?.academic_term) form.academic_term = res.defaults.academic_term
    if (options.programs.length && !options.programs.some((p) => p.name === form.program)) {
      form.program = options.programs[0].name
    }
  } catch {
    // fallback defaults already set
  }
}

async function submitApplication() {
  errorMsg.value = ''
  submitting.value = true
  try {
    const res = await portalCall('submit_public_application', { ...form })
    submittedApp.value = res
  } catch (err) {
    errorMsg.value = err.message || 'Unable to submit application'
  } finally {
    submitting.value = false
  }
}

function resetForm() {
  submittedApp.value = null
  form.first_name = ''
  form.last_name = ''
  form.student_email_id = ''
  form.student_mobile_number = ''
  form.gender = ''
  form.date_of_birth = ''
}

const trackOpen = ref(false)
const tracking = ref(false)
const trackError = ref('')
const trackResult = ref(null)
const trackForm = reactive({ application_id: '', email: '' })

function openTracker() {
  trackError.value = ''
  trackResult.value = null
  if (submittedApp.value) {
    trackForm.application_id = submittedApp.value.name
    trackForm.email = submittedApp.value.student_email_id || ''
  }
  trackOpen.value = true
}

async function trackApplication() {
  tracking.value = true
  trackError.value = ''
  trackResult.value = null
  try {
    trackResult.value = await portalCall('track_application', { ...trackForm })
  } catch (err) {
    trackError.value = err.message || 'Unable to check the application status'
  } finally {
    tracking.value = false
  }
}

function trackPillClass(status) {
  if (status === 'Approved') return 'odoo-pill-warning'
  if (status === 'Admitted') return 'odoo-pill-success'
  if (status === 'Rejected') return 'odoo-pill-danger'
  return 'odoo-pill-info'
}

onMounted(() => {
  auth.fetchSchoolInfo()
  loadOptions()
})
</script>
