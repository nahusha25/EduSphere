<template>
  <div class="flex flex-col gap-4">
    <OdooControlPanel
      title="Gradebook"
      breadcrumb="Assessments"
      subtitle="Enter marks, preview grades live, save drafts, or publish results to students."
      :record-count="`${$plural(plans.length, 'plan')}`"
    >
      <template #actions>
        <button type="button" @click="loadPlans" class="odoo-btn-secondary">
          Refresh Plans
        </button>
      </template>
    </OdooControlPanel>

    <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
      {{ error }}
    </div>
    <div v-if="toast" class="rounded-xl bg-emerald-50 border border-emerald-200 px-4 py-3 text-sm text-emerald-800 flex items-center justify-between">
      <span>{{ toast }}</span>
      <button type="button" @click="toast = ''" class="text-xs font-semibold underline">Dismiss</button>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      <!-- Left Plan Selector -->
      <div class="lg:col-span-4 xl:col-span-3 bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div class="px-4 py-3 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
          <h3 class="text-xs font-semibold text-slate-600">Assessment Plans</h3>
          <button type="button" @click="loadPlans" class="text-xs font-semibold text-indigo-600 hover:underline">
            Refresh
          </button>
        </div>
        <SkeletonRows v-if="loadingPlans" />
        <div v-else-if="!plans.length" class="p-6 text-center text-sm text-slate-500">
          No submitted assessment plans assigned to you.
        </div>
        <div v-else class="divide-y divide-slate-100 max-h-[650px] overflow-y-auto">
          <button
            v-for="p in plans"
            :key="p.name"
            type="button"
            @click="selectPlan(p.name)"
            class="w-full text-left px-4 py-3.5 transition-colors flex flex-col gap-1.5"
            :class="selectedPlanName === p.name ? 'bg-brand-soft' : 'hover:bg-slate-50'"
          >
            <div class="flex items-start justify-between gap-2">
              <div class="text-sm font-semibold text-slate-900 leading-snug">{{ p.assessment_name }}</div>
              <span
                class="shrink-0 rounded-full px-2 py-0.5 text-3xs font-semibold"
                :class="progressBadgeClass(p)"
              >
                {{ progressLabel(p) }}
              </span>
            </div>
            <div class="text-xs text-slate-600 truncate">{{ p.course_name }}</div>
            <div class="flex flex-wrap items-center gap-2 text-2xs text-slate-500">
              <span class="rounded bg-slate-100 px-1.5 py-0.5 font-medium text-slate-700">{{ p.student_group }}</span>
              <span>{{ $date(p.schedule_date) }}</span>
              <span v-if="p.room_name">· {{ p.room_name }}</span>
            </div>
          </button>
        </div>
      </div>

      <!-- Right Spreadsheet Marks Grid -->
      <div class="lg:col-span-8 xl:col-span-9 bg-white border border-slate-200/80 rounded-xl shadow-sm overflow-hidden">
        <div v-if="!selectedPlanName" class="p-12 text-center text-sm text-slate-500">
          Select an assessment plan from the left to open the gradebook sheet.
        </div>
        <SkeletonRows v-else-if="loadingSheet" />
        <template v-else-if="sheet">
          <!-- Sheet Header & Toolbar -->
          <div class="px-5 py-3.5 bg-panel border-b border-line flex flex-wrap items-center justify-between gap-3">
            <div>
              <div class="flex items-center gap-2">
                <h3 class="text-sm font-bold text-gray-900">{{ sheet.plan.assessment_name }}</h3>
                <span class="odoo-pill odoo-pill-plum">
                  {{ sheet.plan.student_group }}
                </span>
              </div>
              <p class="text-2xs text-gray-500 mt-0.5 tabular-nums">
                {{ sheet.plan.course_name }} · Max Score: {{ sheet.plan.maximum_assessment_score }} · Scale: {{ sheet.plan.grading_scale }}
              </p>
            </div>
            <div class="flex flex-wrap items-center gap-2">
              <OdooStatusBar
                :stages="['Draft', 'Published']"
                :current="rows.some((r) => r.status === 'Published') ? 'Published' : 'Draft'"
              />
              <button
                type="button"
                :disabled="saving || hasValidationErrors"
                @click="saveScores('draft')"
                class="odoo-btn-secondary"
              >
                {{ saving && savingAction === 'draft' ? 'Saving...' : 'Save Draft' }}
              </button>
              <button
                type="button"
                :disabled="saving || hasValidationErrors || scoredCount === 0"
                @click="confirmPublish = true"
                class="odoo-btn-primary"
              >
                Publish Grades ({{ scoredCount }})
              </button>
            </div>
          </div>

          <!-- Validation Warning -->
          <div v-if="hasValidationErrors" class="px-5 py-2.5 bg-rose-50 border-b border-rose-200 text-xs font-medium text-rose-700">
            One or more scores exceed the criterion maximum score or are negative. Please fix highlighted cells before saving.
          </div>

          <!-- Marks Grid -->
          <div class="overflow-x-auto max-h-[580px] overflow-y-auto">
            <table class="odoo-table odoo-table-tight">
              <thead class="sticky top-0 z-10">
                <tr>
                  <th class="w-16">Roll</th>
                  <th class="min-w-[170px]">Student</th>
                  <th
                    v-for="crit in sheet.criteria"
                    :key="crit.assessment_criteria"
                    class="w-32 text-center"
                  >
                    <div>{{ crit.assessment_criteria }}</div>
                    <div class="text-3xs font-normal text-gray-400">/ {{ crit.maximum_score }}</div>
                  </th>
                  <th class="w-20 text-center">Total</th>
                  <th class="w-16 text-center">%</th>
                  <th class="w-20 text-center">Grade</th>
                  <th class="w-28 text-center">Status</th>
                  <th class="min-w-[150px]">Remark</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, rIdx) in rows" :key="row.student" class="hover:bg-slate-50/60">
                  <td class="px-4 py-2.5 text-xs font-semibold text-slate-500">{{ row.roll_number }}</td>
                  <td class="px-4 py-2.5">
