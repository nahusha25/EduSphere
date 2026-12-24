<template>
  <div class="space-y-3.5">
    <!-- Odoo Calendar Toolbar -->
    <div class="odoo-card px-4 py-2.5 flex flex-wrap items-center justify-between gap-3">
      <div class="flex items-center gap-1.5">
        <button
          type="button"
          @click="$emit('prev-week')"
          class="odoo-btn-secondary !p-1.5"
          title="Previous Week"
        >
          <ChevronLeft class="h-4 w-4" />
        </button>
        <button
          type="button"
          @click="$emit('today')"
          class="odoo-btn-secondary !py-1 !px-3"
        >
          Today
        </button>
        <button
          type="button"
          @click="$emit('next-week')"
          class="odoo-btn-secondary !p-1.5"
          title="Next Week"
        >
          <ChevronRight class="h-4 w-4" />
        </button>
        <span class="ml-2 font-display text-lg font-bold text-gray-900 tabular-nums">{{ weekRangeLabel }}</span>
      </div>

      <div class="flex items-center gap-3">
        <!-- Legend -->
        <div class="hidden md:flex items-center gap-3 text-2xs font-medium text-gray-600">
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2.5 w-2.5 rounded-sm bg-brand" />Lecture
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2.5 w-2.5 rounded-sm bg-tide" />Lab
          </span>
          <span class="inline-flex items-center gap-1.5">
            <span class="h-2.5 w-2.5 rounded-sm bg-rose-600" />Exam
          </span>
        </div>

        <!-- View Mode Switcher -->
        <div class="inline-flex rounded-md border border-line bg-panel p-0.5">
          <button
            type="button"
            @click="viewMode = 'week'"
            class="rounded px-2.5 py-1 text-xs font-medium transition"
            :class="viewMode === 'week' ? 'bg-white text-brand font-semibold shadow-xs border border-line' : 'text-gray-600 hover:text-gray-900'"
          >
            Week
          </button>
          <button
            type="button"
            @click="viewMode = 'day'"
            class="rounded px-2.5 py-1 text-xs font-medium transition"
            :class="viewMode === 'day' ? 'bg-white text-brand font-semibold shadow-xs border border-line' : 'text-gray-600 hover:text-gray-900'"
          >
            Day
          </button>
        </div>
      </div>
    </div>

    <div v-if="loading" class="odoo-card p-12 text-center text-xs text-gray-500">
      Loading timetable...
    </div>

    <!-- WEEKLY GRID VIEW -->
    <div v-else-if="viewMode === 'week'" class="odoo-card overflow-x-auto">
      <table class="w-full min-w-[820px] border-collapse">
        <thead>
          <tr class="border-b border-line bg-panel">
            <th class="w-32 py-2.5 px-3 text-left text-2xs font-semibold text-gray-500 border-r border-line">
              Period
            </th>
            <th
              v-for="day in weekDays"
              :key="day.date"
              class="py-2.5 px-3 text-left border-r border-line-soft last:border-r-0"
              :class="day.isToday ? 'bg-brand-soft' : ''"
            >
              <div class="flex items-center justify-between">
                <span class="text-xs font-bold text-gray-900">{{ day.shortName }}</span>
                <span
                  class="text-2xs font-medium px-1.5 py-0.5 rounded tabular-nums"
                  :class="day.isToday ? 'bg-brand text-white' : 'text-gray-500'"
                >
                  {{ day.label }}
                </span>
              </div>
            </th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line">
          <tr v-for="slot in periodRows" :key="slot.key" class="align-top">
            <td class="p-3 border-r border-line bg-panel">
              <div class="text-xs font-bold text-gray-800">{{ slot.label }}</div>
              <div class="text-2xs  text-gray-500 mt-0.5 tabular-nums">{{ slot.from_time }}–{{ slot.to_time }}</div>
            </td>
            <td
              v-for="day in weekDays"
              :key="day.date"
              class="p-2 border-r border-line-soft last:border-r-0 min-h-[92px]"
              :class="[
                day.isToday ? 'bg-brand-soft/35' : '',
                canManage ? 'hover:bg-gray-50 cursor-pointer' : '',
              ]"
              @click="canManage && $emit('create-slot', { date: day.date, from_time: slot.from_time, to_time: slot.to_time })"
            >
              <div class="space-y-1.5">
                <!-- Exams in this slot -->
                <div
                  v-for="ex in itemsForCell(day.date, slot, 'exam')"
                  :key="ex.name"
                  @click.stop
                  class="rounded-lg bg-rose-50 p-2.5 text-xs space-y-1"
                >
                  <div class="flex items-center justify-between gap-1">
                    <span class="rounded bg-rose-600 px-1.5 py-0.5 text-3xs font-bold uppercase text-white">EXAM</span>
                    <span class="text-3xs font-semibold text-rose-700">{{ ex.student_group }}</span>
                  </div>
                  <div class="font-bold text-gray-900 leading-snug">{{ ex.assessment_name }}</div>
                  <div class="text-2xs text-gray-600 truncate">{{ ex.course_name }}</div>
                </div>

                <!-- Classes in this slot -->
                <div
                  v-for="item in itemsForCell(day.date, slot, 'class')"
                  :key="item.name"
                  @click.stop="canManage && $emit('edit-slot', item)"
                  class="rounded-lg p-2.5 text-xs space-y-1 transition"
                  :class="[
                    item.is_lab ? 'bg-tide-soft' : 'bg-brand-soft',
                    canManage ? 'hover:shadow-md cursor-pointer' : '',
                    phase(item) === 'now' ? 'ring-2 ring-gold' : phase(item) === 'done' ? 'opacity-70' : '',
                  ]"
                >
                  <div class="flex items-center justify-between gap-1">
                    <span class="text-3xs font-bold text-gray-500">{{ courseCode(item.course_name) }}</span>
                    <span
                      v-if="item.is_lab"
                      class="rounded bg-tide px-1.5 py-0.5 text-3xs font-bold uppercase text-white"
                    >
                      LAB
                    </span>
                    <span
                      v-else-if="role !== 'student'"
                      class="text-3xs font-semibold text-brand"
                    >
                      {{ item.student_group }}
                    </span>
                  </div>
                  <span v-if="phase(item) === 'now'" class="inline-flex items-center gap-1.5 rounded bg-gold px-1.5 py-0.5 text-3xs font-bold text-navy">
                    Now, {{ duration(toMinutes(item.to_time) - now) }} left
                  </span>
                  <div class="font-semibold text-gray-900 leading-snug line-clamp-2">
                    {{ courseTitle(item.course_name) }}
                  </div>
                  <div class="flex items-center justify-between text-2xs text-gray-500 pt-0.5">
                    <span class="truncate">{{ role === 'teacher' ? item.student_group : item.instructor_name }}</span>
                    <span class="font-semibold text-gray-700 shrink-0 ml-1">{{ item.room_name }}</span>
                  </div>
                  <div v-if="role === 'student' && item.attendance_status" class="pt-0.5">
                    <span
                      class="inline-block rounded px-1.5 py-0.5 text-3xs font-semibold"
                      :class="attendanceBadgeClass(item.attendance_status)"
                    >
                      {{ item.attendance_status }}
                    </span>
                  </div>
                  <button
                    v-if="role === 'teacher'"
                    type="button"
                    @click.stop="$emit('mark-attendance', item)"
                    class="w-full mt-1 rounded py-1 text-2xs font-semibold transition"
                    :class="
                      item.attendance_marked
                        ? 'bg-emerald-50 text-emerald-700 border border-emerald-200 hover:bg-emerald-100'
                        : 'bg-brand hover:bg-brand-hover text-white'
                    "
                  >
                    {{ item.attendance_marked ? '✓ Marked' : 'Mark Attendance' }}
                  </button>
                </div>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- DAY VIEW -->
    <div v-else class="space-y-3.5">
      <div class="flex flex-wrap gap-1.5">
        <button
          v-for="day in weekDays"
          :key="day.date"
          type="button"
          @click="selectedDay = day.date"
          class="rounded-md px-3 py-1.5 text-xs font-semibold border transition"
          :class="
            selectedDay === day.date
              ? 'bg-brand text-white border-brand'
              : 'bg-white text-gray-700 border-line hover:bg-gray-50'
          "
        >
          {{ day.shortName }} · {{ day.label }}
        </button>
      </div>

      <div class="odoo-card p-4 space-y-2.5">
        <div v-if="!dayItems.length" class="py-10 text-center text-xs text-gray-500">
          No classes or exams scheduled for this day.
        </div>
        <div
          v-for="item in dayItems"
          :key="item.name"
          @click="item.entry_type === 'class' && canManage && $emit('edit-slot', item)"
          class="rounded-xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
          :class="[
            item.entry_type === 'exam'
              ? 'bg-rose-50'
              : item.is_lab
                ? 'bg-tide-soft'
                : 'bg-brand-soft',
            item.entry_type === 'class' && canManage ? 'cursor-pointer hover:shadow-md' : '',
          ]"
        >
          <div class="space-y-1">
            <div class="flex items-center gap-2">
              <span class=" text-xs font-bold text-gray-700 tabular-nums">{{ item.from_time }}–{{ item.to_time }}</span>
              <span v-if="item.entry_type === 'exam'" class="rounded bg-rose-600 px-1.5 py-0.5 text-3xs font-bold text-white">EXAM</span>
              <span v-else-if="item.is_lab" class="rounded bg-tide px-1.5 py-0.5 text-3xs font-bold text-white">LAB</span>
              <span class="odoo-pill odoo-pill-neutral !py-0 !text-3xs">{{ item.student_group }}</span>
            </div>
            <div class="text-sm font-bold text-gray-900">
              {{ item.entry_type === 'exam' ? item.assessment_name : item.course_name }}
            </div>
            <div class="text-xs text-gray-500">
              <span v-if="item.entry_type === 'class'">{{ item.instructor_name }} · Room {{ item.room_name }}</span>
              <span v-else>{{ item.course_name }}</span>
            </div>
          </div>
          <div v-if="role === 'teacher' && item.entry_type === 'class'">
            <button
              type="button"
              @click.stop="$emit('mark-attendance', item)"
              :class="
                item.attendance_marked
                  ? 'rounded-md border border-emerald-200 bg-emerald-50 hover:bg-emerald-100 px-3 py-1.5 text-xs font-semibold text-emerald-700 transition'
                  : 'odoo-btn-primary'
              "
            >
              {{ item.attendance_marked ? '✓ Marked' : 'Mark Attendance' }}
            </button>
          </div>
          <div v-else-if="role === 'student' && item.entry_type === 'class' && item.attendance_status">
            <span
              class="inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold"
              :class="attendanceBadgeClass(item.attendance_status)"
            >
              {{ item.attendance_status }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { localDateStr } from '@/lib/dates'
import { duration, toMinutes, useMinutesNow } from '@/lib/clock'

const props = defineProps({
  role: { type: String, required: true },
  schedules: { type: Array, default: () => [] },
  exams: { type: Array, default: () => [] },
  weekStart: { type: String, required: true },
  loading: { type: Boolean, default: false },
})

defineEmits(['prev-week', 'today', 'next-week', 'mark-attendance', 'create-slot', 'edit-slot'])

const now = useMinutesNow()
/** Where a class stands right now; only the days up to today are marked. */
function phase(item) {
  if (item.schedule_date !== todayStr) return item.schedule_date < todayStr ? 'done' : 'later'
  if (toMinutes(item.to_time) <= now.value) return 'done'
  return toMinutes(item.from_time) <= now.value ? 'now' : 'later'
}

const canManage = computed(() => props.role === 'admin' || props.role === 'teacher')
const viewMode = ref('week')

function attendanceBadgeClass(status) {
  if (status === 'Present') return 'bg-emerald-50 text-emerald-700 border border-emerald-200'
  if (status === 'Absent') return 'bg-rose-50 text-rose-700 border border-rose-200'
  return 'bg-amber-50 text-amber-700 border border-amber-200'
}
const todayStr = localDateStr()

function defaultDay(weekStart) {
  return todayStr >= weekStart && todayStr <= addDaysStr(weekStart, 6) ? todayStr : weekStart
}

const selectedDay = ref(defaultDay(props.weekStart))

watch(
  () => props.weekStart,
  (val) => {
    selectedDay.value = defaultDay(val)
  }
)

const STANDARD_PERIODS = [
  { key: '09:00-10:00', label: 'Period 1', from_time: '09:00', to_time: '10:00' },
  { key: '10:15-11:15', label: 'Period 2', from_time: '10:15', to_time: '11:15' },
  { key: '11:30-12:30', label: 'Period 3', from_time: '11:30', to_time: '12:30' },
  { key: '13:30-14:30', label: 'Period 4', from_time: '13:30', to_time: '14:30' },
]

function addDaysStr(dateStr, offset) {
  const [y, m, d] = dateStr.split('-').map(Number)
  const dt = new Date(Date.UTC(y, m - 1, d + offset))
  return dt.toISOString().slice(0, 10)
}

function formatShortDate(dateStr) {
  const [y, m, d] = dateStr.split('-').map(Number)
  const dt = new Date(Date.UTC(y, m - 1, d))
  return dt.toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' })
}

const weekDays = computed(() => {
  const names = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
  const lastDate = [...props.schedules, ...props.exams].reduce(
    (max, it) => (it.schedule_date > max ? it.schedule_date : max),
    ''
  )
  // The weekend is only shown when something is scheduled on it
  const visible = names.filter((_, idx) => idx < 5 || addDaysStr(props.weekStart, idx) <= lastDate)
  return visible.map((shortName, idx) => {
    const date = addDaysStr(props.weekStart, idx)
    return {
      shortName,
      date,
      label: formatShortDate(date),
      isToday: date === todayStr,
    }
  })
})

const weekRangeLabel = computed(() => {
  if (!props.weekStart) return ''
  return `${formatShortDate(props.weekStart)} – ${weekDays.value.at(-1).label}`
})

const periodRows = computed(() => {
  const map = new Map()
  for (const p of STANDARD_PERIODS) {
    map.set(p.key, p)
  }
  const allItems = [...props.schedules, ...props.exams]
  for (const item of allItems) {
    const k = `${item.from_time}-${item.to_time}`
    if (!map.has(k)) {
      map.set(k, {
        key: k,
        label: 'Other time',
        from_time: item.from_time,
        to_time: item.to_time,
      })
    }
  }
  return Array.from(map.values()).sort((a, b) => a.from_time.localeCompare(b.from_time))
})

function itemsForCell(date, slot, type) {
  const list = type === 'exam' ? props.exams : props.schedules
  return list.filter(
    (it) =>
      it.schedule_date === date &&
      it.from_time === slot.from_time &&
      it.to_time === slot.to_time
  )
}

const dayItems = computed(() => {
  return [...props.exams, ...props.schedules]
    .filter((it) => it.schedule_date === selectedDay.value)
    .sort((a, b) => a.from_time.localeCompare(b.from_time))
})

function courseCode(fullName) {
  const parts = (fullName || '').split(' ')
  return parts[0] || ''
}

function courseTitle(fullName) {
  const idx = (fullName || '').indexOf(' ')
  return idx > 0 ? fullName.slice(idx + 1) : fullName
}
</script>
