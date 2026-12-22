<template>
  <div class="space-y-4">
    <!-- Odoo Control Panel -->
    <OdooControlPanel
      title="Institutional Settings"
      breadcrumb="Configuration"
      subtitle="Education Settings, Academic Years, Terms, Departments & Batches"
    >
      <template #primary-action>
        <button
          v-if="activeTab === 'defaults'"
          type="button"
          :disabled="savingDefaults"
          @click="saveDefaults"
          class="odoo-btn-primary"
        >
          <Save class="h-3.5 w-3.5" />
          {{ savingDefaults ? 'Saving...' : 'Save' }}
        </button>
        <button
          v-else-if="activeTab === 'years'"
          type="button"
          @click="openYearModal(null)"
          class="odoo-btn-primary"
        >
          <Plus class="h-3.5 w-3.5" />
          New Year
        </button>
        <button
          v-else-if="activeTab === 'terms'"
          type="button"
          @click="openTermModal(null)"
          class="odoo-btn-primary"
        >
          <Plus class="h-3.5 w-3.5" />
          New Term
        </button>
      </template>

      <template #actions>
        <a
          href="/desk/education-settings"
          target="_blank"
          rel="noopener noreferrer"
          class="odoo-btn-secondary"
        >
          <ExternalLink class="h-3.5 w-3.5" />
          <span class="hidden sm:inline">Education Settings in Desk</span>
        </a>
      </template>
    </OdooControlPanel>

    <!-- Odoo General Settings Split Layout -->
    <div class="max-w-6xl mx-auto flex flex-col lg:flex-row gap-5 items-start">
      <!-- Left Category Rail -->
      <aside class="w-full lg:w-60 shrink-0 odoo-card overflow-hidden">
        <div class="px-3.5 py-2.5 bg-[#F8F9FA] border-b border-[#DEE2E6] text-[11px] font-bold uppercase tracking-wider text-gray-500">
          Settings Categories
        </div>
        <nav class="p-1.5 flex lg:flex-col gap-1 overflow-x-auto">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            type="button"
            @click="switchTab(tab.id)"
            class="flex items-center gap-2.5 rounded-md px-3 py-2 text-xs font-medium whitespace-nowrap transition text-left w-full"
            :class="
              activeTab === tab.id
                ? 'bg-[#F6EFF4] text-[#714B67] font-semibold border-l-2 border-l-[#714B67]'
                : 'text-gray-600 hover:bg-gray-50 hover:text-gray-900'
            "
          >
            <component :is="tab.icon" class="h-4 w-4 shrink-0" />
            <span>{{ tab.label }}</span>
          </button>
        </nav>
      </aside>

      <!-- Right Content Sheet -->
      <div class="flex-1 min-w-0 w-full">
        <!-- TAB 1: EDUCATION DEFAULTS -->
        <div v-if="activeTab === 'defaults'" class="odoo-card overflow-hidden">
          <div class="px-5 py-3.5 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
            <div>
              <h3 class="text-sm font-bold text-gray-900">Education Defaults (Single DocType)</h3>
              <p class="text-[11px] text-gray-500">Changes immediately sync to the portal header and enrollment defaults.</p>
            </div>
            <a
              href="/desk/education-settings"
              target="_blank"
              class="text-xs font-semibold text-[#714B67] hover:underline"
            >
              Open in Desk ↗
            </a>
          </div>

          <form @submit.prevent="saveDefaults" class="p-5 space-y-6">
            <!-- Section: Institution & Active Period -->
            <div>
              <h4 class="text-[11px] font-bold uppercase tracking-wider text-[#714B67] bg-[#F8F9FA] border-y border-[#E5E7EB] -mx-5 px-5 py-2 mb-4">
                Institution & Active Academic Period
              </h4>
              <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div class="border-l-2 border-[#714B67]/40 pl-3.5">
                  <label class="block text-xs font-semibold text-gray-700 mb-1">Institution Name / Abbreviation</label>
                  <input
                    v-model="defaultsForm.school_college_name_abbreviation"
                    type="text"
                    placeholder="e.g., Demo University"
                    class="odoo-input"
                  />
                </div>

                <div class="border-l-2 border-[#714B67]/40 pl-3.5">
                  <label class="block text-xs font-semibold text-gray-700 mb-1">Instructor Created By</label>
                  <select v-model="defaultsForm.instructor_created_by" class="odoo-input">
                    <option value="Full Name">Full Name</option>
                    <option value="Naming Series">Naming Series</option>
                    <option value="Employee Number">Employee Number</option>
                  </select>
                </div>

                <div class="border-l-2 border-[#017E84]/40 pl-3.5">
                  <label class="block text-xs font-semibold text-gray-700 mb-1">Current Academic Year</label>
                  <select v-model="defaultsForm.current_academic_year" class="odoo-input">
                    <option value="">-- Select Academic Year --</option>
                    <option v-for="ay in academicYears" :key="ay.name" :value="ay.name">{{ ay.academic_year_name }}</option>
                  </select>
                </div>

                <div class="border-l-2 border-[#017E84]/40 pl-3.5">
                  <label class="block text-xs font-semibold text-gray-700 mb-1">Current Academic Term</label>
                  <select v-model="defaultsForm.current_academic_term" class="odoo-input">
                    <option value="">-- Select Academic Term --</option>
                    <option v-for="at in academicTerms" :key="at.name" :value="at.name">
                      {{ at.term_name }} ({{ at.academic_year }})
                    </option>
                  </select>
                </div>

                <div class="border-l-2 border-gray-300 pl-3.5">
                  <label class="block text-xs font-semibold text-gray-700 mb-1">Attendance Freeze Date</label>
                  <input v-model="defaultsForm.attendance_freeze_date" type="date" class="odoo-input" />
                </div>
              </div>
            </div>

            <!-- Section: Validation & Workflow Toggles -->
            <div>
              <h4 class="text-[11px] font-bold uppercase tracking-wider text-[#017E84] bg-[#F8F9FA] border-y border-[#E5E7EB] -mx-5 px-5 py-2 mb-4">
                Portal & Enrollment Rules
              </h4>
              <div class="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                <label
                  v-for="toggle in settingToggles"
                  :key="toggle.key"
                  class="flex items-start justify-between gap-3 rounded-lg border border-[#E5E7EB] border-l-2 border-l-[#714B67]/50 p-3 cursor-pointer hover:bg-[#F8F9FA] transition"
                >
                  <div>
                    <div class="text-xs font-semibold text-gray-900">{{ toggle.label }}</div>
                    <div class="text-[11px] text-gray-500 mt-0.5">{{ toggle.desc }}</div>
                  </div>
                  <input
                    v-model="defaultsForm[toggle.key]"
                    type="checkbox"
                    :true-value="1"
                    :false-value="0"
                    class="mt-0.5 h-4 w-4 rounded border-gray-300 text-[#714B67] focus:ring-[#714B67]"
                  />
                </label>
              </div>
            </div>

            <div class="flex justify-end pt-3 border-t border-[#E5E7EB]">
              <button type="submit" :disabled="savingDefaults" class="odoo-btn-primary">
                <Save class="h-3.5 w-3.5" />
                {{ savingDefaults ? 'Saving...' : 'Save Education Settings' }}
              </button>
            </div>
          </form>
        </div>

        <!-- TAB 2: ACADEMIC YEARS -->
        <div v-if="activeTab === 'years'" class="odoo-card overflow-hidden">
          <div class="px-5 py-3.5 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
            <h3 class="text-sm font-bold text-gray-900">Academic Years</h3>
            <button type="button" @click="openYearModal(null)" class="odoo-btn-primary !py-1">
              <Plus class="h-3.5 w-3.5" />
              New Academic Year
            </button>
          </div>
          <div class="overflow-x-auto">
            <table class="odoo-table">
              <thead>
                <tr>
                  <th>Academic Year</th>
                  <th>Start Date</th>
                  <th>End Date</th>
                  <th>Status</th>
                  <th class="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="ay in yearsData.academic_years" :key="ay.name">
                  <td class="font-semibold text-gray-900">{{ ay.academic_year_name }}</td>
                  <td class="text-gray-600 tabular-nums">{{ ay.year_start_date }}</td>
                  <td class="text-gray-600 tabular-nums">{{ ay.year_end_date }}</td>
                  <td>
                    <span v-if="yearsData.active === ay.name" class="odoo-pill odoo-pill-success">Active</span>
                    <span v-else class="odoo-pill odoo-pill-neutral">Inactive</span>
                  </td>
                  <td class="text-right space-x-3">
                    <button
                      v-if="yearsData.active !== ay.name"
                      type="button"
                      @click="setActiveYear(ay.name)"
                      class="text-[#017E84] hover:underline font-semibold text-xs"
                    >
                      Set as Active
                    </button>
                    <button
                      type="button"
                      @click="openYearModal(ay)"
                      class="text-gray-700 hover:underline font-semibold text-xs"
                    >
                      Edit
                    </button>
                    <a
                      :href="`/desk/academic-year/${encodeURIComponent(ay.name)}`"
                      target="_blank"
                      class="text-[#714B67] hover:underline font-semibold text-xs"
                    >
                      Desk ↗
                    </a>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- TAB 3: ACADEMIC TERMS -->
        <div v-if="activeTab === 'terms'" class="odoo-card overflow-hidden">
          <div class="px-5 py-3.5 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
            <h3 class="text-sm font-bold text-gray-900">Academic Terms</h3>
            <button type="button" @click="openTermModal(null)" class="odoo-btn-primary !py-1">
              <Plus class="h-3.5 w-3.5" />
              New Academic Term
            </button>
          </div>
          <div class="overflow-x-auto">
            <table class="odoo-table">
              <thead>
                <tr>
                  <th>Term Name</th>
                  <th>Academic Year</th>
                  <th>Start Date</th>
                  <th>End Date</th>
                  <th>Status</th>
                  <th class="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="at in termsData.academic_terms" :key="at.name">
                  <td class="font-semibold text-gray-900">{{ at.term_name }}</td>
                  <td class="text-gray-600">{{ at.academic_year }}</td>
                  <td class="text-gray-600 tabular-nums">{{ at.term_start_date }}</td>
                  <td class="text-gray-600 tabular-nums">{{ at.term_end_date }}</td>
                  <td>
                    <span v-if="termsData.active === at.name" class="odoo-pill odoo-pill-success">Active</span>
                    <span v-else class="odoo-pill odoo-pill-neutral">Inactive</span>
                  </td>
                  <td class="text-right space-x-3">
                    <button
                      v-if="termsData.active !== at.name"
                      type="button"
                      @click="setActiveTerm(at.name)"
                      class="text-[#017E84] hover:underline font-semibold text-xs"
                    >
                      Set as Active
                    </button>
                    <button
                      type="button"
                      @click="openTermModal(at)"
                      class="text-gray-700 hover:underline font-semibold text-xs"
                    >
                      Edit
                    </button>
                    <a
                      :href="`/desk/academic-term/${encodeURIComponent(at.name)}`"
                      target="_blank"
                      class="text-[#714B67] hover:underline font-semibold text-xs"
                    >
                      Desk ↗
                    </a>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- TAB 4: DEPARTMENTS & BATCHES -->
        <div v-if="activeTab === 'depts'" class="grid grid-cols-1 md:grid-cols-2 gap-5">
          <!-- Departments -->
          <div class="odoo-card p-5 space-y-4">
            <div class="flex items-center justify-between">
              <div>
                <h3 class="text-sm font-bold text-gray-900">Departments</h3>
                <p class="text-[11px] text-gray-500">Used by Programs, Courses, and Instructors.</p>
              </div>
              <a href="/desk/department" target="_blank" class="text-xs font-semibold text-[#714B67] hover:underline">
                Desk ↗
              </a>
            </div>

            <form @submit.prevent="createDepartment" class="flex gap-2">
              <input
                v-model="newDepartmentName"
                type="text"
                placeholder="New Department (e.g., Data Science)"
                class="odoo-input flex-1"
              />
              <button type="submit" :disabled="!newDepartmentName.trim()" class="odoo-btn-primary">Add</button>
            </form>

            <div class="divide-y divide-[#E5E7EB] border-t border-[#E5E7EB]">
              <div
                v-for="d in deptsData.departments"
                :key="d.name"
                class="py-2.5 flex items-center justify-between text-xs"
              >
                <div>
                  <div class="font-semibold text-gray-900">{{ d.department_name }}</div>
                  <div class="text-[11px] text-gray-400">{{ d.name }}</div>
                </div>
                <a
                  :href="`/desk/department/${encodeURIComponent(d.name)}`"
                  target="_blank"
                  class="text-[#714B67] hover:underline font-semibold"
                >
                  Open in Desk ↗
                </a>
              </div>
            </div>
          </div>

          <!-- Student Batch Names -->
          <div class="odoo-card p-5 space-y-4">
            <div class="flex items-center justify-between">
              <div>
                <h3 class="text-sm font-bold text-gray-900">Student Batch Names</h3>
                <p class="text-[11px] text-gray-500">Used by Student Groups and Enrollments.</p>
              </div>
              <a href="/desk/student-batch-name" target="_blank" class="text-xs font-semibold text-[#714B67] hover:underline">
                Desk ↗
              </a>
            </div>

            <form @submit.prevent="createBatch" class="flex gap-2">
              <input
                v-model="newBatchName"
                type="text"
                placeholder="New Batch (e.g., 2026-A)"
                class="odoo-input flex-1"
              />
              <button type="submit" :disabled="!newBatchName.trim()" class="odoo-btn-primary">Add</button>
            </form>

            <div class="divide-y divide-[#E5E7EB] border-t border-[#E5E7EB]">
              <div
                v-for="b in deptsData.batches"
                :key="b.name"
                class="py-2.5 flex items-center justify-between text-xs"
              >
                <span class="font-semibold text-gray-900">{{ b.batch_name }}</span>
                <a
                  :href="`/desk/student-batch-name/${encodeURIComponent(b.name)}`"
                  target="_blank"
                  class="text-[#714B67] hover:underline font-semibold"
                >
                  Open in Desk ↗
                </a>
              </div>
              <div v-if="!deptsData.batches.length" class="py-4 text-xs text-gray-400 text-center">
                No Student Batch Names created yet.
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- MODAL: ACADEMIC YEAR -->
    <div v-if="yearModal.open" class="fixed inset-0 z-50 bg-gray-900/50 backdrop-blur-[1px] flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-md w-full shadow-2xl border border-[#DEE2E6] overflow-hidden">
        <div class="px-5 py-3.5 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
          <h3 class="text-sm font-bold text-gray-900">
            {{ yearModal.originalName ? 'Edit Academic Year' : 'New Academic Year' }}
          </h3>
          <button type="button" @click="yearModal.open = false" class="text-gray-400 hover:text-gray-600">
            <X class="h-4 w-4" />
          </button>
        </div>
        <form @submit.prevent="saveYear" class="p-5 space-y-3.5 text-xs">
          <div>
            <label class="block font-semibold text-gray-700 mb-1">Academic Year Name *</label>
            <input v-model="yearModal.academic_year_name" type="text" required placeholder="e.g., 2027-28" class="odoo-input" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block font-semibold text-gray-700 mb-1">Start Date *</label>
              <input v-model="yearModal.year_start_date" type="date" required class="odoo-input" />
            </div>
            <div>
              <label class="block font-semibold text-gray-700 mb-1">End Date *</label>
              <input v-model="yearModal.year_end_date" type="date" required class="odoo-input" />
            </div>
          </div>
          <div class="flex justify-end gap-2 pt-3 border-t border-[#E5E7EB]">
            <button type="button" @click="yearModal.open = false" class="odoo-btn-secondary">Cancel</button>
            <button type="submit" class="odoo-btn-primary">Save</button>
          </div>
        </form>
      </div>
    </div>

    <!-- MODAL: ACADEMIC TERM -->
    <div v-if="termModal.open" class="fixed inset-0 z-50 bg-gray-900/50 backdrop-blur-[1px] flex items-center justify-center p-4">
      <div class="bg-white rounded-xl max-w-md w-full shadow-2xl border border-[#DEE2E6] overflow-hidden">
        <div class="px-5 py-3.5 bg-[#F8F9FA] border-b border-[#DEE2E6] flex items-center justify-between">
          <h3 class="text-sm font-bold text-gray-900">
            {{ termModal.originalName ? 'Edit Academic Term' : 'New Academic Term' }}
          </h3>
          <button type="button" @click="termModal.open = false" class="text-gray-400 hover:text-gray-600">
            <X class="h-4 w-4" />
          </button>
        </div>
        <form @submit.prevent="saveTerm" class="p-5 space-y-3.5 text-xs">
          <div>
            <label class="block font-semibold text-gray-700 mb-1">Academic Year *</label>
            <select v-model="termModal.academic_year" required class="odoo-input">
              <option v-for="ay in termsData.academic_years" :key="ay" :value="ay">{{ ay }}</option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-gray-700 mb-1">Term Name *</label>
            <input v-model="termModal.term_name" type="text" required placeholder="e.g., Spring 2027" class="odoo-input" />
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label class="block font-semibold text-gray-700 mb-1">Start Date *</label>
              <input v-model="termModal.term_start_date" type="date" required class="odoo-input" />
            </div>
            <div>
              <label class="block font-semibold text-gray-700 mb-1">End Date *</label>
              <input v-model="termModal.term_end_date" type="date" required class="odoo-input" />
            </div>
          </div>
          <div class="flex justify-end gap-2 pt-3 border-t border-[#E5E7EB]">
            <button type="button" @click="termModal.open = false" class="odoo-btn-secondary">Cancel</button>
            <button type="submit" class="odoo-btn-primary">Save</button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { portalCall } from '@/lib/api'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toast'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'
