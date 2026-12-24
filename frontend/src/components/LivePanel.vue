<template>
  <div class="live-panel rounded-2xl p-5 w-full lg:w-[340px]">
    <template v-if="running.length">
      <div class="flex items-center gap-2 text-sm font-semibold text-white">
        <span class="live-dot" />
        {{ campus ? `${plural(running.length, 'class')} running now` : 'In class now' }}
      </div>
      <ul class="mt-4 space-y-3.5">
        <li v-for="c in running.slice(0, campus ? 3 : 1)" :key="c.name">
          <div class="flex items-baseline justify-between gap-3">
            <p class="font-semibold text-white leading-snug" :class="campus ? 'text-sm truncate' : 'text-lg font-display'">{{ c.course_name }}</p>
            <span v-if="campus" class="text-xs text-indigo-200 shrink-0">{{ c.student_group }}</span>
          </div>
          <p class="mt-0.5 text-xs text-indigo-200">{{ c.room }}<template v-if="c.instructor_name"> · {{ c.instructor_name }}</template><template v-else-if="!campus && c.student_group"> · {{ c.student_group }}</template></p>
          <div class="mt-2 h-1.5 rounded-full bg-white/15 overflow-hidden">
            <div class="h-full rounded-full bg-gold transition-all duration-700" :style="{ width: `${progress(c)}%` }" />
          </div>
          <p v-if="!campus" class="mt-2 text-xs text-indigo-100">Ends in {{ duration(toMinutes(c.to_time) - now) }}</p>
        </li>
      </ul>
      <p v-if="next && !campus" class="mt-4 pt-3 border-t border-white/10 text-xs text-indigo-200">
        Then {{ next.course_name }} at {{ clock(next.from_time) }}
      </p>
    </template>

    <template v-else-if="next">
      <p class="text-sm font-semibold text-indigo-200">{{ campus ? 'Next classes start in' : 'Next class starts in' }}</p>
      <p class="mt-1 font-display text-3xl font-bold text-white">{{ duration(toMinutes(next.from_time) - now) }}</p>
      <p class="mt-3 text-sm font-semibold text-white">{{ campus ? plural(startingNext, 'class') : next.course_name }}</p>
      <p class="text-xs text-indigo-200">{{ clock(next.from_time) }}<template v-if="!campus"> · {{ next.room }}</template></p>
    </template>

    <template v-else>
      <p class="text-sm font-semibold text-indigo-200">Today</p>
      <p class="mt-1 font-display text-xl font-bold text-white">{{ classes.length ? 'All classes are done' : 'No classes today' }}</p>
      <p class="mt-2 text-xs text-indigo-200">
        {{ classes.length ? `${plural(classes.length, 'class')} finished${campus ? ' across campus' : ''}.` : 'Nothing is scheduled.' }}
      </p>
    </template>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { duration, toMinutes, useMinutesNow } from '@/lib/clock'
import { plural } from '@/lib/format'

const props = defineProps({
  classes: { type: Array, default: () => [] },
  campus: { type: Boolean, default: false },
})

const now = useMinutesNow()
const running = computed(() =>
  props.classes.filter((c) => toMinutes(c.from_time) <= now.value && now.value < toMinutes(c.to_time))
)
const next = computed(
  () =>
    props.classes
      .filter((c) => toMinutes(c.from_time) > now.value)
      .sort((a, b) => toMinutes(a.from_time) - toMinutes(b.from_time))[0]
)
const startingNext = computed(
  () => props.classes.filter((c) => toMinutes(c.from_time) === toMinutes(next.value?.from_time)).length
)

function progress(c) {
  const from = toMinutes(c.from_time)
  return Math.round(((now.value - from) / Math.max(1, toMinutes(c.to_time) - from)) * 100)
}

function clock(value) {
  return (value || '').split(':').slice(0, 2).join(':')
}
</script>
