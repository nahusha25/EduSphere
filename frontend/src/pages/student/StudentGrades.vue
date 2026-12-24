<template>
  <div class="flex flex-col gap-6">
    <!-- Normal Screen View -->
    <div class="print:hidden flex flex-col gap-5">
      <OdooControlPanel
        title="Grades & Official Transcript"
        breadcrumb="Academics"
        subtitle="Published assessment results, criteria-level marks, GPA summary, and printable report card."
      >
        <template #primary-action>
          <button type="button" @click="openTranscript" class="odoo-btn-primary">
            <Printer class="h-3.5 w-3.5" />
            Print / Download Report Card
          </button>
        </template>
      </OdooControlPanel>

      <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
        {{ error }}
      </div>

      <!-- KPI Strip -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard :icon="Percent" label="Overall average" :value="data.summary?.average_percentage ?? 0" tone="brand" suffix="%" :meter="data.summary?.average_percentage ?? 0" :hint="`Across ${$plural(data.summary?.total_graded, 'published exam')}`" />
        <StatCard :icon="GraduationCap" label="GPA" :value="data.summary?.gpa ?? 0" tone="tide" :out-of="10" :meter="(data.summary?.gpa ?? 0) * 10" :hint="'10-point grading scale'" />
        <StatCard :icon="CheckCircle2" label="Courses passed" :value="data.summary?.courses_passed ?? 0" tone="good" :out-of="data.summary?.total_graded ?? 0" :meter="data.summary?.total_graded ? (data.summary.courses_passed / data.summary.total_graded) * 100 : 0" :hint="'40% needed to pass'" />
        <StatCard :icon="CalendarClock" label="Upcoming exams" :value="data.summary?.upcoming_exams_count ?? 0" tone="warn" :hint="`Scheduled for ${data.student?.section || 'your section'}`" />
      </div>

      <!-- Marks by course -->
      <div v-if="courseBars.length" class="odoo-card p-5 sm:p-6 grid grid-cols-1 lg:grid-cols-[1fr_260px] gap-8">
        <div>
          <h3 class="text-lg font-bold text-gray-900">Marks by course</h3>
          <p class="text-sm text-gray-500 mb-5">Average percentage in each course</p>
          <ColumnChart :bars="courseBars" :max="100" label="Marks by course" />
        </div>
        <dl class="flex flex-col justify-center gap-6 lg:border-l lg:border-line-soft lg:pl-8">
          <div>
            <dt class="flex items-center gap-2 text-sm text-gray-500"><TrendingUp class="h-4 w-4 text-emerald-600" />Strongest course</dt>
            <dd class="mt-1 text-base font-semibold text-gray-900">{{ ranked[0].name }}</dd>
            <dd class="text-sm text-gray-500">{{ ranked[0].value }}%</dd>
          </div>
          <div v-if="ranked.length > 1">
            <dt class="flex items-center gap-2 text-sm text-gray-500"><Target class="h-4 w-4 text-amber-600" />Most room to improve</dt>
            <dd class="mt-1 text-base font-semibold text-gray-900">{{ ranked.at(-1).name }}</dd>
            <dd class="text-sm text-gray-500">{{ ranked.at(-1).value }}%</dd>
          </div>
        </dl>
      </div>

      <!-- Filter Tabs -->
      <div class="flex flex-wrap items-center gap-1.5">
        <button
          v-for="tab in groupTabs"
          :key="tab"
          type="button"
          @click="activeGroup = tab"
          class="rounded-md px-3 py-1.5 text-xs font-medium border transition"
          :class="
            activeGroup === tab
              ? 'bg-brand text-white border-brand'
              : 'bg-white border-line text-gray-600 hover:bg-gray-50'
          "
        >
          {{ tab }}
        </button>
      </div>

      <!-- Published Course Grades Table -->
      <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <h3 class="text-sm font-semibold text-slate-900">Published Results</h3>
          <span class="text-xs text-slate-500">Click any row to inspect criteria marks</span>
        </div>
        <SkeletonRows v-if="loading" />
        <div v-else-if="!filteredResults.length" class="p-8 text-center text-sm text-slate-500">
          No published assessment results available yet.
        </div>
        <div v-else class="divide-y divide-slate-100">
          <div v-for="res in filteredResults" :key="res.name">
            <button
              type="button"
              @click="toggleExpand(res.name)"
              class="w-full text-left px-5 py-4 hover:bg-slate-50/70 transition flex flex-wrap items-center justify-between gap-4"
            >
              <div class="min-w-[220px]">
                <div class="flex items-center gap-2">
                  <span class="text-sm font-bold text-slate-900">{{ res.course_name }}</span>
                  <span class="rounded bg-slate-100 px-2 py-0.5 text-2xs font-medium text-slate-600">
                    {{ res.assessment_group }}
                  </span>
                </div>
                <div class="text-xs text-slate-500 mt-0.5">
                  {{ res.assessment_name }} · {{ $date(res.schedule_date) || res.academic_term_label }}
                </div>
              </div>

              <div class="flex items-center gap-5 ml-auto">
                <div class="w-32 hidden sm:block">
                  <div class="flex justify-between text-2xs font-semibold text-slate-600 mb-1">
                    <span>{{ res.total_score }} / {{ res.maximum_score }}</span>
                    <span>{{ res.percentage }}%</span>
                  </div>
                  <div class="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                    <div
                      class="h-full rounded-full transition-all"
                      :class="res.passed ? 'bg-indigo-600' : 'bg-rose-500'"
                      :style="{ width: `${Math.min(res.percentage, 100)}%` }"
                    />
                  </div>
                </div>

                <div class="text-right sm:hidden">
                  <div class="text-sm font-bold text-slate-900">{{ res.total_score }} / {{ res.maximum_score }}</div>
                  <div class="text-xs text-slate-500">{{ res.percentage }}%</div>
                </div>

                <span
                  class="inline-flex items-center justify-center min-w-[38px] rounded-lg px-2.5 py-1 text-xs font-bold"
                  :class="gradeBadgeClass(res.grade)"
                >
                  {{ res.grade }}
                </span>

                <ChevronDown
                  class="h-4 w-4 text-slate-400 transition-transform"
                  :class="{ 'rotate-180': expanded[res.name] }"
                />
              </div>
            </button>

            <!-- Expandable Criteria Breakdown -->
            <div v-if="expanded[res.name]" class="bg-slate-50/80 border-t border-slate-100 px-5 py-3.5">
              <div class="text-2xs font-semibold text-slate-500 mb-2">
                Criteria Breakdown
              </div>
              <div class="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div
                  v-for="det in res.details"
                  :key="det.assessment_criteria"
                  class="rounded-lg bg-white border border-slate-200 px-3.5 py-2.5 flex items-center justify-between"
                >
                  <div>
                    <div class="text-xs font-semibold text-slate-800">{{ det.assessment_criteria }}</div>
                    <div class="text-2xs text-slate-500">Max: {{ det.maximum_score }}</div>
                  </div>
                  <div class="text-right">
                    <div class="text-sm font-bold text-slate-900">{{ det.score }}</div>
                    <div class="text-2xs font-semibold text-indigo-600">Grade {{ det.grade }}</div>
                  </div>
                </div>
              </div>
              <div v-if="res.comment" class="mt-2.5 text-xs text-slate-600">
                <span class="font-semibold">Instructor Remark:</span> {{ res.comment }}
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Upcoming Exams -->
      <div v-if="data.upcoming_exams?.length" class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200">
          <h3 class="text-sm font-semibold text-slate-900">Upcoming Scheduled Exams</h3>
        </div>
        <div class="divide-y divide-slate-100">
          <div
            v-for="ex in data.upcoming_exams"
            :key="ex.name"
            class="px-5 py-3.5 flex flex-wrap items-center justify-between gap-3"
          >
            <div>
              <div class="text-sm font-semibold text-slate-900">{{ ex.assessment_name }}</div>
              <div class="text-xs text-slate-500 mt-0.5">{{ ex.course_name }} · {{ ex.assessment_group }}</div>
            </div>
            <div class="flex items-center gap-2 text-xs">
              <span v-if="ex.room_name" class="rounded-md bg-slate-100 px-2.5 py-1 font-semibold text-slate-700">
                {{ ex.room_name }}
              </span>
              <span class="rounded-md bg-indigo-50 px-2.5 py-1 font-semibold text-indigo-700">
                {{ $date(ex.schedule_date) }} · {{ ex.from_time }}–{{ ex.to_time }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Official Transcript / Report Card Modal (and Print Layout) -->
    <div
      v-if="showTranscript"
      class="fixed inset-0 z-50 bg-slate-900/60 modal-scrim flex items-start justify-center overflow-y-auto p-4 sm:p-8 print:static print:inset-auto print:bg-white print:p-0 print:block"
    >
      <div class="bg-white rounded-2xl max-w-4xl w-full shadow-2xl border border-slate-200 overflow-hidden print:shadow-none print:border-0 print:rounded-none print:max-w-none">
        <!-- Modal Controls (hidden on print) -->
        <div class="px-6 py-3.5 bg-brand text-white flex items-center justify-between print:hidden">
          <span class="text-sm font-semibold">Official Academic Transcript Preview</span>
          <div class="flex items-center gap-2.5">
            <button
              type="button"
              @click="triggerPrint"
              class="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white"
            >
              <Printer class="h-3.5 w-3.5" />
              Print / Save PDF
            </button>
            <button
              type="button"
              @click="showTranscript = false"
              class="rounded-lg bg-white/10 hover:bg-white/20 px-3 py-1.5 text-xs font-semibold text-white"
            >
              Close
            </button>
          </div>
        </div>

        <!-- Printable Report Card Content -->
        <div class="p-8 sm:p-10 text-slate-900 print:p-4">
          <!-- Institution Header -->
          <div class="border-b-2 border-brand pb-4 flex items-start justify-between gap-4">
            <div>
              <h1 class="text-2xl font-bold tracking-tight text-slate-900">
                {{ data.institution?.name || 'Demo University' }}
              </h1>
              <p class="text-xs font-semibold uppercase tracking-widest text-slate-500 mt-1">
                Official Academic Transcript &amp; Statement of Marks
              </p>
            </div>
            <div class="text-right text-xs text-slate-600">
              <div><span class="font-semibold">Academic Year:</span> {{ data.institution?.academic_year }}</div>
              <div><span class="font-semibold">Term:</span> {{ data.institution?.academic_term_label }}</div>
              <div><span class="font-semibold">Issued:</span> {{ issuedDate }}</div>
            </div>
          </div>

          <!-- Student Metadata Grid -->
          <div class="mt-5 grid grid-cols-2 sm:grid-cols-4 gap-4 bg-slate-50 border border-slate-200 rounded-lg p-4 text-xs">
            <div>
              <div class="text-slate-500 uppercase text-3xs font-semibold">Student Name</div>
              <div class="font-bold text-slate-900 mt-0.5">{{ data.student?.name }}</div>
            </div>
            <div>
              <div class="text-slate-500 uppercase text-3xs font-semibold">Student ID</div>
              <div class="font-bold text-slate-900 mt-0.5">{{ data.student?.id }}</div>
            </div>
            <div>
              <div class="text-slate-500 uppercase text-3xs font-semibold">Program</div>
              <div class="font-bold text-slate-900 mt-0.5">{{ data.student?.program }}</div>
            </div>
            <div>
              <div class="text-slate-500 uppercase text-3xs font-semibold">Section</div>
              <div class="font-bold text-slate-900 mt-0.5">{{ data.student?.section }}</div>
            </div>
          </div>

          <!-- Marks Table -->
          <table class="mt-6 w-full text-left text-xs border border-slate-300 border-collapse">
            <thead class="bg-slate-100 text-slate-700 uppercase text-3xs font-bold">
              <tr>
                <th class="border border-slate-300 px-3 py-2">Course</th>
                <th class="border border-slate-300 px-3 py-2">Assessment</th>
                <th class="border border-slate-300 px-3 py-2 text-center">Score</th>
                <th class="border border-slate-300 px-3 py-2 text-center">Max</th>
                <th class="border border-slate-300 px-3 py-2 text-center">%</th>
                <th class="border border-slate-300 px-3 py-2 text-center">Grade</th>
                <th class="border border-slate-300 px-3 py-2 text-center">Result</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="res in data.results || []" :key="res.name">
                <td class="border border-slate-300 px-3 py-2 font-semibold">{{ res.course_name }}</td>
                <td class="border border-slate-300 px-3 py-2">{{ res.assessment_name }}</td>
                <td class="border border-slate-300 px-3 py-2 text-center font-semibold">{{ res.total_score }}</td>
                <td class="border border-slate-300 px-3 py-2 text-center">{{ res.maximum_score }}</td>
                <td class="border border-slate-300 px-3 py-2 text-center">{{ res.percentage }}%</td>
                <td class="border border-slate-300 px-3 py-2 text-center font-bold">{{ res.grade }}</td>
                <td class="border border-slate-300 px-3 py-2 text-center font-semibold">
                  {{ res.passed ? 'PASS' : 'FAIL' }}
                </td>
              </tr>
            </tbody>
          </table>

          <!-- Summary & Grading Legend -->
          <div class="mt-5 grid grid-cols-1 sm:grid-cols-2 gap-4 items-start">
            <div class="border border-slate-300 rounded-lg p-3.5 text-xs">
              <div class="font-bold uppercase text-3xs text-slate-500 mb-2">Cumulative Summary</div>
              <div class="flex justify-between py-1 border-b border-slate-100">
                <span>Overall Percentage</span>
                <span class="font-bold">{{ data.summary?.average_percentage ?? 0 }}%</span>
              </div>
              <div class="flex justify-between py-1 border-b border-slate-100">
                <span>Cumulative GPA (10-Point Scale)</span>
                <span class="font-bold">{{ data.summary?.gpa ?? 0 }} / 10.00</span>
              </div>
              <div class="flex justify-between py-1">
                <span>Academic Standing</span>
                <span class="font-bold text-emerald-700">
                  {{ (data.summary?.courses_passed ?? 0) === (data.summary?.total_graded ?? 0) ? 'GOOD STANDING / PASS' : 'ACADEMIC REVIEW' }}
                </span>
              </div>
            </div>

            <div class="border border-slate-300 rounded-lg p-3.5 text-xs">
              <div class="font-bold uppercase text-3xs text-slate-500 mb-2">Grading Scale Legend</div>
              <div class="flex flex-wrap gap-2">
                <span
                  v-for="iv in data.grading_legend || []"
                  :key="iv.grade_code"
                  class="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 text-2xs"
                >
                  <strong>{{ iv.grade_code }}</strong> ≥ {{ iv.threshold }}%
                </span>
              </div>
            </div>
          </div>

          <!-- Signatures -->
          <div class="mt-12 pt-6 grid grid-cols-2 gap-12 text-xs text-slate-600">
            <div class="border-t border-slate-400 pt-2 text-center">Controller of Examinations</div>
            <div class="border-t border-slate-400 pt-2 text-center">Registrar / Dean of Academics</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import SkeletonRows from '@/components/SkeletonRows.vue'
import StatCard from '@/components/StatCard.vue'
import ColumnChart from '@/components/ColumnChart.vue'
import { computed, onMounted, reactive, ref } from 'vue'
import { ChevronDown, Printer, Percent, GraduationCap, CheckCircle2, CalendarClock, TrendingUp, Target } from 'lucide-vue-next'
import { plural } from '@/lib/format'
import { portalCall } from '@/lib/api'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const data = ref({})
const loading = ref(true)
const error = ref('')
const activeGroup = ref('All')
const expanded = reactive({})
const showTranscript = ref(false)
const issuedDate = new Date().toLocaleDateString()

const groupTabs = computed(() => {
  const groups = new Set((data.value.results || []).map((r) => r.assessment_group).filter(Boolean))
  return ['All', ...Array.from(groups)]
})

const filteredResults = computed(() => {
  const list = data.value.results || []
  if (activeGroup.value === 'All') return list
  return list.filter((r) => r.assessment_group === activeGroup.value)
})

const courses = computed(() => {
  const map = new Map()
  for (const r of filteredResults.value) {
    const c = map.get(r.course_name) || { name: r.course_name, marks: [] }
    c.marks.push(r.percentage)
    map.set(r.course_name, c)
  }
  return [...map.values()]
    .map((c) => ({ ...c, value: +(c.marks.reduce((a, b) => a + b, 0) / c.marks.length).toFixed(1) }))
    .sort((a, b) => a.name.localeCompare(b.name))
})
const ranked = computed(() => [...courses.value].sort((a, b) => b.value - a.value))
const courseBars = computed(() =>
  courses.value.map((c) => ({
    label: c.name.split(' ')[0],
    full: c.name,
    value: c.value,
    text: `${c.value}%`,
    note: plural(c.marks.length, 'exam'),
    tone: c.value < 40 ? 'bad' : '',
  }))
)

function toggleExpand(name) {
  expanded[name] = !expanded[name]
}

function gradeBadgeClass(grade) {
  if (grade === 'A+' || grade === 'A') return 'bg-emerald-100 text-emerald-800'
  if (grade === 'B+' || grade === 'B') return 'bg-indigo-100 text-indigo-800'
  if (grade === 'C' || grade === 'D') return 'bg-amber-100 text-amber-800'
  if (grade === 'F') return 'bg-rose-100 text-rose-800'
  return 'bg-slate-100 text-slate-700'
}

function openTranscript() {
  showTranscript.value = true
}

function triggerPrint() {
  window.print()
}

onMounted(async () => {
  loading.value = true
  try {
    data.value = await portalCall('get_student_grades')
  } catch (err) {
    error.value = err.message || 'Failed to load student grades'
  } finally {
    loading.value = false
  }
})
</script>
