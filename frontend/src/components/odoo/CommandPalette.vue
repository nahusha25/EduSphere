<template>
  <teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-[100] flex items-start justify-center pt-[12vh] px-4 bg-gray-900/40 backdrop-blur-[2px]"
      @click.self="$emit('close')"
    >
      <div class="w-full max-w-lg rounded-xl border border-[#DEE2E6] bg-white shadow-2xl overflow-hidden">
        <!-- Search Input -->
        <div class="flex items-center gap-2.5 border-b border-[#E5E7EB] px-4 py-3">
          <Search class="h-4 w-4 text-[#714B67] shrink-0" />
          <input
            ref="inputRef"
            v-model="query"
            type="text"
            placeholder="Jump to module, view, or action..."
            class="flex-1 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none"
            @keydown.down.prevent="move(1)"
            @keydown.up.prevent="move(-1)"
            @keydown.enter.prevent="selectCurrent"
            @keydown.esc.prevent="$emit('close')"
          />
          <kbd class="rounded border border-gray-200 bg-gray-50 px-1.5 py-0.5 text-[10px] font-semibold text-gray-500">
            ESC
          </kbd>
        </div>

        <!-- Results -->
        <div class="max-h-80 overflow-y-auto p-2">
          <div v-if="!filtered.length" class="py-8 text-center text-xs text-gray-500">
            No matching modules found for "{{ query }}".
          </div>
          <button
            v-for="(item, idx) in filtered"
            :key="item.to + item.label"
            type="button"
            @click="go(item)"
            @mouseenter="activeIdx = idx"
            class="w-full flex items-center justify-between gap-3 rounded-lg px-3 py-2 text-left transition"
            :class="idx === activeIdx ? 'bg-[#F6EFF4] text-[#714B67]' : 'text-gray-700 hover:bg-gray-50'"
          >
            <div class="flex items-center gap-3 min-w-0">
              <div
                class="h-7 w-7 rounded-md flex items-center justify-center shrink-0"
                :class="idx === activeIdx ? 'bg-[#714B67] text-white' : 'bg-gray-100 text-gray-600'"
              >
                <component :is="item.icon" class="h-3.5 w-3.5" />
              </div>
              <div class="min-w-0">
                <div class="text-xs font-semibold truncate">{{ item.label }}</div>
                <div v-if="item.description" class="text-[11px] text-gray-500 truncate">{{ item.description }}</div>
              </div>
            </div>
            <span class="text-[10px] font-medium text-gray-400 shrink-0">{{ item.to }}</span>
          </button>
        </div>

        <!-- Footer hint -->
        <div class="flex items-center justify-between border-t border-[#E5E7EB] bg-[#F8F9FA] px-4 py-2 text-[11px] text-gray-500">
          <span>Use ↑ ↓ to navigate · Enter to open</span>
          <span>Odoo Command Palette</span>
        </div>
      </div>
    </div>
  </teleport>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Search } from 'lucide-vue-next'

const props = defineProps({
  open: { type: Boolean, default: false },
  items: { type: Array, default: () => [] },
})

const emit = defineEmits(['close'])
const router = useRouter()
const query = ref('')
const activeIdx = ref(0)
const inputRef = ref(null)

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return props.items
  return props.items.filter(
    (i) =>
      i.label.toLowerCase().includes(q) ||
      (i.description || '').toLowerCase().includes(q) ||
      i.to.toLowerCase().includes(q)
  )
})

watch(
  () => props.open,
  async (val) => {
    if (val) {
      query.value = ''
      activeIdx.value = 0
      await nextTick()
      inputRef.value?.focus()
    }
  }
)

watch(filtered, () => {
  activeIdx.value = 0
})

function move(delta) {
  if (!filtered.value.length) return
  activeIdx.value = (activeIdx.value + delta + filtered.value.length) % filtered.value.length
}

function selectCurrent() {
  const item = filtered.value[activeIdx.value]
  if (item) go(item)
}

function go(item) {
  emit('close')
  router.push(item.to)
}
</script>
