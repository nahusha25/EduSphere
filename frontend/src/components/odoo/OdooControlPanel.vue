<template>
  <div class="sticky top-0 z-20 -mx-4 sm:-mx-6 lg:-mx-8 -mt-5 bg-canvas px-4 sm:px-6 lg:px-8 pt-6 pb-3 print:hidden">
    <div class="flex flex-wrap items-center justify-between gap-x-4 gap-y-3">
      <div class="min-w-0 flex items-start gap-4">
        <span v-if="page?.icon" class="hidden sm:inline-flex h-12 w-12 rounded-2xl items-center justify-center shrink-0 bg-brand text-white shadow-md">
          <component :is="page.icon" class="h-6 w-6" />
        </span>
        <div class="min-w-0">
        <h1 class="text-2xl font-bold text-gray-900">{{ title }}</h1>
        <p v-if="subtitle" class="mt-1 text-sm text-gray-500 max-w-2xl">{{ subtitle }}</p>
        <slot name="left-extra" />
        </div>
      </div>

      <div class="flex flex-wrap items-center gap-2">
        <span v-if="countOnly" class="text-sm text-gray-500 tabular-nums px-1.5">{{ recordCount }}</span>
        <slot name="actions" />
        <slot name="primary-action" />
      </div>
    </div>

    <div
      v-if="searchable || $slots.filters || $slots.bottom || activeFilters.length || (views && views.length)"
      class="mt-4 flex flex-wrap items-center gap-2"
    >
      <slot name="bottom" />
      <!-- Center: Omnibox Search + Filter Chips -->
      <div
        v-if="searchable || $slots.filters || activeFilters.length"
        class="flex flex-wrap items-center gap-2 min-w-0 max-w-full"
      >
        <div
          v-if="searchable"
          class="flex flex-1 flex-wrap items-center gap-1.5 rounded-lg border border-line bg-white px-3 py-1 focus-within:border-brand focus-within:bg-white focus-within:ring-2 focus-within:ring-brand/20 transition min-w-[240px]"
        >
          <Search class="h-3.5 w-3.5 text-gray-400 shrink-0" />
          <span
            v-for="chip in activeFilters"
            :key="chip.key"
            class="inline-flex items-center gap-1 rounded bg-brand-soft border border-brand-line px-1.5 py-0.5 text-2xs font-medium text-brand"
          >
            <span v-if="chip.prefix" class="text-brand/70">{{ chip.prefix }}:</span>
            <span>{{ chip.label }}</span>
            <button
              type="button"
              @click="$emit('remove-filter', chip.key)"
              class="hover:text-brand-hover leading-none"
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
            class="flex-1 min-w-[120px] border-0 p-0 focus:ring-0 bg-transparent text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none py-0.5"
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
      <div class="ml-auto flex items-center gap-2 shrink-0">
        <span
          v-if="recordCount !== null && recordCount !== undefined"
          class="hidden sm:inline-block text-xs font-medium text-gray-500 tabular-nums px-1.5"
        >
          {{ recordCount }}
        </span>
        <div
          v-if="views && views.length"
          class="inline-flex items-center rounded-md border border-line bg-panel p-0.5"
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
                ? 'bg-white text-brand shadow-xs border border-line'
                : 'text-gray-500 hover:text-gray-800'
            "
          >
            <component :is="v.icon" class="h-3.5 w-3.5" />
            <span v-if="v.showLabel" class="hidden md:inline">{{ v.label }}</span>
          </button>
        </div>
      </div>
    </div>

  </div>
</template>

<script setup>
import { computed, inject, useSlots } from 'vue'
import { Search, X } from 'lucide-vue-next'

const props = defineProps({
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

const slots = useSlots()
// The menu entry of the open page, provided by the layout
const page = inject('portalPage', null)
// With no filter row to sit in, the record count moves up beside the actions
const countOnly = computed(
  () =>
    props.recordCount != null &&
    !(props.searchable || slots.filters || slots.bottom || props.activeFilters.length || props.views?.length)
)

defineEmits(['update:search', 'update:viewMode', 'remove-filter'])
</script>
