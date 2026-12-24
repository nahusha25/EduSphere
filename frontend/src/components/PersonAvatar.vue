<template>
  <span
    class="inline-flex items-center justify-center shrink-0 rounded-full font-display font-bold select-none"
    :style="{ width: `${size}px`, height: `${size}px`, fontSize: `${Math.round(size * 0.38)}px`, background: tint[0], color: tint[1] }"
    aria-hidden="true"
  >{{ initials }}</span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, default: '' },
  size: { type: Number, default: 34 },
})

const TINTS = [
  ['#DFE5FB', '#2239A8'],
  ['#D3ECF1', '#095C6B'],
  ['#FFE9B8', '#7A4300'],
  ['#D6F3E3', '#0A6B45'],
  ['#FFDCE2', '#A01235'],
]

const initials = computed(() =>
  (props.name || '?')
    .replace(/^(Prof|Dr|Mr|Mrs|Ms)\.?\s+/i, '')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0].toUpperCase())
    .join('')
)
// The same person always gets the same colour
const tint = computed(() => TINTS[[...props.name].reduce((sum, c) => sum + c.charCodeAt(0), 0) % TINTS.length])
</script>
