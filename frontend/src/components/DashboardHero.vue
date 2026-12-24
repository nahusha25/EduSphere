<template>
  <section class="hero relative overflow-hidden rounded-[24px] text-white print:hidden">
    <div class="absolute -right-36 -top-28 h-[480px] w-[480px] lg:right-[170px] lg:-top-[150px] lg:h-[680px] lg:w-[680px]">
      <CampusSphere :labels="labels" :density="760" :glow="1.7" />
    </div>
    <div class="hero-shade absolute inset-0 pointer-events-none" />

    <div class="relative px-5 py-7 sm:px-9 sm:py-10 lg:min-h-[330px] flex flex-col lg:flex-row lg:items-center gap-8 pointer-events-none">
      <div class="flex-1 min-w-0">
        <slot name="avatar" />
        <p class="text-sm text-indigo-200">{{ eyebrow }}</p>
        <h2 class="mt-2 text-3xl sm:text-[44px] sm:leading-[1.05] font-bold text-white max-w-[14em]">{{ title }}</h2>
        <p v-if="subtitle" class="mt-3 text-base text-indigo-100">{{ subtitle }}</p>
        <div class="mt-7 flex flex-wrap items-center gap-2 pointer-events-auto">
          <slot name="actions" />
        </div>
      </div>
      <div class="shrink-0">
        <slot name="live" />
      </div>
    </div>
  </section>
</template>

<script setup>
import CampusSphere from '@/components/CampusSphere.vue'

defineProps({
  eyebrow: { type: String, default: '' },
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  labels: { type: Array, default: () => [] },
})
</script>