import { Sliders, CalendarDays, CalendarRange, Building2, Plus, Save, ExternalLink, X } from 'lucide-vue-next'

const auth = useAuthStore()
const toast = useToastStore()

const tabs = [
  { id: 'defaults', label: 'Education Defaults', icon: Sliders },
  { id: 'years', label: 'Academic Years', icon: CalendarDays },
  { id: 'terms', label: 'Academic Terms', icon: CalendarRange },
  { id: 'depts', label: 'Departments & Batches', icon: Building2 },
]

const settingToggles = [
  { key: 'validate_batch', label: 'Validate Batch in Student Group', desc: 'Enforce batch matching on group creation' },
  { key: 'validate_course', label: 'Validate Course in Enrollment', desc: 'Require course to belong to selected program' },
  { key: 'academic_term_reqd', label: 'Make Academic Term Mandatory', desc: 'Require term on all enrollments & schedules' },
  { key: 'attendance_based_on_course_schedule', label: 'Attendance Based on Schedule', desc: 'Link attendance directly to timetable slots' },
  { key: 'user_creation_skip', label: 'Skip Auto User Creation', desc: 'Do not automatically create Frappe User records' },
]

const activeTab = ref('defaults')

const defaultsForm = reactive({
  school_college_name_abbreviation: '',
  current_academic_year: '',
  current_academic_term: '',
  attendance_freeze_date: '',
  validate_batch: 0,
  validate_course: 0,
  academic_term_reqd: 0,
  attendance_based_on_course_schedule: 0,
  user_creation_skip: 0,
  instructor_created_by: 'Full Name',
})
const academicYears = ref([])
const academicTerms = ref([])
const savingDefaults = ref(false)

