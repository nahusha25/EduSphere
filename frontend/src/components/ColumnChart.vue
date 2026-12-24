<template>
  <div class="relative" role="list" :aria-label="label" @pointerleave="hover = -1">
    <div class="flex items-end border-b border-gray-300" :style="{ height: `${height}px` }">
      <div
        v-for="(b, i) in bars"
        :key="b.label"
        role="listitem"
        tabindex="0"
        :aria-label="`${b.label}: ${b.exact || b.text}${b.note ? `, ${b.note}` : ''}`"
        class="group relative flex-1 min-w-0 h-full flex flex-col justify-end items-center outline-offset-[-2px]"
        @pointerenter="hover = i"
        @focus="hover = i"
        @blur="hover = -1"
      >
        <span class="mb-1.5 text-xs font-semibold text-gray-800">{{ b.value ? b.text : '' }}</span>
        <span
          class="chart-column block w-6 max-w-[70%] rounded-t transition-colors"
          :class="b.tone === 'bad' ? 'bg-rose-600' : hover === i ? 'bg-brand-hover' : 'bg-brand'"
          :style="{ height: `${top ? (b.value / top) * (height - 30) : 0}px`, animationDelay: `${i * 60}ms` }"
        />
        <span v-if="hover === i" class="chart-tip !left-1/2" :style="{ top: `${height - 34 - (top ? (b.value / top) * (height - 30) : 0)}px` }">
          <strong>{{ b.exact || b.text }}</strong>
          <span>{{ b.full || b.label }}</span>
          <span v-if="b.note">{{ b.note }}</span>
        </span>
      </div>
    </div>
    <div class="flex mt-2">
      <span v-for="b in bars" :key="b.label" class="flex-1 min-w-0 px-0.5 text-center text-2xs text-gray-500 truncate">{{ b.label }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

/** bars: [{ label, value, text, exact?, note?, full?, tone? }] */
const props = defineProps({
  bars: { type: Array, default: () => [] },
  max: { type: Number, default: 0 },
  height: { type: Number, default: 200 },
  label: { type: String, default: 'Chart' },
})
const hover = ref(-1)
const top = computed(() => props.max || Math.max(0, ...props.bars.map((b) => b.value)))
</script>
