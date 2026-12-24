<template>
  <div class="p-5 space-y-4" role="status" aria-label="Loading">
    <div v-for="n in rows" :key="n" class="flex items-center gap-3">
      <span class="skeleton h-9 w-9 rounded-full shrink-0" />
      <span class="flex-1 space-y-2">
        <span class="skeleton block h-3 rounded" :style="{ width: `${28 + ((n * 17) % 30)}%` }" />
        <span class="skeleton block h-2.5 rounded" :style="{ width: `${14 + ((n * 11) % 20)}%` }" />
      </span>
      <span class="skeleton h-6 w-20 rounded-md hidden sm:block" />
    </div>
  </div>
</template>

<script setup>
defineProps({ rows: { type: Number, default: 4 } })
</script>
