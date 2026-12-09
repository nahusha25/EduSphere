<template>
  <div
    class="sticky top-0 z-20 -mx-4 sm:-mx-6 -mt-4 sm:-mt-5 mb-5 border-b border-[#DEE2E6] bg-white px-4 sm:px-6 py-2.5 print:hidden"
  >
    <div class="flex flex-wrap items-center justify-between gap-3">
      <!-- Left: Primary CTA + Title / Breadcrumb -->
      <div class="flex items-center gap-3 min-w-0">
        <slot name="primary-action" />
        <div class="min-w-0">
          <div class="flex items-center gap-1.5 text-sm font-semibold text-gray-900 truncate">
            <span v-if="breadcrumb" class="text-gray-400 font-normal">{{ breadcrumb }} /</span>
            <span class="truncate">{{ title }}</span>
          </div>
          <p v-if="subtitle" class="text-[11px] text-gray-500 truncate">{{ subtitle }}</p>
        </div>
        <slot name="left-extra" />
      </div>

      <!-- Center: Omnibox Search + Filter Chips -->
      <div
        v-if="searchable || $slots.filters || activeFilters.length"
        class="flex flex-1 flex-wrap items-center justify-center gap-2 min-w-[220px] max-w-2xl"
      >
        <div
          v-if="searchable"
          class="flex flex-1 flex-wrap items-center gap-1.5 rounded-md border border-[#DEE2E6] bg-[#F8F9FA] px-2.5 py-1 focus-within:border-[#714B67] focus-within:bg-white focus-within:ring-2 focus-within:ring-[#714B67]/20 transition min-w-[200px]"
        >
          <Search class="h-3.5 w-3.5 text-gray-400 shrink-0" />
          <span
            v-for="chip in activeFilters"
            :key="chip.key"
            class="inline-flex items-center gap-1 rounded bg-[#F6EFF4] border border-[#E4D3DF] px-1.5 py-0.5 text-[11px] font-medium text-[#714B67]"
          >
            <span v-if="chip.prefix" class="text-[#714B67]/70">{{ chip.prefix }}:</span>
            <span>{{ chip.label }}</span>
            <button
              type="button"
              @click="$emit('remove-filter', chip.key)"
              class="hover:text-[#5D3D55] leading-none"
              :aria-label="`Remove ${chip.label}`"
            >
              <X class="h-3 w-3" />
            </button>
          </span>
          <input
            :value="search"
            @input="$emit('update:search', $event.target.value)"
            type="text"
            :placeholder="searchPlaceholder"
            class="flex-1 min-w-[120px] bg-transparent text-xs text-gray-900 placeholder:text-gray-400 focus:outline-none py-0.5"
          />
          <button
            v-if="search"
            type="button"
            @click="$emit('update:search', '')"
            class="text-gray-400 hover:text-gray-600"
            aria-label="Clear search"
          >
            <X class="h-3.5 w-3.5" />
          </button>
        </div>
        <slot name="filters" />
      </div>

      <!-- Right: Record Counter + Secondary Actions + View Switcher -->
      <div class="flex items-center gap-2 shrink-0">
        <span
          v-if="recordCount !== null && recordCount !== undefined"
          class="hidden sm:inline-block text-xs font-medium text-gray-500 tabular-nums px-1.5"
        >
          {{ recordCount }}
        </span>
        <slot name="actions" />
        <div
          v-if="views && views.length"
          class="inline-flex items-center rounded-md border border-[#DEE2E6] bg-[#F8F9FA] p-0.5"
        >
          <button
            v-for="v in views"
            :key="v.key"
            type="button"
            @click="$emit('update:viewMode', v.key)"
            :title="v.label"
            class="inline-flex items-center gap-1 rounded px-2 py-1 text-xs font-medium transition"
            :class="
              viewMode === v.key
                ? 'bg-white text-[#714B67] shadow-xs border border-[#DEE2E6]'
                : 'text-gray-500 hover:text-gray-800'
            "
          >
            <component :is="v.icon" class="h-3.5 w-3.5" />
            <span v-if="v.showLabel" class="hidden md:inline">{{ v.label }}</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Optional bottom strip (tabs, bulk actions, etc.) -->
    <div v-if="$slots.bottom" class="mt-2.5 pt-2 border-t border-[#E5E7EB]">
      <slot name="bottom" />
    </div>
  </div>
</template>

<script setup>
import { Search, X } from 'lucide-vue-next'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  breadcrumb: { type: String, default: '' },
  searchable: { type: Boolean, default: false },
  search: { type: String, default: '' },
  searchPlaceholder: { type: String, default: 'Search...' },
  activeFilters: { type: Array, default: () => [] },
  recordCount: { type: [String, Number], default: null },
  views: { type: Array, default: () => [] },
  viewMode: { type: String, default: '' },
})

defineEmits(['update:search', 'update:viewMode', 'remove-filter'])
</script>
