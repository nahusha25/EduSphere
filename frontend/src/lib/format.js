const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** "2026-12-09" -> "9 Dec 2026". Anything that is not a plain date is returned as it is. */
export function formatDate(value) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value || '')
  return m ? `${Number(m[3])} ${MONTHS[Number(m[2]) - 1]} ${m[1]}` : value || ''
}

/** plural(1, 'class') -> "1 class", plural(3, 'class') -> "3 classes" */
export function plural(count, noun) {
  const n = Number(count) || 0
  if (n === 1) return `1 ${noun}`
  return `${n.toLocaleString('en-IN')} ${noun}${/(s|sh|ch|x)$/.test(noun) ? 'es' : 's'}`
}

/** 1003000 -> "₹10.03L", for places too narrow for the full amount */
export function compactRupees(value) {
  const n = Number(value) || 0
  if (n >= 1e7) return `₹${+(n / 1e7).toFixed(2)}Cr`
  if (n >= 1e5) return `₹${+(n / 1e5).toFixed(2)}L`
  if (n >= 1e3) return `₹${+(n / 1e3).toFixed(1)}K`
  return `₹${n}`
}

/** Whole days from today to an ISO date; negative when it has passed. */
export function daysUntil(value) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value || '')
  if (!m) return null
  const now = new Date()
  return Math.round((Date.UTC(+m[1], m[2] - 1, +m[3]) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 864e5)
}