const yearsData = reactive({ academic_years: [], active: '' })
const termsData = reactive({ academic_terms: [], academic_years: [], active: '' })
const deptsData = reactive({ departments: [], batches: [] })

const newDepartmentName = ref('')
const newBatchName = ref('')

const yearModal = reactive({
  open: false,
  originalName: null,
  academic_year_name: '',
  year_start_date: '',
  year_end_date: '',
})

const termModal = reactive({
  open: false,
  originalName: null,
  academic_year: '',
  term_name: '',
  term_start_date: '',
  term_end_date: '',
})

async function loadDefaults() {
  const res = await portalCall('get_education_settings')
  Object.assign(defaultsForm, res.settings)
  academicYears.value = res.academic_years
  academicTerms.value = res.academic_terms
}

async function saveDefaults() {
  savingDefaults.value = true
  try {
    await portalCall('update_education_settings', { ...defaultsForm })
    await auth.fetchSchoolInfo()
    toast.success('Education Settings updated and synced.')
  } catch (err) {
    toast.error(err.message)
  } finally {
    savingDefaults.value = false
  }
}

async function loadYears() {
  const res = await portalCall('get_academic_years')
  yearsData.academic_years = res.academic_years
  yearsData.active = res.active
}

function openYearModal(ay) {
  yearModal.open = true
  yearModal.originalName = ay ? ay.name : null
  yearModal.academic_year_name = ay ? ay.academic_year_name : ''
  yearModal.year_start_date = ay ? ay.year_start_date : ''
  yearModal.year_end_date = ay ? ay.year_end_date : ''
}