<div class="flex items-center gap-3">
                    <PersonAvatar :name="row.student_name" />
                    <div class="min-w-0"><div class="text-sm font-medium text-slate-900">{{ row.student_name }}</div>
                    <div class="text-2xs text-slate-400 whitespace-nowrap">{{ row.student }}</div>
                    </div>
                    </div>
                  </td>
                  <td
                    v-for="(crit, cIdx) in sheet.criteria"
                    :key="crit.assessment_criteria"
                    class="px-3 py-2 text-center"
                  >
                    <input
                      :ref="(el) => setInputRef(rIdx, cIdx, el)"
                      v-model="row.scores[crit.assessment_criteria]"
                      type="number"
                      step="0.5"
                      min="0"
                      :max="crit.maximum_score"
                      placeholder="—"
                      @keydown.enter.prevent="focusNextRow(rIdx, cIdx)"
                      class="w-20 rounded-lg border px-2.5 py-1.5 text-center text-sm font-semibold focus:outline-none focus:ring-2"
                      :class="
                        isCellInvalid(row, crit)
                          ? 'border-rose-400 bg-rose-50 text-rose-700 focus:ring-rose-500'
                          : 'border-slate-300 bg-white text-slate-900 focus:border-indigo-500 focus:ring-indigo-500/20'
                      "
                    />
                  </td>
                  <td class="px-3 py-2.5 text-center text-sm font-bold text-slate-900">
                    {{ rowHasScores(row) ? rowTotal(row) : '—' }}
                  </td>
                  <td class="px-3 py-2.5 text-center text-xs font-medium text-slate-600">
                    {{ rowHasScores(row) ? `${rowPct(row)}%` : '—' }}
                  </td>
                  <td class="px-3 py-2.5 text-center">
                    <span
                      v-if="rowHasScores(row)"
                      class="inline-flex items-center rounded-md px-2 py-0.5 text-xs font-bold"
                      :class="gradeBadgeClass(rowGrade(row))"
                    >
                      {{ rowGrade(row) }}
                    </span>
                    <span v-else class="text-xs text-slate-400">—</span>
                  </td>
                  <td class="px-3 py-2.5 text-center">
                    <span
                      class="inline-flex items-center whitespace-nowrap rounded-md px-2 py-0.5 text-2xs font-semibold"
                      :class="statusClass(row.status_label)"
                    >
                      {{ row.status_label }}
                    </span>
                  </td>
                  <td class="px-4 py-2">
                    <input
                      v-model="row.comment"
                      type="text"
                      placeholder="Optional note"
                      class="w-full rounded-lg border border-slate-200 px-2.5 py-1 text-xs text-slate-700 focus:border-indigo-500 focus:outline-none"
                    />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </template>
      </div>
    </div>

    <!-- Publish Confirmation Modal -->
    <div v-if="confirmPublish" class="fixed inset-0 z-50 bg-slate-900/50 modal-scrim flex items-center justify-center p-4">
      <div class="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-slate-200">
        <h3 class="text-base font-bold text-slate-900">Publish Grades?</h3>
        <p class="mt-2 text-sm text-slate-600">
          You are about to publish grades for <strong>{{ $plural(scoredCount, 'student') }}</strong> in
          <strong>{{ sheet?.plan?.assessment_name }}</strong>. Published grades are immediately visible to students on their Grades & Transcript page.
        </p>
        <div class="mt-5 flex justify-end gap-2.5">
          <button
            type="button"
            @click="confirmPublish = false"
            class="rounded-lg border border-slate-200 px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="button"
            :disabled="saving"
            @click="saveScores('publish')"
            class="rounded-lg bg-emerald-600 hover:bg-emerald-700 px-4 py-2 text-xs font-semibold text-white"
          >
            {{ saving ? 'Publishing...' : 'Confirm & Publish' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { plural } from '@/lib/format'
import PersonAvatar from '@/components/PersonAvatar.vue'
import SkeletonRows from '@/components/SkeletonRows.vue'
import { computed, onMounted, ref } from 'vue'
import { portalCall } from '@/lib/api'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'
import OdooStatusBar from '@/components/odoo/OdooStatusBar.vue'

const plans = ref([])
const loadingPlans = ref(true)
const selectedPlanName = ref('')
const sheet = ref(null)
const rows = ref([])
const loadingSheet = ref(false)
const saving = ref(false)
const savingAction = ref('')
const confirmPublish = ref(false)
const error = ref('')
const toast = ref('')
const inputRefs = {}

function setInputRef(rIdx, cIdx, el) {
  if (el) inputRefs[`${rIdx}-${cIdx}`] = el
}

function focusNextRow(rIdx, cIdx) {
  const next = inputRefs[`${rIdx + 1}-${cIdx}`]
  if (next) next.focus()
}

function progressLabel(p) {
  if (!p.total_students) return '0 Students'
  if (p.published_count >= p.total_students) return `${p.published_count}/${p.total_students} Published`
  if (p.draft_count > 0) return `${p.draft_count} Draft · ${p.published_count} Pub`
  return `${p.published_count}/${p.total_students} Graded`
}

function progressBadgeClass(p) {
  if (p.total_students && p.published_count >= p.total_students) return 'bg-emerald-50 text-emerald-700'
  if (p.draft_count > 0) return 'bg-amber-50 text-amber-700'
  return 'bg-slate-100 text-slate-600'
}

function statusClass(label) {
  if (label === 'Published') return 'bg-emerald-50 text-emerald-700'
  if (label === 'Draft') return 'bg-amber-50 text-amber-700'
  return 'bg-slate-100 text-slate-500'
}

function gradeBadgeClass(grade) {
  if (grade === 'A+' || grade === 'A') return 'bg-emerald-100 text-emerald-800'
  if (grade === 'B+' || grade === 'B') return 'bg-indigo-100 text-indigo-800'
  if (grade === 'C' || grade === 'D') return 'bg-amber-100 text-amber-800'
  if (grade === 'F') return 'bg-rose-100 text-rose-800'
  return 'bg-slate-100 text-slate-700'
}

function isCellInvalid(row, crit) {
  const v = row.scores[crit.assessment_criteria]
  if (v === null || v === undefined || v === '') return false
  const num = Number(v)
  return Number.isNaN(num) || num < 0 || num > Number(crit.maximum_score)
}

const hasValidationErrors = computed(() => {
  if (!sheet.value) return false
  return rows.value.some((r) => sheet.value.criteria.some((c) => isCellInvalid(r, c)))
})

function rowHasScores(row) {
  if (!sheet.value) return false
  return sheet.value.criteria.some((c) => {
    const v = row.scores[c.assessment_criteria]
    return v !== null && v !== undefined && v !== ''
  })
}

function rowTotal(row) {
  if (!sheet.value) return 0
  return Number(
    sheet.value.criteria
      .reduce((acc, c) => {
        const v = Number(row.scores[c.assessment_criteria])
        return acc + (Number.isNaN(v) ? 0 : v)
      }, 0)
      .toFixed(1)
  )
}

function rowPct(row) {
  const max = Number(sheet.value?.plan?.maximum_assessment_score || 100)
  if (!max) return 0
  return Number(((rowTotal(row) / max) * 100).toFixed(1))
}

function rowGrade(row) {
  const pct = rowPct(row)
  const intervals = sheet.value?.intervals || []
  for (const iv of intervals) {
    if (pct >= Number(iv.threshold)) return iv.grade_code
  }
  return intervals.length ? intervals[intervals.length - 1].grade_code : '—'
}

const scoredCount = computed(() => rows.value.filter((r) => rowHasScores(r)).length)

async function loadPlans() {
  loadingPlans.value = true
  error.value = ''
  try {
    plans.value = await portalCall('get_gradebook_plans')
    if (plans.value.length && !selectedPlanName.value) {
      await selectPlan(plans.value[0].name)
    }
  } catch (err) {
    error.value = err.message || 'Failed to load assessment plans'
  } finally {
    loadingPlans.value = false
  }
}

async function selectPlan(planName) {
  selectedPlanName.value = planName
  loadingSheet.value = true
  error.value = ''
  try {
    const data = await portalCall('get_gradebook_sheet', { assessment_plan: planName })
    sheet.value = data
    rows.value = (data.students || []).map((s) => ({
      ...s,
      scores: { ...s.scores },
    }))
  } catch (err) {
    error.value = err.message || 'Failed to load gradebook sheet'
  } finally {
    loadingSheet.value = false
  }
}

async function saveScores(action) {
  saving.value = true
  savingAction.value = action
  error.value = ''
  toast.value = ''
  try {
    const payloadRows = rows.value
      .filter((r) => rowHasScores(r))
      .map((r) => ({
        student: r.student,
        scores: r.scores,
        comment: r.comment,
      }))
    const res = await portalCall('save_gradebook_scores', {
      assessment_plan: selectedPlanName.value,
      rows: payloadRows,
      action,
    })
    confirmPublish.value = false
    toast.value =
      action === 'publish'
        ? `Published ${plural(res.published, 'student grade')}.`
        : `Saved draft grades (${res.created} created, ${res.updated} updated, ${res.amended} amended).`
    await selectPlan(selectedPlanName.value)
    plans.value = await portalCall('get_gradebook_plans')
  } catch (err) {
    error.value = err.message || 'Failed to save grades'
  } finally {
    saving.value = false
    savingAction.value = ''
  }
}

onMounted(loadPlans)
</script>
