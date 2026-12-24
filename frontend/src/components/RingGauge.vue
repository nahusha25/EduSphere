<template>
  <div class="relative shrink-0" :style="{ width: `${size}px`, height: `${size}px` }">
    <svg viewBox="0 0 100 100" class="h-full w-full -rotate-90" aria-hidden="true">
      <circle cx="50" cy="50" r="42" fill="none" stroke="#EAEEF5" stroke-width="11" />
      <circle
        cx="50"
        cy="50"
        r="42"
        fill="none"
        :stroke="color"
        stroke-width="11"
        stroke-linecap="round"
        pathLength="100"
        :stroke-dasharray="`${shown} 100`"
        :class="shown > 0 ? '' : 'opacity-0'"
        style="transition: stroke-dasharray 900ms cubic-bezier(0.2, 0.8, 0.2, 1)"
      />
    </svg>
    <div class="absolute inset-0 flex items-center justify-center">
      <slot />
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'

const props = defineProps({
  percent: { type: Number, default: 0 },
  size: { type: Number, default: 84 },
  color: { type: String, default: '#2B46C9' },
})

const ready = ref(false)
const shown = computed(() => (ready.value ? Math.max(0, Math.min(100, props.percent || 0)) : 0))
onMounted(() => requestAnimationFrame(() => (ready.value = true)))
</script>
