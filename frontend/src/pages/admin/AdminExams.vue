<template>
  <div class="flex flex-col gap-4">
    <OdooControlPanel
      title="Exams, Analytics & Batch Promotion"
      breadcrumb="Exams"
      subtitle="Schedule Assessment Plans, monitor campus-wide grades, configure grading scales, and promote students."
    >
      <template v-if="activeTab === 'schedule'" #primary-action>
        <button type="button" @click="openScheduleModal" class="odoo-btn-primary">
          + Schedule Exam
        </button>
      </template>

      <template #bottom>
        <div class="flex flex-wrap items-center gap-1.5">
          <button
            v-for="tab in tabs"
            :key="tab.id"
            type="button"
            @click="activeTab = tab.id"
            class="rounded-md px-3 py-1.5 text-xs font-medium border transition"
            :class="
              activeTab === tab.id
                ? 'bg-brand text-white border-brand'
                : 'bg-panel text-gray-600 border-line hover:bg-gray-100'
            "
          >
            {{ tab.label }}
          </button>
        </div>
      </template>
    </OdooControlPanel>

    <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
      {{ error }}
    </div>
    <div v-if="toast" class="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm text-emerald-800 flex items-center justify-between">
      <span>{{ toast }}</span>
      <button type="button" @click="toast = ''" class="text-xs font-semibold underline">Dismiss</button>
    </div>

    <!-- TAB 1: EXAM SCHEDULE -->
    <div v-if="activeTab === 'schedule'" class="flex flex-col gap-4">
      <div class="bg-white border border-slate-200/80 rounded-xl p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div class="flex flex-wrap items-center gap-2.5">
          <select v-model="schedFilter.program" @change="loadPlans" class="rounded-lg border border-slate-200 pl-3 pr-8 py-1.5 text-xs font-medium text-slate-700">
            <option value="All">All Programs</option>
            <option v-for="p in setup.programs || []" :key="p.name" :value="p.name">{{ p.program_name }}</option>
          </select>
          <select v-model="schedFilter.student_group" @change="loadPlans" class="rounded-lg border border-slate-200 pl-3 pr-8 py-1.5 text-xs font-medium text-slate-700">
            <option value="All">All Sections</option>
            <option v-for="s in filteredFilterSections" :key="s.name" :value="s.name">{{ s.student_group_name }}</option>
          </select>
          <select v-model="schedFilter.assessment_group" @change="loadPlans" class="rounded-lg border border-slate-200 pl-3 pr-8 py-1.5 text-xs font-medium text-slate-700">
            <option value="All">All Exam Groups</option>
            <option v-for="g in leafAssessmentGroups" :key="g.name" :value="g.name">{{ g.assessment_group_name }}</option>
          </select>
        </div>
      </div>

      <div class="odoo-card overflow-hidden">
        <div class="overflow-x-auto">
          <table class="odoo-table">
            <thead>
              <tr>
                <th>Assessment Plan</th>
                <th>Section / Course</th>
                <th>Date &amp; Time</th>
                <th>Room &amp; Examiner</th>
                <th class="w-44">Grading Progress</th>
                <th class="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="!plans.length">
                <td colspan="6" class="px-5 py-8 text-center text-sm text-slate-500">No Assessment Plans found.</td>
              </tr>
              <tr v-for="p in plans" :key="p.name" class="hover:bg-slate-50/70">
                <td class="px-5 py-3.5">
                  <div class="font-semibold text-slate-900">{{ p.assessment_name }}</div>
                  <div class="text-2xs text-slate-500">{{ p.assessment_group }} · Max {{ p.maximum_assessment_score }}</div>
                </td>
                <td class="px-4 py-3.5">
                  <div class="text-xs font-semibold text-slate-800">{{ p.student_group }}</div>
                  <div class="text-xs text-slate-500">{{ p.course_name }}</div>
                </td>
                <td class="px-4 py-3.5 text-xs text-slate-700">
                  <div class="font-semibold">{{ $date(p.schedule_date) }}</div>
                  <div class="text-slate-500">{{ p.from_time }} – {{ p.to_time }}</div>
                </td>
                <td class="px-4 py-3.5 text-xs text-slate-700">
                  <div>{{ p.room_name || 'TBA' }}</div>
                  <div class="text-slate-500">{{ p.examiner_name || 'Unassigned' }}</div>
                </td>
                <td class="px-4 py-3.5">
                  <div class="flex justify-between text-2xs font-semibold text-slate-600 mb-1">
                    <span>{{ p.published_count }} / {{ p.total_students }} Pub</span>
                    <span v-if="p.draft_count">{{ p.draft_count }} Draft</span>
                  </div>
                  <div class="h-2 w-full rounded-full bg-slate-100 overflow-hidden">
                    <div
                      class="h-full bg-emerald-500 rounded-full"
                      :style="{ width: `${p.total_students ? Math.round((p.published_count / p.total_students) * 100) : 0}%` }"
                    />
                  </div>
                </td>
                <td class="px-5 py-3.5 text-right">
                  <div class="inline-flex items-center gap-2">
                    <a
                      :href="`/desk/assessment-plan/${p.name}`"
                      target="_blank"
                      class="whitespace-nowrap rounded-md border border-slate-200 px-2.5 py-1 text-2xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      Open in Desk ↗
                    </a>
                    <button
                      type="button"
                      @click="cancelPlan(p)"
                      class="rounded-md border border-rose-200 px-2.5 py-1 text-2xs font-semibold text-rose-600 hover:bg-rose-50"
                    >
                      Cancel
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- TAB 2: PERFORMANCE ANALYTICS -->
    <div v-if="activeTab === 'analytics'" class="flex flex-col gap-5">
      <div class="bg-white border border-slate-200/80 rounded-xl p-4 shadow-sm flex flex-wrap items-center gap-2.5">
        <select v-model="analyticsFilter.program" @change="loadAnalytics" class="rounded-lg border border-slate-200 pl-3 pr-8 py-1.5 text-xs font-medium text-slate-700">
          <option value="All">All Programs</option>
          <option v-for="p in setup.programs || []" :key="p.name" :value="p.name">{{ p.program_name }}</option>
        </select>
        <select v-model="analyticsFilter.student_group" @change="loadAnalytics" class="rounded-lg border border-slate-200 pl-3 pr-8 py-1.5 text-xs font-medium text-slate-700">
          <option value="All">All Sections</option>
          <option v-for="s in setup.sections || []" :key="s.name" :value="s.name">{{ s.student_group_name }}</option>
        </select>
        <select v-model="analyticsFilter.assessment_group" @change="loadAnalytics" class="rounded-lg border border-slate-200 pl-3 pr-8 py-1.5 text-xs font-medium text-slate-700">
          <option value="All">All Exam Groups</option>
          <option v-for="g in leafAssessmentGroups" :key="g.name" :value="g.name">{{ g.assessment_group_name }}</option>
        </select>
      </div>

      <!-- KPI Strip -->
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard :icon="CheckCircle2" label="Pass rate" :value="analytics.kpis?.pass_rate ?? 0" tone="good" suffix="%" :meter="analytics.kpis?.pass_rate ?? 0" :hint="'40% needed to pass'" />
        <StatCard :icon="Percent" label="Campus average" :value="analytics.kpis?.avg_percentage ?? 0" tone="brand" suffix="%" :meter="analytics.kpis?.avg_percentage ?? 0" :hint="'Across all published results'" />
        <StatCard :icon="FileText" label="Graded results" :value="analytics.kpis?.total_results ?? 0" tone="tide" :hint="'Published so far'" />
        <StatCard :icon="AlertTriangle" label="At-risk students" :value="analytics.kpis?.at_risk_count ?? 0" :tone="analytics.kpis?.at_risk_count ? 'bad' : 'good'" :hint="'Grade F or below 40%'" />
      </div>

      <!-- Grade Distribution + At-Risk -->
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div class="bg-white border border-slate-200/80 rounded-xl p-5 shadow-sm">
          <h3 class="text-lg font-bold text-slate-900">Grade distribution</h3>
          <p class="text-sm text-slate-500 mb-5">Results at each grade</p>
          <ColumnChart :bars="gradeBars" :height="230" label="Grade distribution" />
        </div>

        <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
          <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
            <h3 class="text-sm font-semibold text-slate-900">Students Needing Attention</h3>
            <span class="text-xs text-slate-500">Grade F or &lt; 40%</span>
          </div>
          <div v-if="!analytics.at_risk_students?.length" class="p-8 text-center text-sm text-emerald-700">
            All graded students are currently above the passing threshold.
          </div>
          <div v-else class="divide-y divide-slate-100 max-h-72 overflow-y-auto">
            <div v-for="st in analytics.at_risk_students" :key="st.student" class="px-5 py-3 flex items-center justify-between">
              <div>
                <div class="text-sm font-semibold text-slate-900">{{ st.student_name }}</div>
                <div class="text-xs text-slate-500">{{ st.student_group }} · Failed: {{ st.failed_courses.join(', ') || 'Low Avg' }}</div>
              </div>
              <span class="rounded-full bg-rose-50 text-rose-700 px-2.5 py-0.5 text-xs font-bold">{{ st.avg_pct }}%</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Course-wise Performance -->
      <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200">
          <h3 class="text-sm font-semibold text-slate-900">Course-wise Performance</h3>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="border-b border-slate-200 text-2xs font-semibold text-slate-500">
              <tr>
                <th class="px-5 py-3">Course</th>
                <th class="px-4 py-3 text-center">Graded</th>
                <th class="px-4 py-3 text-center">Avg %</th>
                <th class="px-4 py-3 text-center">Pass %</th>
                <th class="px-4 py-3 text-center">Highest</th>
                <th class="px-4 py-3 text-center">Lowest</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100">
              <tr v-for="c in analytics.course_breakdown || []" :key="c.course" class="hover:bg-slate-50/70">
                <td class="px-5 py-3 font-semibold text-slate-900">{{ c.course_name }}</td>
                <td class="px-4 py-3 text-center text-slate-600">{{ c.graded_count }}</td>
                <td class="px-4 py-3">
                  <div class="flex items-center justify-center gap-3">
                    <span class="h-2 w-28 rounded-full bg-brand-soft overflow-hidden hidden sm:block">
                      <span class="block h-full rounded-full bg-brand" :style="{ width: `${c.avg_pct}%` }" />
                    </span>
                    <span class="font-semibold text-slate-900 tabular-nums">{{ c.avg_pct }}%</span>
                  </div>
                </td>
                <td class="px-4 py-3 text-center">
                  <span class="rounded-full bg-emerald-50 text-emerald-700 px-2.5 py-0.5 text-xs font-semibold">{{ c.pass_rate }}%</span>
                </td>
                <td class="px-4 py-3 text-center text-slate-700">{{ c.highest_pct }}%</td>
                <td class="px-4 py-3 text-center text-slate-700">{{ c.lowest_pct }}%</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- TAB 3: GRADING & CRITERIA SETUP -->
    <div v-if="activeTab === 'setup'" class="grid grid-cols-1 lg:grid-cols-12 gap-5">
      <!-- Grading Scales -->
      <div class="lg:col-span-7 bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <h3 class="text-sm font-semibold text-slate-900">Grading Scales</h3>
          <button
            type="button"
            @click="openScaleModal(null)"
            class="rounded-lg bg-navy px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-hover"
          >
            + New Grading Scale
          </button>
        </div>
        <div class="divide-y divide-slate-100">
          <div v-for="gs in setup.grading_scales || []" :key="gs.name" class="p-5">
            <div class="flex items-center justify-between gap-3">
              <div>
                <div class="text-sm font-bold text-slate-900">{{ gs.grading_scale_name }}</div>
                <div class="text-xs text-slate-500">{{ gs.intervals?.length || 0 }} grade intervals</div>
              </div>
              <div class="flex items-center gap-2">
                <button
                  type="button"
                  @click="openScaleModal(gs)"
                  class="whitespace-nowrap rounded-md border border-slate-200 px-2.5 py-1 text-2xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Edit
                </button>
                <a
                  :href="`/desk/grading-scale/${gs.name}`"
                  target="_blank"
                  class="whitespace-nowrap rounded-md border border-slate-200 px-2.5 py-1 text-2xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Open in Desk ↗
                </a>
              </div>
            </div>
            <div class="mt-3 flex flex-wrap gap-2">
              <span
                v-for="iv in gs.intervals || []"
                :key="iv.grade_code"
                class="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-800"
              >
                <strong>{{ iv.grade_code }}</strong> ≥ {{ iv.threshold }}%
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Criteria & Groups -->
      <div class="lg:col-span-5 flex flex-col gap-5">
        <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
          <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
            <h3 class="text-sm font-semibold text-slate-900">Assessment Criteria</h3>
            <a href="/desk/assessment-criteria" target="_blank" class="text-2xs font-semibold text-indigo-600 hover:underline">
              Open in Desk ↗
            </a>
          </div>
          <div class="p-4 flex gap-2 border-b border-slate-100">
            <input
              v-model="newCriteriaName"
              type="text"
              placeholder="e.g., Viva / Oral Exam"
              class="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
            />
            <button
              type="button"
              @click="addCriteria"
              class="rounded-lg bg-navy px-3 py-1.5 text-xs font-semibold text-white"
            >
              Add
            </button>
          </div>
          <div class="p-4 flex flex-wrap gap-2">
            <span
              v-for="c in setup.assessment_criteria || []"
              :key="c.name"
              class="rounded-lg bg-indigo-50 text-indigo-800 px-2.5 py-1 text-xs font-semibold"
            >
              {{ c.assessment_criteria }}
            </span>
          </div>
        </div>

        <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
          <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
            <h3 class="text-sm font-semibold text-slate-900">Assessment Groups</h3>
            <a href="/desk/assessment-group" target="_blank" class="text-2xs font-semibold text-indigo-600 hover:underline">
              Open in Desk ↗
            </a>
          </div>
          <div class="p-4 flex gap-2 border-b border-slate-100">
            <input
              v-model="newGroupName"
              type="text"
              placeholder="e.g., Unit Test 1"
              class="flex-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs"
            />
            <button
              type="button"
              @click="addGroup"
              class="rounded-lg bg-navy px-3 py-1.5 text-xs font-semibold text-white"
            >
              Add
            </button>
          </div>
          <div class="p-4 flex flex-wrap gap-2">
            <span
              v-for="g in leafAssessmentGroups"
              :key="g.name"
              class="rounded-lg bg-slate-100 text-slate-800 px-2.5 py-1 text-xs font-semibold"
            >
              {{ g.assessment_group_name }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- TAB 4: BATCH TERM PROMOTION -->
    <div v-if="activeTab === 'promotion'" class="flex flex-col gap-5">
      <div class="bg-white border border-slate-200/80 rounded-xl p-5 shadow-sm">
        <h3 class="text-sm font-bold text-slate-900 mb-3">Batch Term Promotion (Program Enrollment Tool)</h3>
        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-7 gap-3 items-end">
          <div>
            <label class="block text-2xs font-semibold text-slate-500 mb-1">Source Year</label>
            <select v-model="promo.source_year" class="w-full rounded-lg border border-slate-200 pl-3 pr-8.5 py-2 text-xs">
              <option v-for="y in setup.academic_years || []" :key="y.name" :value="y.name">{{ y.name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-2xs font-semibold text-slate-500 mb-1">Source Term</label>
            <select v-model="promo.source_term" class="w-full rounded-lg border border-slate-200 pl-3 pr-8.5 py-2 text-xs">
              <option v-for="t in setup.academic_terms || []" :key="t.name" :value="t.name">{{ termLabel(t) }}</option>
            </select>
          </div>
          <div>
            <label class="block text-2xs font-semibold text-slate-500 mb-1">Program</label>
            <select v-model="promo.program" class="w-full rounded-lg border border-slate-200 pl-3 pr-8.5 py-2 text-xs">
              <option v-for="p in setup.programs || []" :key="p.name" :value="p.name">{{ p.program_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-2xs font-semibold text-slate-500 mb-1">Section Filter</label>
            <select v-model="promo.student_group" class="w-full rounded-lg border border-slate-200 pl-3 pr-8.5 py-2 text-xs">
              <option value="All">All Sections</option>
              <option v-for="s in promoSections" :key="s.name" :value="s.name">{{ s.student_group_name }}</option>
            </select>
          </div>
          <div>
            <label class="block text-2xs font-semibold text-slate-500 mb-1">Target Term</label>
            <select v-model="promo.target_term" class="w-full rounded-lg border border-slate-200 pl-3 pr-8.5 py-2 text-xs">
              <option v-for="t in setup.academic_terms || []" :key="t.name" :value="t.name">{{ termLabel(t) }}</option>
            </select>
          </div>
          <div>
            <label class="block text-2xs font-semibold text-slate-500 mb-1">Target Section</label>
            <select v-model="promo.target_group" class="w-full rounded-lg border border-slate-200 pl-3 pr-8.5 py-2 text-xs">
              <option value="">Keep Existing</option>
              <option v-for="s in promoSections" :key="s.name" :value="s.name">{{ s.student_group_name }}</option>
            </select>
          </div>
          <button
            type="button"
            @click="loadCandidates"
            class="rounded-lg bg-brand hover:bg-brand-hover px-4 py-2 text-xs font-semibold text-white"
          >
            Load Candidates
          </button>
        </div>
      </div>

      <div class="bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-5 py-3.5 bg-slate-50 border-b border-slate-200 flex flex-wrap items-center justify-between gap-3">
          <div class="flex items-center gap-3">
            <h3 class="text-sm font-semibold text-slate-900">
              Eligible Students ({{ candidates.length }})
            </h3>
            <button
              type="button"
              @click="selectAllPassing"
              class="rounded-md bg-indigo-50 hover:bg-indigo-100 text-indigo-700 px-2.5 py-1 text-xs font-semibold"
            >
              Select All Passing
            </button>
            <button
              type="button"
              @click="selectedStudents = []"
              class="text-xs font-medium text-slate-500 hover:underline"
            >
              Clear
            </button>
          </div>
          <button
            type="button"
            :disabled="!selectedStudents.length || promoting"
            @click="runPromotion"
            class="rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 px-4 py-2 text-xs font-semibold text-white shadow-sm"
          >
            {{ promoting ? 'Promoting...' : `Promote Selected Students (${selectedStudents.length})` }}
          </button>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="border-b border-slate-200 text-2xs font-semibold text-slate-500">
              <tr>
                <th class="px-5 py-3 w-10"></th>
                <th class="px-4 py-3">Student</th>
                <th class="px-4 py-3">Section</th>
                <th class="px-4 py-3 text-center">Attendance %</th>
                <th class="px-4 py-3 text-center">Exam Avg %</th>
                <th class="px-4 py-3 text-center">Exam Status</th>
                <th class="px-5 py-3 text-right">Target Term Status</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-100">
              <tr v-if="!candidates.length">
                <td colspan="7" class="px-5 py-8 text-center text-sm text-slate-500">
                  Click "Load Candidates" to review students for promotion.
                </td>
              </tr>
              <tr v-for="c in candidates" :key="c.student" class="hover:bg-slate-50/70">
                <td class="px-5 py-3">
                  <input
                    v-model="selectedStudents"
                    type="checkbox"
                    :value="c.student"
                    :disabled="c.already_enrolled_target"
                    class="rounded border-slate-300 text-indigo-600"
                  />
                </td>
                <td class="px-4 py-3">
<div class="flex items-center gap-3">
                  <PersonAvatar :name="c.student_name" />
                  <div class="min-w-0"><div class="font-semibold text-slate-900">{{ c.student_name }}</div>
                  <div class="text-2xs text-slate-400">{{ c.student }}</div>
                  </div>
                  </div>
                </td>
                <td class="px-4 py-3 text-xs text-slate-700">{{ c.section }}</td>
                <td class="px-4 py-3 text-center text-xs font-semibold text-slate-700">{{ c.attendance_pct }}%</td>
                <td class="px-4 py-3 text-center text-xs font-semibold text-slate-700">{{ c.exam_avg_pct }}%</td>
                <td class="px-4 py-3 text-center">
                  <span
                    class="rounded-full px-2.5 py-0.5 text-2xs font-semibold"
                    :class="
                      c.exam_status === 'Pass'
                        ? 'bg-emerald-50 text-emerald-700'
                        : c.exam_status === 'Needs Review'
                          ? 'bg-rose-50 text-rose-700'
                          : 'bg-slate-100 text-slate-600'
                    "
                  >
                    {{ c.exam_status }}
                  </span>
                </td>
                <td class="px-5 py-3 text-right text-xs">
                  <span v-if="c.already_enrolled_target" class="rounded-full bg-indigo-50 text-indigo-700 px-2.5 py-0.5 font-semibold">
                    Already Enrolled
                  </span>
                  <span v-else class="text-slate-500">Ready</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <!-- Schedule Exam Modal -->
    <div v-if="showScheduleModal" class="fixed inset-0 z-50 bg-slate-900/50 modal-scrim flex items-center justify-center p-4 overflow-y-auto">
      <div class="bg-white rounded-2xl max-w-2xl w-full p-6 shadow-xl border border-slate-200 my-8">
        <h3 class="text-base font-bold text-slate-900">Schedule New Exam (Assessment Plan)</h3>
        <div class="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3.5 text-xs">
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Section *</label>
            <select v-model="examForm.student_group" class="w-full rounded-lg border border-slate-200 pl-3 pr-8 py-2">
              <option value="">Select Section</option>
              <option v-for="s in setup.sections || []" :key="s.name" :value="s.name">
                {{ s.student_group_name }} ({{ s.program }})
              </option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Course *</label>
            <select v-model="examForm.course" class="w-full rounded-lg border border-slate-200 pl-3 pr-8 py-2">
              <option value="">Select Course</option>
              <option v-for="c in modalCourses" :key="c.course || c.name" :value="c.course || c.name">
                {{ c.course_name }}
              </option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Assessment Group *</label>
            <select v-model="examForm.assessment_group" class="w-full rounded-lg border border-slate-200 pl-3 pr-8 py-2">
              <option v-for="g in leafAssessmentGroups" :key="g.name" :value="g.name">{{ g.assessment_group_name }}</option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Grading Scale *</label>
            <select v-model="examForm.grading_scale" class="w-full rounded-lg border border-slate-200 pl-3 pr-8 py-2">
              <option v-for="gs in setup.grading_scales || []" :key="gs.name" :value="gs.name">{{ gs.grading_scale_name }}</option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Exam Date *</label>
            <input v-model="examForm.schedule_date" type="date" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
          </div>
          <div class="grid grid-cols-2 gap-2">
            <div>
              <label class="block font-semibold text-slate-600 mb-1">From *</label>
              <input v-model="examForm.from_time" type="time" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
            </div>
            <div>
              <label class="block font-semibold text-slate-600 mb-1">To *</label>
              <input v-model="examForm.to_time" type="time" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
            </div>
          </div>
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Examiner</label>
            <select v-model="examForm.examiner" class="w-full rounded-lg border border-slate-200 pl-3 pr-8 py-2">
              <option value="">Select Instructor</option>
              <option v-for="inst in setup.instructors || []" :key="inst.name" :value="inst.name">{{ inst.instructor_name }}</option>
            </select>
          </div>
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Room</label>
            <select v-model="examForm.room" class="w-full rounded-lg border border-slate-200 pl-3 pr-8 py-2">
              <option value="">Select Room</option>
              <option v-for="r in setup.rooms || []" :key="r.name" :value="r.name">{{ r.room_name }}</option>
            </select>
          </div>
          <div class="sm:col-span-2">
            <label class="block font-semibold text-slate-600 mb-1">Assessment Title</label>
            <input v-model="examForm.assessment_name" type="text" placeholder="Auto-generated if left blank" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
          </div>
        </div>

        <!-- Criteria Rows -->
        <div class="mt-4 border-t border-slate-200 pt-4">
          <div class="flex items-center justify-between mb-2">
            <span class="text-xs font-bold text-slate-700">Assessment Criteria (Total: {{ criteriaSum }})</span>
            <button type="button" @click="addExamCriteriaRow" class="text-xs font-semibold text-indigo-600 hover:underline">
              + Add Criterion
            </button>
          </div>
          <div class="space-y-2">
            <div v-for="(row, idx) in examForm.criteria" :key="idx" class="flex items-center gap-2 text-xs">
              <select v-model="row.assessment_criteria" class="flex-1 rounded-lg border border-slate-200 pl-3 pr-8.5 py-1.5">
                <option v-for="c in setup.assessment_criteria || []" :key="c.name" :value="c.name">{{ c.assessment_criteria }}</option>
              </select>
              <input v-model.number="row.maximum_score" type="number" min="1" class="w-24 rounded-lg border border-slate-200 px-2.5 py-1.5" placeholder="Max" />
              <button v-if="examForm.criteria.length > 1" type="button" @click="examForm.criteria.splice(idx, 1)" class="text-rose-600 font-semibold px-2">
                ✕
              </button>
            </div>
          </div>
        </div>

        <div class="mt-6 flex justify-end gap-2.5">
          <button type="button" @click="showScheduleModal = false" class="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700">
            Cancel
          </button>
          <button
            type="button"
            :disabled="savingExam"
            @click="submitExamPlan"
            class="rounded-lg bg-brand hover:bg-brand-hover px-4 py-2 text-xs font-semibold text-white"
          >
            {{ savingExam ? 'Scheduling...' : 'Schedule & Submit Exam' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Grading Scale Modal -->
    <div v-if="showScaleModal" class="fixed inset-0 z-50 bg-slate-900/50 modal-scrim flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl max-w-lg w-full p-6 shadow-xl border border-slate-200">
        <h3 class="text-base font-bold text-slate-900">{{ scaleForm.name ? 'Edit Grading Scale' : 'New Grading Scale' }}</h3>
        <div class="mt-4 space-y-3 text-xs">
          <div>
            <label class="block font-semibold text-slate-600 mb-1">Scale Name *</label>
            <input v-model="scaleForm.grading_scale_name" type="text" class="w-full rounded-lg border border-slate-200 px-3 py-2" />
          </div>
          <div class="flex items-center justify-between pt-2">
            <span class="font-bold text-slate-700">Intervals (must include 0%)</span>
            <button type="button" @click="scaleForm.intervals.push({ grade_code: '', threshold: 0 })" class="font-semibold text-indigo-600 hover:underline">
              + Add Row
            </button>
          </div>
          <div class="space-y-2 max-h-60 overflow-y-auto">
            <div v-for="(iv, idx) in scaleForm.intervals" :key="idx" class="flex items-center gap-2">
              <input v-model="iv.grade_code" type="text" placeholder="Grade (e.g. A+)" class="w-28 rounded-lg border border-slate-200 px-2.5 py-1.5" />
              <input v-model.number="iv.threshold" type="number" min="0" max="100" placeholder="Threshold %" class="w-28 rounded-lg border border-slate-200 px-2.5 py-1.5" />
              <button type="button" @click="scaleForm.intervals.splice(idx, 1)" class="text-rose-600 font-semibold px-2">✕</button>
            </div>
          </div>
        </div>
        <div class="mt-5 flex justify-end gap-2">
          <button type="button" @click="showScaleModal = false" class="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700">
            Cancel
          </button>
          <button type="button" @click="saveScale" class="rounded-lg bg-navy px-4 py-2 text-xs font-semibold text-white">
            Save &amp; Submit
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import PersonAvatar from '@/components/PersonAvatar.vue'
import StatCard from '@/components/StatCard.vue'
import ColumnChart from '@/components/ColumnChart.vue'
import { CheckCircle2, Percent, FileText, AlertTriangle } from 'lucide-vue-next'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { portalCall } from '@/lib/api'
import { localDateStr } from '@/lib/dates'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const tabs = [
  { id: 'schedule', label: 'Exam Schedule' },
  { id: 'analytics', label: 'Performance Analytics' },
  { id: 'setup', label: 'Grading & Criteria Setup' },
  { id: 'promotion', label: 'Batch Term Promotion' },
]

const activeTab = ref('schedule')
const setup = ref({})
const plans = ref([])
const analytics = ref({})
const candidates = ref([])
const selectedStudents = ref([])
const error = ref('')
const toast = ref('')

const schedFilter = reactive({ program: 'All', student_group: 'All', assessment_group: 'All' })
const analyticsFilter = reactive({ program: 'All', student_group: 'All', assessment_group: 'All' })
const promo = reactive({ source_year: '', source_term: '', program: '', student_group: 'All', target_term: '', target_group: '' })

const showScheduleModal = ref(false)
const savingExam = ref(false)
const examForm = reactive({
  student_group: '',
  course: '',
  assessment_group: '',
  grading_scale: '',
  schedule_date: '',
  from_time: '09:30',
  to_time: '12:30',
  examiner: '',
  room: '',
  assessment_name: '',
  criteria: [{ assessment_criteria: '', maximum_score: 100 }],
})

const showScaleModal = ref(false)
const scaleForm = reactive({ name: null, grading_scale_name: '', intervals: [] })
const newCriteriaName = ref('')
const newGroupName = ref('')
const promoting = ref(false)

const leafAssessmentGroups = computed(() =>
  (setup.value.assessment_groups || []).filter((g) => !g.is_group)
)

const filteredFilterSections = computed(() => {
  const all = setup.value.sections || []
  if (schedFilter.program === 'All') return all
  return all.filter((s) => s.program === schedFilter.program)
})

const promoSections = computed(() => {
  const all = setup.value.sections || []
  if (!promo.program) return all
  return all.filter((s) => s.program === promo.program)
})

// Year names already appear in some term ids, but term names alone repeat every year
function termLabel(t) {
  return t.academic_year ? `${t.term_name} (${t.academic_year})` : t.term_name
}

const promoTargetYear = computed(() => {
  const term = (setup.value.academic_terms || []).find((t) => t.name === promo.target_term)
  return term?.academic_year || promo.source_year
})

watch(
  () => promo.program,
  () => {
    promo.student_group = 'All'
    promo.target_group = ''
  }
)

const modalCourses = computed(() => {
  const sec = (setup.value.sections || []).find((s) => s.name === examForm.student_group)
  if (sec) {
    const prog = (setup.value.programs || []).find((p) => p.name === sec.program)
    if (prog?.courses?.length) return prog.courses
  }
  return setup.value.courses || []
})

const criteriaSum = computed(() =>
  examForm.criteria.reduce((sum, r) => sum + (Number(r.maximum_score) || 0), 0)
)

const gradeBars = computed(() => {
  const list = analytics.value.grade_distribution || []
  const total = list.reduce((sum, g) => sum + g.count, 0)
  return list.map((g) => ({
    label: g.grade,
    full: `Grade ${g.grade}`,
    value: g.count,
    text: String(g.count),
    note: total ? `${Math.round((g.count / total) * 100)}% of results` : '',
    tone: g.grade === 'F' ? 'bad' : '',
  }))
})

async function loadSetup() {
  setup.value = await portalCall('get_exam_setup')
  const es = setup.value.education_settings || {}
  if (!promo.source_year) promo.source_year = es.current_academic_year || setup.value.academic_years?.[0]?.name || ''
  if (!promo.source_term) promo.source_term = es.current_academic_term || ''
  if (!promo.program) promo.program = setup.value.programs?.[0]?.name || ''
  if (!promo.target_term) {
    const other = (setup.value.academic_terms || []).find((t) => t.name !== promo.source_term)
    promo.target_term = other?.name || promo.source_term
  }
}

async function loadPlans() {
  plans.value = await portalCall('get_assessment_plans', {
    program: schedFilter.program,
    student_group: schedFilter.student_group,
    assessment_group: schedFilter.assessment_group,
  })
}

async function loadAnalytics() {
  analytics.value = await portalCall('get_exam_analytics', {
    program: analyticsFilter.program,
    student_group: analyticsFilter.student_group,
    assessment_group: analyticsFilter.assessment_group,
  })
}

function openScheduleModal() {
  examForm.student_group = setup.value.sections?.[0]?.name || ''
  examForm.course = ''
  examForm.assessment_group = leafAssessmentGroups.value?.[0]?.name || ''
  examForm.grading_scale = setup.value.grading_scales?.[0]?.name || ''
  examForm.schedule_date = localDateStr(7)
  examForm.from_time = '09:30'
  examForm.to_time = '12:30'
  examForm.examiner = ''
  examForm.room = ''
  examForm.assessment_name = ''
  examForm.criteria = [
    {
      assessment_criteria: setup.value.assessment_criteria?.[0]?.name || '',
      maximum_score: 100,
    },
  ]
  showScheduleModal.value = true
}

function addExamCriteriaRow() {
  examForm.criteria.push({
    assessment_criteria: setup.value.assessment_criteria?.[0]?.name || '',
    maximum_score: 50,
  })
}

async function submitExamPlan() {
  savingExam.value = true
  error.value = ''
  try {
    const res = await portalCall('save_assessment_plan', {
      student_group: examForm.student_group,
      course: examForm.course,
      assessment_group: examForm.assessment_group,
      grading_scale: examForm.grading_scale,
      schedule_date: examForm.schedule_date,
      from_time: examForm.from_time,
      to_time: examForm.to_time,
      examiner: examForm.examiner,
      room: examForm.room,
      assessment_name: examForm.assessment_name,
      maximum_assessment_score: criteriaSum.value,
      assessment_criteria: examForm.criteria,
      submit: 1,
    })
    showScheduleModal.value = false
    toast.value = `Scheduled and submitted ${res.assessment_name}. It now appears on Timetables as an EXAM.`
    await loadPlans()
  } catch (err) {
    error.value = err.message || 'Failed to schedule exam'
  } finally {
    savingExam.value = false
  }
}

async function cancelPlan(p) {
  error.value = ''
  try {
    await portalCall('cancel_assessment_plan', { name: p.name })
    toast.value = `Cancelled ${p.assessment_name}.`
    await loadPlans()
  } catch (err) {
    error.value = err.message || 'Failed to cancel plan'
  }
}

function openScaleModal(gs) {
  if (gs) {
    scaleForm.name = gs.name
    scaleForm.grading_scale_name = gs.grading_scale_name
    scaleForm.intervals = (gs.intervals || []).map((i) => ({ ...i }))
  } else {
    scaleForm.name = null
    scaleForm.grading_scale_name = ''
    scaleForm.intervals = [
      { grade_code: 'A', threshold: 80 },
      { grade_code: 'B', threshold: 60 },
      { grade_code: 'C', threshold: 40 },
      { grade_code: 'F', threshold: 0 },
    ]
  }
  showScaleModal.value = true
}

async function saveScale() {
  error.value = ''
  try {
    await portalCall('save_grading_scale', {
      name: scaleForm.name,
      grading_scale_name: scaleForm.grading_scale_name,
      intervals: scaleForm.intervals,
    })
    showScaleModal.value = false
    toast.value = `Saved Grading Scale "${scaleForm.grading_scale_name}".`
    await loadSetup()
  } catch (err) {
    error.value = err.message || 'Failed to save grading scale'
  }
}

async function addCriteria() {
  if (!newCriteriaName.value.trim()) return
  error.value = ''
  try {
    await portalCall('save_assessment_criteria', { assessment_criteria: newCriteriaName.value.trim() })
    newCriteriaName.value = ''
    await loadSetup()
  } catch (err) {
    error.value = err.message || 'Failed to add assessment criteria'
  }
}

async function addGroup() {
  if (!newGroupName.value.trim()) return
  error.value = ''
  try {
    await portalCall('save_assessment_group', { assessment_group_name: newGroupName.value.trim() })
    newGroupName.value = ''
    await loadSetup()
  } catch (err) {
    error.value = err.message || 'Failed to add assessment group'
  }
}

async function loadCandidates() {
  error.value = ''
  selectedStudents.value = []
  try {
    candidates.value = await portalCall('get_promotion_candidates', {
      academic_year: promo.source_year,
      academic_term: promo.source_term,
      program: promo.program,
      student_group: promo.student_group,
      target_academic_year: promoTargetYear.value,
      target_academic_term: promo.target_term,
      target_program: promo.program,
    })
  } catch (err) {
    error.value = err.message || 'Failed to load promotion candidates'
  }
}

function selectAllPassing() {
  selectedStudents.value = candidates.value
    .filter((c) => !c.already_enrolled_target && c.exam_status !== 'Needs Review')
    .map((c) => c.student)
}

async function runPromotion() {
  promoting.value = true
  error.value = ''
  try {
    const res = await portalCall('promote_students_batch', {
      students: selectedStudents.value,
      target_academic_year: promoTargetYear.value,
      target_academic_term: promo.target_term,
      target_program: promo.program,
      target_student_group: promo.target_group || undefined,
    })
    toast.value = `Promoted ${res.created_count} student(s) (${res.skipped_count} skipped as already enrolled).`
    await loadCandidates()
  } catch (err) {
    error.value = err.message || 'Batch promotion failed'
  } finally {
    promoting.value = false
  }
}

onMounted(async () => {
  try {
    await loadSetup()
    await Promise.all([loadPlans(), loadAnalytics()])
  } catch (err) {
    error.value = err.message || 'Failed to load exams dashboard'
  }
})
</script>
