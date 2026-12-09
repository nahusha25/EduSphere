<template>
  <component
    :is="clickable ? 'button' : 'div'"
    :type="clickable ? 'button' : undefined"
    @click="clickable ? $emit('click') : null"
    class="group flex items-center gap-2.5 border border-[#DEE2E6] bg-white px-3 py-2 text-left transition min-w-[116px]"
    :class="[
      clickable ? 'hover:bg-[#F8F9FA] hover:border-[#714B67]/40 cursor-pointer' : '',
      rounded ? 'rounded-md' : '',
    ]"
  >
    <div
      class="h-8 w-8 rounded-md flex items-center justify-center shrink-0 transition"
      :class="iconBgClass"
    >
      <component :is="icon" class="h-4 w-4" :class="iconColorClass" />
    </div>
    <div class="min-w-0 leading-tight">
      <div class="text-sm font-bold text-gray-900 tabular-nums truncate">{{ value }}</div>
      <div class="text-[11px] font-medium text-gray-500 truncate">{{ label }}</div>
    </div>
  </component>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  icon: { type: [Object, Function], required: true },
  value: { type: [String, Number], required: true },
  label: { type: String, required: true },
  tone: { type: String, default: 'plum' }, // plum | teal | emerald | amber | rose | neutral
  clickable: { type: Boolean, default: true },
  rounded: { type: Boolean, default: true },
})

defineEmits(['click'])

const iconBgClass = computed(() => {
  const map = {
    plum: 'bg-[#F6EFF4]',
    teal: 'bg-[#E6F4F5]',
    emerald: 'bg-emerald-50',
    amber: 'bg-amber-50',
    rose: 'bg-rose-50',
    neutral: 'bg-gray-100',
  }
  return map[props.tone] || map.plum
})

const iconColorClass = computed(() => {
  const map = {
    plum: 'text-[#714B67]',
    teal: 'text-[#017E84]',
    emerald: 'text-emerald-700',
    amber: 'text-amber-700',
    rose: 'text-rose-700',
    neutral: 'text-gray-700',
  }
  return map[props.tone] || map.plum
})
</script>
