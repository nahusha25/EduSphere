<template>
  <div class="inline-flex items-center rounded-md border border-[#DEE2E6] bg-[#F8F9FA] overflow-hidden text-xs font-medium">
    <div
      v-for="(stage, idx) in stages"
      :key="stage.value ?? stage"
      class="relative flex items-center px-3 py-1.5 transition-colors select-none"
      :class="[
        isCurrent(stage)
          ? 'bg-[#714B67] text-white font-semibold'
          : isPast(idx)
            ? 'bg-[#F6EFF4] text-[#714B67]'
            : 'text-gray-500',
        idx > 0 ? 'border-l border-[#DEE2E6]' : '',
      ]"
    >
      <Check v-if="isPast(idx) && !isCurrent(stage)" class="h-3 w-3 mr-1 text-[#714B67]" />
      <span>{{ stage.label ?? stage }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Check } from 'lucide-vue-next'

const props = defineProps({
  stages: { type: Array, required: true },
  current: { type: String, required: true },
})

const currentIndex = computed(() =>
  props.stages.findIndex((s) => (s.value ?? s) === props.current)
)

function isCurrent(stage) {
  return (stage.value ?? stage) === props.current
}

function isPast(idx) {
  return currentIndex.value > -1 && idx < currentIndex.value
}
</script>
