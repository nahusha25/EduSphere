import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useToastStore = defineStore('edu-toast', () => {
  const toasts = ref([])
  let nextId = 1

  function push({ title = '', message = '', type = 'success', duration = 3800 } = {}) {
    const id = nextId++
    toasts.value.push({ id, title, message, type })
    if (duration > 0) {
      setTimeout(() => dismiss(id), duration)
    }
    return id
  }

  function success(message, title = 'Saved') {
    return push({ title, message, type: 'success' })
  }

  function error(message, title = 'Error') {
    return push({ title, message, type: 'danger', duration: 5000 })
  }

  function info(message, title = 'Info') {
    return push({ title, message, type: 'info' })
  }

  function warning(message, title = 'Notice') {
    return push({ title, message, type: 'warning', duration: 4500 })
  }

  function dismiss(id) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  return { toasts, push, success, error, info, warning, dismiss }
})
