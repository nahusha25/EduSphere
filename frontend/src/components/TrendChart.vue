<template>
  <figure ref="box" class="relative" @pointerleave="hover = -1">
    <svg :viewBox="`0 0 ${width} ${height}`" :width="width" :height="height" class="block max-w-full" role="img" :aria-label="summary">
      <g v-for="t in [0, 50, 100]" :key="t">
        <line :x1="left" :x2="width - right" :y1="y(t)" :y2="y(t)" stroke="#EAEEF5" />
        <text :x="left - 10" :y="y(t) + 4" text-anchor="end" class="chart-tick">{{ t }}%</text>
      </g>
      <path v-if="points.length > 1" :d="`${line} L${x(points.length - 1)},${y(0)} L${x(0)},${y(0)} Z`" fill="#2B46C9" fill-opacity="0.1" />
      <line :x1="left" :x2="width - right" :y1="y(threshold)" :y2="y(threshold)" stroke="#56617D" stroke-width="1.5" stroke-dasharray="6 4" />
      <text :x="left + 4" :y="y(threshold) + 15" class="chart-tick">Minimum {{ threshold }}%</text>
      <path :d="line" fill="none" stroke="#2B46C9" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" pathLength="1" class="chart-draw" />
      <template v-if="points.length">
        <line v-if="hover >= 0" :x1="x(hover)" :x2="x(hover)" :y1="y(100)" :y2="y(0)" stroke="#C5CDDD" />
        <circle :cx="x(shown)" :cy="y(points[shown].value)" r="5" fill="#2B46C9" stroke="#fff" stroke-width="2" />
        <text v-if="hover < 0" :x="x(shown)" :y="y(points[shown].value) - 12" text-anchor="end" class="chart-value">{{ points[shown].value }}%</text>
        <text v-for="i in ticks" :key="i" :x="x(i)" :y="height - 6" :text-anchor="i === 0 ? 'start' : i === points.length - 1 ? 'end' : 'middle'" class="chart-tick">{{ short(points[i].label) }}</text>
      </template>
      <rect v-for="(p, i) in points" :key="p.label" :x="x(i) - band / 2" y="0" :width="band" :height="height" fill="transparent" tabindex="0" :aria-label="`${formatDate(p.label)}: ${p.value}%, ${p.note}`" @pointerenter="hover = i" @focus="hover = i" @blur="hover = -1" />
    </svg>
    <div v-if="hover >= 0" class="chart-tip" :style="{ left: `${Math.min(Math.max(x(hover), 70), width - 70)}px`, top: `${y(points[hover].value) - 12}px` }">
      <strong>{{ points[hover].value }}%</strong>
      <span>{{ formatDate(points[hover].label) }}</span>
      <span>{{ points[hover].note }}</span>
    </div>
  </figure>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useWidth } from '@/lib/useWidth'
import { formatDate } from '@/lib/format'

/** points: [{ label: ISO date, value: 0-100, note }] */
const props = defineProps({
  points: { type: Array, default: () => [] },
  threshold: { type: Number, default: 75 },
  height: { type: Number, default: 230 },
})

const box = ref(null)
const width = useWidth(box)
const hover = ref(-1)
const left = 44
const right = 14

const span = computed(() => width.value - left - right)
const band = computed(() => span.value / Math.max(1, props.points.length - 1))
const shown = computed(() => (hover.value >= 0 ? hover.value : props.points.length - 1))
const line = computed(() => props.points.map((p, i) => `${i ? 'L' : 'M'}${x(i)},${y(p.value)}`).join(' '))
const ticks = computed(() => {
  const last = props.points.length - 1
  if (last < 1) return last < 0 ? [] : [0]
  return last < 4 ? [0, last] : [0, Math.round(last / 2), last]
})
const summary = computed(() => {
  const last = props.points.at(-1)
  return last ? `Attendance over ${props.points.length} days, latest ${last.value}%` : 'No attendance yet'
})

function x(i) {
  return props.points.length > 1 ? left + (i / (props.points.length - 1)) * span.value : left + span.value / 2
}
function y(v) {
  return 26 + (1 - v / 100) * (props.height - 56)
}
function short(date) {
  return formatDate(date).replace(/ \d{4}$/, '')
}
</script>
