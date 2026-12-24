<template>
  <div v-if="request" class="fixed inset-0 z-50 bg-slate-900/50 modal-scrim flex items-center justify-center p-4 print:hidden">
    <form
      class="bg-white rounded-xl max-w-md w-full p-6 shadow-xl border border-line"
      @submit.prevent="$emit('confirm', remark.trim())"
    >
      <h3 class="text-base font-bold text-gray-900">Reject Leave Request</h3>
      <p class="text-xs text-gray-500 mt-1">
        {{ request.student_name }} · {{ request.from_date }} → {{ request.to_date }}
      </p>
      <div class="mt-4 text-xs">
        <label for="reject-remark" class="block font-semibold text-gray-600 mb-1">Reason (shown to the student)</label>
        <textarea
          id="reject-remark"
          v-model="remark"
          rows="3"
          maxlength="500"
          placeholder="Optional"
          class="odoo-input !text-xs"
        />
      </div>
      <div class="mt-5 flex justify-end gap-2">
        <button type="button" @click="$emit('close')" class="odoo-btn-secondary">Cancel</button>
        <button
          type="submit"
          :disabled="busy"
          class="rounded-md bg-rose-600 hover:bg-rose-700 disabled:opacity-50 px-3 py-1.5 text-xs font-semibold text-white transition"
        >
          {{ busy ? 'Rejecting...' : 'Reject Request' }}
        </button>
      </div>
    </form>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'

const props = defineProps({
  request: { type: Object, default: null },
  busy: { type: Boolean, default: false },
})
defineEmits(['close', 'confirm'])

const remark = ref('')
watch(
  () => props.request,
  () => {
    remark.value = ''
  }
)
</script>