async function saveYear() {
  try {
    await portalCall('save_academic_year', {
      original_name: yearModal.originalName,
      academic_year_name: yearModal.academic_year_name,
      year_start_date: yearModal.year_start_date,
      year_end_date: yearModal.year_end_date,
    })
    yearModal.open = false
    await loadYears()
    toast.success('Academic Year saved.')
  } catch (err) {
    toast.error(err.message)
  }
}

async function setActiveYear(name) {
  try {
    await portalCall('set_active_academic_year', { academic_year: name })
    await loadYears()
    await auth.fetchSchoolInfo()
    toast.success(`Active Academic Year set to ${name}.`)
  } catch (err) {
    toast.error(err.message)
  }
}

async function loadTerms() {
  const res = await portalCall('get_academic_terms')
  termsData.academic_terms = res.academic_terms
  termsData.academic_years = res.academic_years
  termsData.active = res.active
}

function openTermModal(at) {
  termModal.open = true
  termModal.originalName = at ? at.name : null
  termModal.academic_year = at ? at.academic_year : termsData.academic_years[0] || ''
  termModal.term_name = at ? at.term_name : ''
  termModal.term_start_date = at ? at.term_start_date : ''
  termModal.term_end_date = at ? at.term_end_date : ''
}

async function saveTerm() {
  try {
    await portalCall('save_academic_term', {
      original_name: termModal.originalName,
      academic_year: termModal.academic_year,
      term_name: termModal.term_name,
      term_start_date: termModal.term_start_date,
      term_end_date: termModal.term_end_date,
    })
    termModal.open = false
    await loadTerms()
    toast.success('Academic Term saved.')
  } catch (err) {
    toast.error(err.message)
  }
}

