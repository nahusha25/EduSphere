<template>
  <div class="min-h-screen w-full odoo-auth-bg flex flex-col">
    <!-- Odoo Slim Plum Top Navbar -->
    <header class="h-12 bg-[#714B67] text-white border-b border-[#5D3D55] px-4 sm:px-6 flex items-center">
      <div class="max-w-4xl w-full mx-auto flex items-center justify-between">
        <div class="flex items-center gap-2.5">
          <div class="h-7 w-7 rounded bg-white/15 flex items-center justify-center">
            <GraduationCap class="h-4 w-4 text-white" />
          </div>
          <span class="text-sm font-semibold">Demo University</span>
          <span class="hidden sm:inline text-white/40">·</span>
          <span class="hidden sm:inline text-xs text-white/80">2026–27 Admissions</span>
        </div>
        <router-link
          to="/login"
          class="inline-flex items-center gap-1.5 rounded-md bg-white/15 hover:bg-white/25 px-3 py-1.5 text-xs font-medium text-white transition"
        >
          <ArrowLeft class="h-3.5 w-3.5" />
          Back to Login
        </router-link>
      </div>
    </header>

    <!-- Main Sheet -->
    <main class="flex-1 flex items-center justify-center p-4 sm:p-8">
      <!-- Confirmation Sheet -->
      <div
        v-if="submittedApp"
        class="w-full max-w-lg odoo-card overflow-hidden"
      >
        <div class="border-b border-[#E5E7EB] bg-[#F8F9FA] px-6 py-3 flex items-center justify-between">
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

          <div class="rounded-lg bg-[#F8F9FA] border border-[#DEE2E6] p-4 text-left space-y-2.5 text-xs">
            <div class="flex items-center justify-between">
              <span class="text-gray-500">Application ID</span>
              <span class="font-mono font-semibold text-gray-900">{{ submittedApp.name }}</span>
            </div>
            <div class="flex items-center justify-between">
              <span class="text-gray-500">Program</span>
              <span class="font-semibold text-[#714B67]">{{ submittedApp.program }}</span>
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
        <div class="border-b border-[#E5E7EB] bg-[#F8F9FA] px-6 py-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <div class="flex items-center gap-2">
              <span class="odoo-pill odoo-pill-plum">Fall 2026 Admissions</span>
            </div>
            <h1 class="mt-1.5 text-lg font-bold text-gray-900">Apply for Admission</h1>
            <p class="text-xs text-gray-500">Complete the form below to submit your application to Demo University.</p>
          </div>
          <OdooStatusBar
            :stages="['New', 'Applied', 'Approved']"
            current="New"
          />
        </div>

        <form class="p-6 sm:p-7 space-y-6" @submit.prevent="submitApplication">
          <!-- Section 1: Personal Details -->
          <div>
            <h2 class="text-xs font-bold uppercase tracking-wider text-[#714B67] border-b border-[#E5E7EB] pb-1.5 mb-4">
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
            <h2 class="text-xs font-bold uppercase tracking-wider text-[#017E84] border-b border-[#E5E7EB] pb-1.5 mb-4">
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

          <div class="pt-2 border-t border-[#E5E7EB] flex items-center justify-end gap-3">
            <router-link to="/login" class="odoo-btn-secondary">Cancel</router-link>
            <button type="submit" :disabled="submitting" class="odoo-btn-primary !px-5 !py-2">
              <span>{{ submitting ? 'Submitting Application...' : 'Submit Application' }}</span>
              <ArrowRight v-if="!submitting" class="h-4 w-4" />
            </button>
          </div>
        </form>
      </div>
    </main>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { GraduationCap, ArrowLeft, ArrowRight, CheckCircle2 } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import OdooStatusBar from '@/components/odoo/OdooStatusBar.vue'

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
  program: 'BCA',
  academic_year: '2026-27',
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

onMounted(loadOptions)
</script>
