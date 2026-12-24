<template>
  <span>{{ prefix }}{{ text }}{{ suffix }}</span>
</template>

<script setup>
import { computed, onBeforeUnmount, ref, watch } from 'vue'

const props = defineProps({
  value: { type: [Number, String], default: 0 },
  prefix: { type: String, default: '' },
  suffix: { type: String, default: '' },
})

const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
const target = computed(() => Number(props.value) || 0)
const decimals = computed(() => (String(target.value).split('.')[1] || '').length)
const shown = ref(0)
const text = computed(() =>
  Number(shown.value.toFixed(decimals.value)).toLocaleString('en-IN', { maximumFractionDigits: decimals.value })
)
let frame = 0

watch(
  target,
  (to) => {
    cancelAnimationFrame(frame)
    if (still || document.hidden) {
      shown.value = to
      return
    }
    const from = shown.value
    const start = performance.now()
    const step = (t) => {
      const p = Math.min(1, (t - start) / 900)
      shown.value = p === 1 ? to : from + (to - from) * (1 - Math.pow(1 - p, 4))
      if (p < 1) frame = requestAnimationFrame(step)
    }
    frame = requestAnimationFrame(step)
  },
  { immediate: true }
)

onBeforeUnmount(() => cancelAnimationFrame(frame))
</script>
