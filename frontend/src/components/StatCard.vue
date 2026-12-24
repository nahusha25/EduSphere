<template>
  <component :is="to ? 'router-link' : button ? NativeButton : 'div'" :to="to || undefined" class="odoo-card stat-card p-5 flex flex-col text-left" :class="[`stat-${tone}`, { 'stat-selected': selected }]">
    <div class="flex items-center gap-3">
      <span class="stat-icon">
        <component :is="icon" class="h-5 w-5" />
      </span>
      <p class="text-sm font-medium text-gray-600 leading-tight">{{ label }}</p>
    </div>
    <p class="mt-4 font-display text-[32px] leading-none font-bold text-gray-900">
      <CountUp :value="value" :prefix="prefix" :suffix="suffix" /><span v-if="outOf" class="text-base font-semibold text-gray-400"> / {{ outOf }}</span>
    </p>
    <div v-if="meter !== null" class="mt-3.5 h-1.5 rounded-full overflow-hidden stat-track">
      <div class="h-full rounded-full stat-fill" :style="{ width: `${Math.max(0, Math.min(100, meter || 0))}%` }" />
    </div>
    <p v-if="hint" class="mt-2.5 text-xs text-gray-500">{{ hint }}</p>
  </component>
</template>

<script setup>
import { h } from 'vue'
import CountUp from '@/components/CountUp.vue'

// The name 'button' would resolve to the globally registered frappe-ui Button
const NativeButton = (_, { attrs, slots }) => h('button', { type: 'button', ...attrs }, slots.default?.())

defineProps({
  icon: { type: [Object, Function], required: true },
  label: { type: String, required: true },
  value: { type: [Number, String], default: 0 },
  prefix: { type: String, default: '' },
  suffix: { type: String, default: '' },
  outOf: { type: [Number, String], default: '' },
  hint: { type: String, default: '' },
  tone: { type: String, default: 'brand' }, // brand | tide | good | warn | bad
  meter: { type: Number, default: null },
  to: { type: String, default: '' },
  button: { type: Boolean, default: false },
  selected: { type: Boolean, default: false },
})
</script>
