<template>
  <div class="max-w-4xl mx-auto flex flex-col gap-5 print:max-w-none print:m-0">
    <!-- Top Header (hidden on print) -->
    <div class="print:hidden odoo-card px-5 py-4 flex flex-wrap items-center justify-between gap-3">
      <div>
        <div class="text-xs font-medium text-[#714B67]">Examinations · Student Portal</div>
        <h2 class="text-xl font-bold text-gray-900 mt-0.5">Exam Hall Ticket</h2>
      </div>
      <div class="flex items-center gap-2">
        <button
          v-if="payload?.can_download"
          type="button"
          @click="triggerPrint"
          class="odoo-btn-primary !bg-[#017E84] hover:!bg-[#01666B] !border-[#017E84]"
        >
          <Printer class="h-4 w-4" />
          Download / Print PDF
        </button>
      </div>
    </div>

    <div v-if="error" class="print:hidden rounded-lg bg-rose-50 border border-rose-200 px-4 py-3 text-xs font-medium text-rose-700">
      {{ error }}
    </div>

    <div v-if="loading" class="odoo-card p-10 text-center text-sm text-gray-500">
      Checking your hall ticket status...
    </div>

    <!-- STATE 1: Not Released -->
    <div
      v-else-if="payload && payload.status === 'not_released'"
      class="odoo-card p-10 text-center flex flex-col items-center gap-3"
    >
      <div class="h-14 w-14 rounded-2xl bg-amber-50 border border-amber-200 flex items-center justify-center text-amber-600">
        <Clock class="h-7 w-7" />
      </div>
      <h3 class="text-base font-bold text-gray-900">Hall Ticket Not Released Yet</h3>
      <p class="text-xs text-gray-600 max-w-md">
        {{ payload.message }} Please check back after the Examination Cell releases hall tickets for your class ({{ payload.ticket?.program }}).
      </p>
    </div>

    <!-- STATE 2: Released, Blocked by Unpaid Fees or Low Attendance -->
    <div
      v-else-if="payload && (payload.status === 'fee_pending' || payload.status === 'attendance_low')"
      class="odoo-card p-10 text-center flex flex-col items-center gap-3 border-t-4 border-t-rose-500"
    >
      <div class="h-14 w-14 rounded-2xl bg-rose-50 border border-rose-200 flex items-center justify-center text-rose-600">
        <Lock class="h-7 w-7" />
      </div>
      <h3 class="text-base font-bold text-gray-900">
        {{
          payload.status === 'attendance_low'
            ? 'Minimum Attendance Required for Hall Ticket'
            : payload.blocked_reason === 'both'
            ? 'Fees & Attendance Clearance Required'
            : 'Fees Payment Required to Download Hall Ticket'
        }}
      </h3>
      <p class="text-xs text-gray-600 max-w-md">
        {{ payload.message }}
        <template v-if="payload.status === 'fee_pending'">
          Outstanding balance:
          <strong class="text-rose-600">₹{{ Number(payload.fee?.outstanding_amount || 0).toLocaleString('en-IN') }}</strong>.
        </template>
      </p>
      <div class="flex flex-wrap items-center justify-center gap-2 mt-2">
        <router-link v-if="payload.status === 'fee_pending'" to="/student/fees" class="odoo-btn-primary">
          <Banknote class="h-4 w-4" />
          Go to Fees &amp; Pay Now
        </router-link>
        <router-link v-if="payload.status === 'attendance_low' || payload.blocked_reason === 'both'" to="/student/attendance" class="odoo-btn-secondary">
          View Attendance
        </router-link>
      </div>
    </div>

    <!-- STATE 3: Ready to Download / Printable Hall Ticket -->
    <div
      v-else-if="payload && payload.can_download && ticket"
      class="bg-white border-2 border-[#1f2937] rounded-xl shadow-md overflow-hidden print:shadow-none print:rounded-none"
    >
      <!-- University Header -->
      <div class="bg-[#714B67] text-white px-6 py-5 flex flex-wrap items-center justify-between gap-4 print:bg-[#714B67]">
        <div class="flex items-center gap-3">
          <div class="h-11 w-11 rounded-xl bg-white/15 border border-white/25 flex items-center justify-center">
            <GraduationCap class="h-6 w-6 text-white" />
          </div>
          <div>
            <h1 class="text-lg font-bold tracking-wide uppercase">{{ ticket.institution_name }}</h1>
            <p class="text-xs text-white/85">{{ ticket.exam_title }} · {{ ticket.academic_year }}</p>
          </div>
        </div>
        <div class="text-right">
          <div class="text-[10px] uppercase tracking-widest text-white/75">Hall Ticket / Admit Card</div>
          <div class="text-base font-mono font-bold">{{ ticket.hall_ticket_no }}</div>
        </div>
      </div>

      <!-- Session & Timing Strip -->
      <div class="bg-[#E6F4F5] border-b border-[#BCE3E5] px-6 py-3 flex flex-wrap items-center justify-between gap-2 text-xs">
        <div class="flex items-center gap-2 font-bold text-[#017E84]">
          <Clock class="h-4 w-4" />
          <span>{{ ticket.session_label }} Session · {{ ticket.time_display }}</span>
        </div>
        <div class="text-gray-700 font-medium">
          Venue: <strong>{{ ticket.venue }}</strong>
        </div>
      </div>

      <!-- Student Details -->
      <div class="p-6 flex flex-wrap items-start justify-between gap-6 border-b border-gray-200">
        <div class="grid grid-cols-2 sm:grid-cols-3 gap-x-8 gap-y-4 text-xs flex-1 min-w-[260px]">
          <div>
            <div class="text-[10px] font-semibold uppercase text-gray-400">Student Name</div>
            <div class="text-sm font-bold text-gray-900 mt-0.5">{{ ticket.student_name }}</div>
          </div>
          <div>
            <div class="text-[10px] font-semibold uppercase text-gray-400">Student ID</div>
            <div class="font-mono font-bold text-[#714B67] mt-0.5">{{ ticket.student_id }}</div>
          </div>
          <div>
            <div class="text-[10px] font-semibold uppercase text-gray-400">Roll Number</div>
            <div class="font-bold text-gray-900 mt-0.5">{{ ticket.roll_number }}</div>
          </div>
          <div>
            <div class="text-[10px] font-semibold uppercase text-gray-400">Program / Class</div>
            <div class="font-bold text-gray-900 mt-0.5">{{ ticket.program }}</div>
          </div>
          <div>
            <div class="text-[10px] font-semibold uppercase text-gray-400">Section</div>
            <div class="font-bold text-gray-900 mt-0.5">{{ ticket.section || '—' }}</div>
          </div>
          <div>
            <div class="text-[10px] font-semibold uppercase text-gray-400">Fee Clearance</div>
            <div class="mt-0.5">
              <span class="odoo-pill odoo-pill-success">{{ ticket.fee_status }}</span>
            </div>
          </div>
        </div>

        <!-- Photo -->
        <div class="shrink-0">
          <img
            v-if="ticket.image && !imgError"
            :src="resolveFileUrl(ticket.image)"
            :alt="ticket.student_name"
            @error="imgError = true"
            class="h-24 w-24 rounded-xl object-cover border-2 border-[#714B67]/30 bg-gray-100"
          />
          <div
            v-else
            class="h-24 w-24 rounded-xl bg-[#714B67] text-white flex items-center justify-center text-2xl font-bold border-2 border-[#714B67]/30"
          >
            {{ initials }}
          </div>
        </div>
      </div>

      <!-- Exam Schedule Table -->
      <div class="p-6 border-b border-gray-200">
        <h3 class="text-xs font-bold uppercase tracking-wider text-gray-600 mb-3">Examination Schedule</h3>
        <table class="w-full border-collapse text-xs">
          <thead>
            <tr class="bg-gray-50 text-left">
              <th class="border border-gray-200 px-3 py-2 font-semibold text-gray-700 w-10">#</th>
              <th class="border border-gray-200 px-3 py-2 font-semibold text-gray-700">Subject / Course</th>
              <th class="border border-gray-200 px-3 py-2 font-semibold text-gray-700 w-32">Date</th>
              <th class="border border-gray-200 px-3 py-2 font-semibold text-gray-700 w-44">Time Slot</th>
              <th class="border border-gray-200 px-3 py-2 font-semibold text-gray-700 w-32">Room</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="!ticket.exam_schedule?.length">
              <td colspan="5" class="border border-gray-200 px-3 py-4 text-center text-gray-500">Schedule will be announced soon.</td>
            </tr>
            <tr v-for="(row, idx) in ticket.exam_schedule" :key="idx">
              <td class="border border-gray-200 px-3 py-2 text-gray-500">{{ idx + 1 }}</td>
              <td class="border border-gray-200 px-3 py-2 font-semibold text-gray-900">{{ row.course }}</td>
              <td class="border border-gray-200 px-3 py-2 tabular-nums text-gray-700">{{ row.date || 'TBA' }}</td>
              <td class="border border-gray-200 px-3 py-2 tabular-nums font-medium text-[#017E84]">{{ row.time_slot || ticket.time_display }}</td>
              <td class="border border-gray-200 px-3 py-2 text-gray-700">{{ row.room || 'TBA' }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Instructions -->
      <div class="px-6 py-4 bg-gray-50/70 border-b border-gray-200">
        <h3 class="text-xs font-bold uppercase tracking-wider text-gray-600 mb-2">Important Instructions</h3>
        <ul class="list-disc pl-5 space-y-1 text-xs text-gray-700">
          <li v-for="(line, i) in ticket.instructions" :key="i">{{ line }}</li>
        </ul>
      </div>

      <!-- Signature Lines + Verification QR -->
      <div class="px-6 pt-8 pb-6 flex flex-wrap items-end justify-between gap-6">
        <div class="grid grid-cols-3 gap-6 text-center text-[11px] font-semibold text-gray-600 flex-1 min-w-[260px] pt-8">
          <div class="border-t border-gray-400 pt-2">Candidate Signature</div>
          <div class="border-t border-gray-400 pt-2">Invigilator Signature</div>
          <div class="border-t border-gray-400 pt-2">Controller of Examinations</div>
        </div>
        <div class="flex flex-col items-center gap-1 shrink-0 border border-gray-200 rounded-lg p-2 bg-white">
          <svg class="h-16 w-16" viewBox="0 0 11 11" shape-rendering="crispEdges">
            <rect width="11" height="11" fill="#ffffff" />
            <rect
              v-for="(cell, idx) in qrCells"
              :key="idx"
              :x="cell.x"
              :y="cell.y"
              width="1"
              height="1"
              fill="#111827"
            />
          </svg>
          <span class="text-[9px] font-mono font-bold tracking-wider text-gray-700">{{ ticket.verify_code }}</span>
          <span class="text-[8px] uppercase tracking-widest text-gray-400">Verify Code</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { Banknote, Clock, GraduationCap, Lock, Printer } from 'lucide-vue-next'
import { portalCall, resolveFileUrl } from '@/lib/api'

const payload = ref(null)
const loading = ref(true)
const error = ref('')
const imgError = ref(false)

const ticket = computed(() => payload.value?.ticket || null)

const qrCells = computed(() => {
  const code = ticket.value?.verify_code || ticket.value?.hall_ticket_no || 'EDU000'
  const cells = []
  // 3 finder corners (3x3 frames)
  const corners = [
    [0, 0],
    [8, 0],
    [0, 8],
  ]
  for (const [cx, cy] of corners) {
    for (let dx = 0; dx < 3; dx++) {
      for (let dy = 0; dy < 3; dy++) {
        cells.push({ x: cx + dx, y: cy + dy })
      }
    }
  }
  // Deterministic data modules from verify_code
  let seed = 0
  for (let i = 0; i < code.length; i++) {
    seed = (seed * 31 + code.charCodeAt(i)) >>> 0
  }
  for (let y = 0; y < 11; y++) {
    for (let x = 0; x < 11; x++) {
      const inCorner =
        (x < 4 && y < 4) || (x > 6 && y < 4) || (x < 4 && y > 6)
      if (inCorner) continue
      seed = (seed * 1664525 + 1013904223) >>> 0
      if ((seed & 1) === 1) {
        cells.push({ x, y })
      }
    }
  }
  return cells
})

const initials = computed(() => {
  const name = ticket.value?.student_name || 'S'
  return name
    .split(' ')
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')
})

function triggerPrint() {
  window.print()
}

onMounted(async () => {
  loading.value = true
  error.value = ''
  try {
    payload.value = await portalCall('get_student_hall_ticket')
  } catch (err) {
    error.value = err.message || 'Unable to load hall ticket'
  } finally {
    loading.value = false
  }
})
</script>
