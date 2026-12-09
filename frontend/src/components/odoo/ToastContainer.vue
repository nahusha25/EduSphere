<template>
  <div
    class="fixed top-14 right-4 z-[90] flex flex-col gap-2 w-80 max-w-[calc(100vw-2rem)] pointer-events-none print:hidden"
    aria-live="polite"
  >
    <transition-group
      enter-active-class="transition duration-200 ease-out"
      enter-from-class="opacity-0 translate-x-4"
      enter-to-class="opacity-100 translate-x-0"
      leave-active-class="transition duration-150 ease-in"
      leave-from-class="opacity-100 translate-x-0"
      leave-to-class="opacity-0 translate-x-4"
    >
      <div
        v-for="t in toastStore.toasts"
        :key="t.id"
        class="pointer-events-auto flex items-start gap-2.5 rounded-lg border bg-white px-3.5 py-2.5 shadow-lg"
        :class="borderClass(t.type)"
      >
        <component :is="iconFor(t.type)" class="h-4 w-4 mt-0.5 shrink-0" :class="iconColorClass(t.type)" />
        <div class="flex-1 min-w-0">
          <div v-if="t.title" class="text-xs font-semibold text-gray-900">{{ t.title }}</div>
          <div class="text-xs text-gray-600 leading-snug break-words">{{ t.message }}</div>
        </div>
        <button
          type="button"
          @click="toastStore.dismiss(t.id)"
          class="text-gray-400 hover:text-gray-600 p-0.5 rounded transition"
          aria-label="Dismiss"
        >
          <X class="h-3.5 w-3.5" />
        </button>
      </div>
    </transition-group>
  </div>
</template>

<script setup>
import { useToastStore } from '@/stores/toast'
import { CheckCircle2, AlertCircle, Info, AlertTriangle, X } from 'lucide-vue-next'

const toastStore = useToastStore()

function borderClass(type) {
  if (type === 'danger') return 'border-rose-200 border-l-4 border-l-rose-500'
  if (type === 'warning') return 'border-amber-200 border-l-4 border-l-amber-500'
  if (type === 'info') return 'border-teal-200 border-l-4 border-l-[#017E84]'
  return 'border-emerald-200 border-l-4 border-l-emerald-600'
}

function iconFor(type) {
  if (type === 'danger') return AlertCircle
  if (type === 'warning') return AlertTriangle
  if (type === 'info') return Info
  return CheckCircle2
}

function iconColorClass(type) {
  if (type === 'danger') return 'text-rose-600'
  if (type === 'warning') return 'text-amber-600'
  if (type === 'info') return 'text-[#017E84]'
  return 'text-emerald-600'
}
</script>
