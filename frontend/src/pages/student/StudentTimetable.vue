<template>
  <div class="space-y-4">
    <OdooControlPanel
      title="Class & Exam Timetable"
      breadcrumb="Schedule"
      :subtitle="`Section ${auth.user?.section || 'Unassigned'} · ${auth.user?.program || ''}`"
      :record-count="`${$plural(schedules.length + exams.length, 'session')}`"
    />

    <div v-if="error" class="rounded-xl bg-rose-50 border border-rose-200 px-4 py-3 text-sm text-rose-700">
      {{ error }}
    </div>

    <TimetableCalendar
      role="student"
      :schedules="schedules"
      :exams="exams"
      :week-start="weekStart"
      :loading="loading"
      @prev-week="shiftWeek(-7)"
      @today="goToday"
      @next-week="shiftWeek(7)"
    />
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { portalCall } from '@/lib/api'
import TimetableCalendar from '@/components/TimetableCalendar.vue'
import OdooControlPanel from '@/components/odoo/OdooControlPanel.vue'

const auth = useAuthStore()
const loading = ref(true)
const error = ref('')
const schedules = ref([])
const exams = ref([])
const weekStart = ref(getMondayStr(new Date()))

function getMondayStr(dt) {
  const d = new Date(Date.UTC(dt.getFullYear(), dt.getMonth(), dt.getDate()))
  const day = d.getUTCDay()
  const diff = day === 0 ? -6 : 1 - day
  d.setUTCDate(d.getUTCDate() + diff)
  return d.toISOString().slice(0, 10)
}

function addDays(dateStr, offset) {
  const [y, m, d] = dateStr.split('-').map(Number)
  const dt = new Date(Date.UTC(y, m - 1, d + offset))
  return dt.toISOString().slice(0, 10)
}

async function load() {
  loading.value = true
  try {
    const res = await portalCall('get_timetable', { week_start: weekStart.value })
    weekStart.value = res.week_start || weekStart.value
    schedules.value = res.schedules || []
    exams.value = res.exams || []
    error.value = ''
  } catch (err) {
    error.value = err.message || 'Failed to load timetable'
  } finally {
    loading.value = false
  }
}

function shiftWeek(days) {
  weekStart.value = addDays(weekStart.value, days)
  load()
}

function goToday() {
  weekStart.value = getMondayStr(new Date())
  load()
}

function handleVisibilityChange() {
  if (document.visibilityState === 'visible') {
    load()
  }
}

onMounted(() => {
  load()
  document.addEventListener('visibilitychange', handleVisibilityChange)
})

onUnmounted(() => {
  document.removeEventListener('visibilitychange', handleVisibilityChange)
})
</script>
