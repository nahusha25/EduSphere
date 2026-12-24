import { onBeforeUnmount, ref } from 'vue'

/** "9:05:00" or "09:05" -> minutes after midnight */
export function toMinutes(time) {
  const [h, m] = String(time || '0:0').split(':').map(Number)
  return h * 60 + (m || 0)
}

export function minutesNow() {
  const d = new Date()
  return d.getHours() * 60 + d.getMinutes()
}

/** Minutes after midnight, refreshed while the component is on screen. */
export function useMinutesNow() {
  const now = ref(minutesNow())
  const timer = setInterval(() => (now.value = minutesNow()), 15000)
  onBeforeUnmount(() => clearInterval(timer))
  return now
}

export function duration(minutes) {
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  return h ? `${h} h${m ? ` ${m} min` : ''}` : `${m} min`
}