async function setActiveTerm(name) {
  try {
    await portalCall('set_active_academic_term', { academic_term: name })
    await loadTerms()
    await auth.fetchSchoolInfo()
    toast.success('Active Academic Term updated.')
  } catch (err) {
    toast.error(err.message)
  }
}

async function loadDepts() {
  const res = await portalCall('get_departments_and_batches')
  deptsData.departments = res.departments
  deptsData.batches = res.batches
}

async function createDepartment() {
  try {
    await portalCall('save_department', { department_name: newDepartmentName.value })
    newDepartmentName.value = ''
    await loadDepts()
    toast.success('Department created.')
  } catch (err) {
    toast.error(err.message)
  }
}

async function createBatch() {
  try {
    await portalCall('save_student_batch', { batch_name: newBatchName.value })
    newBatchName.value = ''
    await loadDepts()
    toast.success('Student Batch Name created.')
  } catch (err) {
    toast.error(err.message)
  }
}

async function switchTab(id) {
  activeTab.value = id
  try {
    if (id === 'defaults') await loadDefaults()
    else if (id === 'years') await loadYears()
    else if (id === 'terms') await loadTerms()
    else if (id === 'depts') await loadDepts()
  } catch (err) {
    toast.error(err.message)
  }
}

onMounted(() => switchTab('defaults'))
</script>
