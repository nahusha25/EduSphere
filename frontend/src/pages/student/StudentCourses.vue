<template>
  <div class="space-y-4">
    <OdooControlPanel
      title="My Courses"
      breadcrumb="Academics"
      :subtitle="subtitle"
      :record-count="`${$plural(courses.length, 'course')}`"
    />

    <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
      {{ error }}
    </div>

    <SkeletonRows v-if="loading" />

    <div v-else-if="!courses.length && !error" class="odoo-card p-10 text-center text-sm text-gray-500">
      You are not enrolled in any courses yet.
    </div>

    <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <div
        v-for="c in courses"
        :key="c.course"
        class="odoo-card p-4 flex flex-col gap-3"
      >
        <div class="flex items-start justify-between gap-3">
          <div class="min-w-0">
            <h3 class="text-sm font-bold text-gray-900">{{ c.course_name }}</h3>
            <p class="text-xs text-gray-500 mt-0.5">
              {{ c.instructors.length ? c.instructors.join(', ') : 'Faculty not assigned yet' }}
            </p>
          </div>
          <span class="odoo-pill shrink-0" :class="c.required ? 'odoo-pill-plum' : 'odoo-pill-info'">
            {{ c.required ? 'Core' : 'Elective' }}
          </span>
        </div>

        <p v-if="c.description" class="text-xs text-gray-600">{{ c.description }}</p>

        <div class="rounded-md border border-line-soft bg-panel px-3 py-2 text-xs space-y-1">
          <div class="flex items-center justify-between gap-3">
            <span class="text-gray-500">Next class</span>
            <span class="font-semibold text-gray-800 text-right tabular-nums">
              <template v-if="c.next_class">
                {{ formatDate(c.next_class.date) }}, {{ c.next_class.from_time }}–{{ c.next_class.to_time }} · {{ c.next_class.room_name }}
              </template>
              <template v-else>None scheduled</template>
            </span>
          </div>
          <div v-if="c.attendance_pct !== null" class="flex items-center justify-between gap-3">
            <span class="text-gray-500">Attendance</span>
            <span class="font-semibold tabular-nums" :class="c.attendance_pct < 75 ? 'text-rose-600' : 'text-emerald-700'">
              {{ c.attendance_pct }}% ({{ c.present }}/{{ c.total_classes }})
            </span>
          </div>
        </div>

        <div>
          <div class="text-2xs font-semibold text-gray-500 mb-1.5">Syllabus</div>
          <ol v-if="c.topics.length" class="space-y-1.5 text-xs text-gray-700 list-decimal list-inside">
            <li v-for="t in c.topics" :key="t.name">
              <span class="font-medium text-gray-900">{{ t.topic_name }}</span>
              <span v-if="t.description" class="block pl-4 text-gray-500">{{ t.description }}</span>
            </li>
          </ol>
          <p v-else class="text-xs text-gray-400">Syllabus not published yet.</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import SkeletonRows from '@/components/SkeletonRows.vue'
import { computed, onMounted, ref } from 'vue'
import { portalCall } from '@/lib/api'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const data = ref({})
const loading = ref(true)
const error = ref('')

const courses = computed(() => data.value.courses || [])
const subtitle = computed(
  () =>
    [data.value.program, data.value.academic_term || data.value.academic_year].filter(Boolean).join(' · ') ||
    'Enrolled courses, faculty and syllabus'
)

function formatDate(dateStr) {
  const [y, m, d] = dateStr.split('-').map(Number)
  return new Date(y, m - 1, d).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })
}

onMounted(async () => {
  try {
    data.value = await portalCall('get_student_courses')
  } catch (err) {
    error.value = err.message || 'Failed to load courses'
  } finally {
    loading.value = false
  }
})
</script>
