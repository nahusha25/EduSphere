<template>
  <teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-[100] flex items-start justify-center pt-[12vh] px-4 bg-gray-900/40 modal-scrim"
      @click.self="$emit('close')"
    >
      <div class="w-full max-w-lg rounded-xl border border-line bg-white shadow-2xl overflow-hidden">
        <!-- Search Input -->
        <div class="flex items-center gap-2.5 border-b border-line-soft px-4 py-3">
          <Search class="h-4 w-4 text-brand shrink-0" />
          <input
            ref="inputRef"
            v-model="query"
            type="text"
            :placeholder="searchStudents ? 'Find a page or a student' : 'Find a page'"
            class="flex-1 border-0 p-0 focus:ring-0 text-sm text-gray-900 placeholder:text-gray-400 focus:outline-none"
            @keydown.down.prevent="move(1)"
            @keydown.up.prevent="move(-1)"
            @keydown.enter.prevent="selectCurrent"
            @keydown.esc.prevent="$emit('close')"
          />
          <kbd class="rounded border border-gray-200 bg-gray-50 px-1.5 py-0.5 text-3xs font-semibold text-gray-500">
            ESC
          </kbd>
        </div>

        <!-- Results -->
        <div class="max-h-80 overflow-y-auto p-2">
          <div v-if="!filtered.length" class="py-8 text-center text-xs text-gray-500">
            {{ searching ? 'Searching for' : 'Nothing found for' }} "{{ query }}".
          </div>
          <button
            v-for="(item, idx) in filtered"
            :key="item.to + item.label"
            type="button"
            @click="go(item)"
            @mouseenter="activeIdx = idx"
            class="w-full flex items-center justify-between gap-3 rounded-lg px-3 py-2 text-left transition"
            :class="idx === activeIdx ? 'bg-brand-soft text-brand' : 'text-gray-700 hover:bg-gray-50'"
          >
            <div class="flex items-center gap-3 min-w-0">
              <PersonAvatar v-if="item.person" :name="item.label" :size="28" />
              <div
                v-else
                class="h-7 w-7 rounded-md flex items-center justify-center shrink-0"
                :class="idx === activeIdx ? 'bg-brand text-white' : 'bg-gray-100 text-gray-600'"
              >
                <component :is="item.icon" class="h-3.5 w-3.5" />
              </div>
              <div class="min-w-0">
                <div class="text-xs font-semibold truncate">{{ item.label }}</div>
                <div v-if="item.description" class="text-2xs text-gray-500 truncate">{{ item.description }}</div>
              </div>
            </div>
            <span class="text-3xs font-medium text-gray-400 shrink-0">{{ item.person ? 'Student' : 'Page' }}</span>
          </button>
        </div>

        <!-- Footer hint -->
        <div class="flex items-center justify-between border-t border-line-soft bg-panel px-4 py-2 text-2xs text-gray-500">
          <span>Use ↑ ↓ to navigate · Enter to open</span>
          <span>Quick search</span>
        </div>
      </div>
    </div>
  </teleport>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Search } from 'lucide-vue-next'
import { portalCall } from '@/lib/api'
import PersonAvatar from '@/components/PersonAvatar.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  items: { type: Array, default: () => [] },
  searchStudents: { type: Boolean, default: false },
})

const emit = defineEmits(['close'])
const router = useRouter()
const query = ref('')
const activeIdx = ref(0)
const inputRef = ref(null)

// Students are fetched once per opening, then filtered while typing
const students = ref([])
const searching = ref(false)

async function loadStudents() {
  if (!props.searchStudents) return
  searching.value = true
  try {
    const res = await portalCall('get_academics_students')
    students.value = (res.students || []).map((s) => ({
      label: s.student_name,
      description: [s.name, s.student_email_id].filter(Boolean).join(' · '),
      to: `/admin/academics?student=${encodeURIComponent(s.name)}`,
      person: true,
    }))
  } catch {
    students.value = []
  } finally {
    searching.value = false
  }
}

const pages = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return props.items
  return props.items.filter(
    (i) =>
      i.label.toLowerCase().includes(q) ||
      (i.description || '').toLowerCase().includes(q) ||
      i.to.toLowerCase().includes(q)
  )
})

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (q.length < 2) return pages.value
  const people = students.value.filter((s) => `${s.label} ${s.description}`.toLowerCase().includes(q))
  return [...pages.value, ...people.slice(0, 8)]
})

watch(
  () => props.open,
  async (val) => {
    if (val) {
      query.value = ''
      activeIdx.value = 0
      loadStudents()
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
