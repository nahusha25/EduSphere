import { onBeforeUnmount, onMounted, ref } from 'vue'

/** Width of an element in pixels, kept up to date as it is resized. */
export function useWidth(el, initial = 480) {
  const width = ref(initial)
  let observer = null
  onMounted(() => {
    observer = new ResizeObserver(([entry]) => {
      if (entry.contentRect.width) width.value = Math.round(entry.contentRect.width)
    })
    observer.observe(el.value)
  })
  onBeforeUnmount(() => observer?.disconnect())
  return width
}
