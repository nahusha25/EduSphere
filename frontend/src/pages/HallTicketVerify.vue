<template>
  <div class="min-h-screen bg-[#F4F5F7] px-4 py-8 flex items-start sm:items-center justify-center">
    <div class="w-full max-w-lg odoo-card overflow-hidden">
      <!-- Brand Header -->
      <div class="bg-[#714B67] text-white px-5 py-4 flex items-center gap-3">
        <div class="h-10 w-10 rounded-xl bg-white/15 border border-white/25 flex items-center justify-center shrink-0">
          <GraduationCap class="h-5 w-5 text-white" />
        </div>
        <div>
          <div class="text-[10px] uppercase tracking-widest text-white/75">Public Verification</div>
          <h1 class="text-base font-bold leading-tight">Hall Ticket Verification</h1>
        </div>
      </div>

      <!-- Loading -->
      <div v-if="state === 'loading'" class="p-8 text-center flex flex-col items-center gap-3">
        <div class="h-10 w-10 rounded-full border-2 border-[#714B67]/20 border-t-[#714B67] animate-spin"></div>
        <div class="text-sm font-semibold text-gray-800">Verifying hall ticket...</div>
        <p class="text-xs text-gray-500">Checking signature and current eligibility.</p>
      </div>

      <!-- Valid -->
      <div v-else-if="state === 'valid' && result" class="p-5 sm:p-6 flex flex-col gap-5">
        <div class="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-3.5 flex items-start gap-3">
          <div class="h-9 w-9 rounded-full bg-emerald-100 text-emerald-700 flex items-center justify-center shrink-0">
            <CheckCircle2 class="h-5 w-5" />
          </div>
          <div>
            <div class="text-sm font-bold text-emerald-800">Valid Hall Ticket</div>
            <div class="text-xs text-emerald-700 mt-0.5">
              This hall ticket is authentic and currently eligible for examination entry.
            </div>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <div>
            <div class="text-[10px] font-semibold uppercase tracking-wide text-gray-400">Student Name</div>
            <div class="text-sm font-bold text-gray-900 mt-0.5">{{ result.student_name }}</div>
          </div>
          <div>
            <div class="text-[10px] font-semibold uppercase tracking-wide text-gray-400">Hall Ticket No.</div>
            <div class="font-mono text-sm font-bold text-[#714B67] mt-0.5">{{ result.hall_ticket_no }}</div>
          </div>
          <div>
            <div class="text-[10px] font-semibold uppercase tracking-wide text-gray-400">Program</div>
            <div class="font-semibold text-gray-900 mt-0.5">{{ result.program }}</div>
          </div>
          <div>
            <div class="text-[10px] font-semibold uppercase tracking-wide text-gray-400">Examination</div>
            <div class="font-semibold text-gray-900 mt-0.5">{{ result.exam_title || '—' }}</div>
          </div>
        </div>

        <div>
          <h2 class="text-[11px] font-bold uppercase tracking-wider text-gray-500 mb-2">Exam Schedule</h2>
          <div v-if="!result.exam_schedule?.length" class="text-xs text-gray-500 border border-gray-200 rounded-lg px-3 py-3 text-center">
            No schedule published yet.
          </div>
          <div v-else class="overflow-x-auto border border-gray-200 rounded-lg">
            <table class="w-full border-collapse text-xs">
              <thead>
                <tr class="bg-gray-50 text-left">
                  <th class="border-b border-gray-200 px-3 py-2 font-semibold text-gray-700">Subject</th>
                  <th class="border-b border-gray-200 px-3 py-2 font-semibold text-gray-700 whitespace-nowrap">Date</th>
                  <th class="border-b border-gray-200 px-3 py-2 font-semibold text-gray-700 whitespace-nowrap">Time</th>
                  <th class="border-b border-gray-200 px-3 py-2 font-semibold text-gray-700 whitespace-nowrap">Room</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(row, idx) in result.exam_schedule" :key="idx" class="border-b border-gray-100 last:border-b-0">
                  <td class="px-3 py-2 font-medium text-gray-900">{{ row.course }}</td>
                  <td class="px-3 py-2 tabular-nums text-gray-700 whitespace-nowrap">{{ row.date || 'TBA' }}</td>
                  <td class="px-3 py-2 tabular-nums text-[#017E84] font-medium whitespace-nowrap">{{ row.time_slot || 'TBA' }}</td>
                  <td class="px-3 py-2 text-gray-700 whitespace-nowrap">{{ row.room || 'TBA' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- Not Valid -->
      <div v-else-if="state === 'invalid'" class="p-6 sm:p-8 text-center flex flex-col items-center gap-3">
        <div class="h-12 w-12 rounded-full bg-rose-50 border border-rose-200 text-rose-600 flex items-center justify-center">
          <XCircle class="h-6 w-6" />
        </div>
        <div class="text-base font-bold text-rose-700">Not Valid</div>
        <p class="text-xs text-gray-600 max-w-sm">
          {{ message || 'This hall ticket could not be verified.' }}
        </p>
      </div>

      <!-- Network Error -->
      <div v-else class="p-6 sm:p-8 text-center flex flex-col items-center gap-3">
        <div class="h-12 w-12 rounded-full bg-amber-50 border border-amber-200 text-amber-600 flex items-center justify-center">
          <WifiOff class="h-6 w-6" />
        </div>
        <div class="text-base font-bold text-gray-900">Unable to Connect</div>
        <p class="text-xs text-gray-600 max-w-sm">
          {{ message || 'A network error occurred while checking this hall ticket. Please try again.' }}
        </p>
        <button type="button" @click="verify" class="odoo-btn-secondary mt-1">
          Try Again
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { CheckCircle2, GraduationCap, WifiOff, XCircle } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'

const route = useRoute()
const state = ref('loading') // loading | valid | invalid | error
const result = ref(null)
const message = ref('')

async function verify() {
  const token = typeof route.query.token === 'string' ? route.query.token.trim() : ''
  if (!token) {
    state.value = 'invalid'
    result.value = null
    message.value = 'This hall ticket could not be verified.'
    return
  }

  state.value = 'loading'
  result.value = null
  message.value = ''

  try {
    const res = await portalCall('verify_hall_ticket', { token })
    if (res?.valid) {
      result.value = res
      state.value = 'valid'
    } else {
      message.value = res?.message || 'This hall ticket could not be verified.'
      state.value = 'invalid'
    }
  } catch (err) {
    message.value = err?.message || 'A network error occurred while verifying this hall ticket.'
    state.value = 'error'
  }
}

watch(() => route.query.token, () => verify())
onMounted(() => verify())
</script>
