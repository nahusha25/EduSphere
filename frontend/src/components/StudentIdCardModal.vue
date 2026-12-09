<template>
  <div
    v-if="card"
    class="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4 print:static print:inset-auto print:bg-white print:p-0 print:block"
  >
    <div class="bg-white rounded-2xl max-w-md w-full shadow-2xl border border-slate-200 overflow-hidden print:shadow-none print:border-0 print:rounded-none print:mx-auto">
      <!-- Modal Header (hidden on print) -->
      <div class="px-5 py-3 bg-[#714B67] text-white flex items-center justify-between print:hidden">
        <span class="text-xs font-semibold">Student Identity Card</span>
        <div class="flex items-center gap-2">
          <button
            type="button"
            @click="triggerPrint"
            class="inline-flex items-center gap-1.5 rounded-md bg-[#017E84] hover:bg-[#01666B] px-3 py-1 text-xs font-semibold text-white transition"
          >
            <Printer class="h-3.5 w-3.5" />
            Print ID Card
          </button>
          <button
            type="button"
            @click="$emit('close')"
            class="rounded-lg bg-white/10 hover:bg-white/20 px-2.5 py-1 text-xs font-semibold text-white"
          >
            Close
          </button>
        </div>
      </div>

      <!-- ID Card Front -->
      <div class="p-6 print:p-2">
        <div class="rounded-2xl border-2 border-[#0f172a] overflow-hidden shadow-md bg-white">
          <!-- Navy Header -->
          <div class="bg-gradient-to-r from-[#0f172a] to-[#1e3a8a] px-5 py-4 text-white flex items-center justify-between">
            <div class="flex items-center gap-2.5">
              <div class="h-8 w-8 rounded-lg bg-white/15 border border-white/25 flex items-center justify-center">
                <GraduationCap class="h-5 w-5 text-sky-200" />
              </div>
              <div>
                <div class="text-sm font-bold tracking-tight uppercase">{{ card.institution_name }}</div>
                <div class="text-[10px] text-sky-200 uppercase tracking-widest">Student Identity Card</div>
              </div>
            </div>
            <span class="rounded bg-white/15 px-2 py-0.5 text-[10px] font-bold">{{ card.academic_year }}</span>
          </div>

          <!-- Profile Row -->
          <div class="p-5 flex items-center gap-4">
            <img
              v-if="card.image && !imgError"
              :src="resolveFileUrl(card.image)"
              :alt="card.student_name || 'Student'"
              @error="imgError = true"
              class="h-20 w-20 rounded-xl object-cover shrink-0 border-2 border-indigo-200 bg-slate-100"
            />
            <div
              v-else
              class="h-20 w-20 rounded-xl bg-slate-900 text-white flex items-center justify-center text-2xl font-bold shrink-0 border-2 border-indigo-200"
            >
              {{ initials }}
            </div>
            <div class="min-w-0">
              <h3 class="text-base font-bold text-slate-900 truncate">{{ card.student_name }}</h3>
              <p class="text-xs font-mono font-semibold text-indigo-600 mt-0.5">{{ card.student_id }}</p>
              <div class="mt-2 flex flex-wrap gap-1.5">
                <span class="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-800">{{ card.program }}</span>
                <span class="rounded-md bg-indigo-50 px-2 py-0.5 text-[11px] font-bold text-indigo-700">{{ card.section }}</span>
              </div>
            </div>
          </div>

          <!-- Metadata Grid -->
          <div class="px-5 pb-4 grid grid-cols-2 gap-3 text-xs border-t border-slate-100 pt-3">
            <div>
              <div class="text-[10px] font-semibold uppercase text-slate-400">Roll Number</div>
              <div class="font-bold text-slate-800">{{ card.roll_number }}</div>
            </div>
            <div>
              <div class="text-[10px] font-semibold uppercase text-slate-400">Valid Thru</div>
              <div class="font-bold text-slate-800">{{ card.valid_thru }}</div>
            </div>
            <div class="col-span-2">
              <div class="text-[10px] font-semibold uppercase text-slate-400">Email</div>
              <div class="font-medium text-slate-700 truncate">{{ card.email }}</div>
            </div>
          </div>

          <!-- Visual Barcode Strip -->
          <div class="bg-slate-50 border-t border-slate-200 px-5 py-3 flex flex-col items-center gap-1">
            <div class="flex items-stretch justify-center gap-[2px] h-7 w-full max-w-[240px]">
              <span
                v-for="(w, i) in barcodeBars"
                :key="i"
                class="bg-slate-900 inline-block"
                :style="{ width: `${w}px` }"
              />
            </div>
            <span class="text-[10px] font-mono tracking-widest text-slate-500">{{ card.student_id }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { GraduationCap, Printer } from 'lucide-vue-next'
import { resolveFileUrl } from '@/lib/api'

const props = defineProps({
  card: { type: Object, default: null },
})
defineEmits(['close'])

const imgError = ref(false)
watch(
  () => props.card?.image,
  () => {
    imgError.value = false
  }
)

const initials = computed(() => {
  const parts = (props.card?.student_name || 'ST').trim().split(/\s+/)
  return ((parts[0]?.[0] || '') + (parts[1]?.[0] || '')).toUpperCase()
})

const barcodeBars = computed(() => {
  const seed = props.card?.student_id || 'EDU-STU-2026'
  const bars = []
  for (let i = 0; i < 36; i++) {
    const ch = seed.charCodeAt(i % seed.length)
    bars.push((ch + i) % 3 === 0 ? 3 : (ch + i) % 2 === 0 ? 2 : 1)
  }
  return bars
})

function triggerPrint() {
  window.print()
}
</script>
