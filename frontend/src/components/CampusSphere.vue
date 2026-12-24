<template>
  <canvas
    ref="canvas"
    class="block w-full h-full cursor-grab active:cursor-grabbing"
    style="touch-action: pan-y"
    aria-hidden="true"
    @pointerdown="grab"
    @pointermove="drag"
    @pointerup="release"
    @pointercancel="release"
  />
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

/**
 * Slowly turning dotted globe, the visual signature of the portal.
 * `labels` places named nodes round the equator; `active` turns that node to the front.
 */
const props = defineProps({
  labels: { type: Array, default: () => [] },
  active: { type: Number, default: -1 },
  density: { type: Number, default: 620 },
  glow: { type: Number, default: 1.15 },
})

const canvas = ref(null)
const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches
const TILT = 0.36

const dots = Array.from({ length: props.density }, (_, i) => {
  const y = 1 - (2 * (i + 0.5)) / props.density
  const r = Math.sqrt(1 - y * y)
  const a = i * Math.PI * (3 - Math.sqrt(5))
  return [Math.cos(a) * r, y, Math.sin(a) * r]
})

// Node 0 faces the viewer at angle 0; the rest are spread evenly round the globe
const nodeList = computed(() => props.labels.map((_, i) => {
  const lat = [0.12, -0.16, 0.2][i % 3]
  const a = Math.PI / 2 - (i * 2 * Math.PI) / props.labels.length
  return [Math.cos(a) * Math.cos(lat), -Math.sin(lat), Math.sin(a) * Math.cos(lat)]
}))

let angle = targetAngle(props.active) ?? 0
let frame = 0
let spin = 0.0016
let offset = 0
let held = null
let observer = null

function targetAngle(index) {
  return index >= 0 && props.labels.length ? (index * 2 * Math.PI) / props.labels.length : null
}

function grab(e) {
  held = e.clientX
  canvas.value.setPointerCapture(e.pointerId)
}
function drag(e) {
  if (held === null) return
  const move = (e.clientX - held) / 160
  held = e.clientX
  spin = -move
  if (props.active >= 0) offset -= move
  else angle -= move
  if (still) draw()
}
function release() {
  held = null
}

function project([x, y, z], cx, cy, r) {
  const x1 = x * Math.cos(angle) - z * Math.sin(angle)
  const z1 = x * Math.sin(angle) + z * Math.cos(angle)
  const y2 = y * Math.cos(TILT) - z1 * Math.sin(TILT)
  const z2 = y * Math.sin(TILT) + z1 * Math.cos(TILT)
  return [cx + x1 * r, cy + y2 * r, z2]
}

function arcPoint(a, b, t) {
  const p = a.map((v, i) => v * (1 - t) + b[i] * t)
  const len = Math.hypot(...p) || 1
  const lift = 1 + 0.2 * Math.sin(Math.PI * t)
  return p.map((v) => (v / len) * lift)
}

function draw(time = 0) {
  const nodes = nodeList.value
  const el = canvas.value
  if (!el) return
  const dpr = Math.min(window.devicePixelRatio || 1, 2)
  const w = el.clientWidth
  const h = el.clientHeight
  if (!w || !h) return
  if (el.width !== Math.round(w * dpr) || el.height !== Math.round(h * dpr)) {
    el.width = Math.round(w * dpr)
    el.height = Math.round(h * dpr)
  }
  const ctx = el.getContext('2d')
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.clearRect(0, 0, w, h)
  const r = Math.min(w, h) * 0.385
  const cx = w / 2
  const cy = h / 2

  const halo = ctx.createRadialGradient(cx - r * 0.3, cy - r * 0.35, r * 0.1, cx, cy, r * 1.28)
  halo.addColorStop(0, 'rgba(113, 135, 230, 0.42)')
  halo.addColorStop(0.72, 'rgba(43, 70, 201, 0.24)')
  halo.addColorStop(1, 'rgba(43, 70, 201, 0)')
  ctx.fillStyle = halo
  ctx.beginPath()
  ctx.arc(cx, cy, r * 1.28, 0, 7)
  ctx.fill()

  for (const d of dots) {
    const [x, y, z] = project(d, cx, cy, r)
    const depth = (z + 1) / 2
    ctx.globalAlpha = Math.min(1, (0.08 + depth * depth * 0.72) * props.glow)
    ctx.fillStyle = '#9FB2FF'
    ctx.beginPath()
    ctx.arc(x, y, (0.55 + depth * 1.05) * Math.min(r / 190 + 0.35, 2.1), 0, 7)
    ctx.fill()
  }

  nodes.forEach((n, i) => {
    const next = nodes[(i + 1) % nodes.length]
    const travel = (time / 2600 + i / nodes.length) % 1
    ctx.lineWidth = 1.4
    ctx.strokeStyle = '#FFB81C'
    let prev = null
    for (let s = 0; s <= 36; s++) {
      const p = project(arcPoint(n, next, s / 36), cx, cy, r)
      if (prev) {
        ctx.globalAlpha = 0.1 + Math.max(0, (p[2] + 1) / 2) * 0.55
        ctx.beginPath()
        ctx.moveTo(prev[0], prev[1])
        ctx.lineTo(p[0], p[1])
        ctx.stroke()
      }
      prev = p
    }
    const spark = project(arcPoint(n, next, travel), cx, cy, r)
    ctx.globalAlpha = 0.25 + Math.max(0, spark[2]) * 0.75
    ctx.fillStyle = '#FFFFFF'
    ctx.beginPath()
    ctx.arc(spark[0], spark[1], 2.2, 0, 7)
    ctx.fill()
  })

  nodes.forEach((n, i) => {
    const [x, y, z] = project(n, cx, cy, r)
    const isActive = i === props.active
    ctx.globalAlpha = 0.25 + Math.max(0, z) * 0.75
    ctx.fillStyle = '#FFB81C'
    if (isActive) {
      const pulse = still ? 0.5 : (time % 2200) / 2200
      ctx.globalAlpha = (1 - pulse) * 0.45
      ctx.beginPath()
      ctx.arc(x, y, 8 + pulse * 22, 0, 7)
      ctx.fill()
      ctx.globalAlpha = 1
    }
    ctx.beginPath()
    ctx.arc(x, y, isActive ? 7 : 4.5, 0, 7)
    ctx.fill()
    // Unselected names need room, so phones show the dots only
    if (isActive || (z > 0.1 && window.innerWidth >= 1024)) {
      ctx.globalAlpha = isActive ? 1 : 0.55 * z
      ctx.font = `600 ${isActive ? 15 : 12}px "Bricolage Grotesque", Inter, sans-serif`
      const tw = ctx.measureText(props.labels[i]).width
      // Keep the label inside the canvas on narrow screens
      const left = x + 30 + tw > Math.min(w, window.innerWidth - el.getBoundingClientRect().left) ? x - tw - 30 : x + 14
      if (isActive) {
        ctx.fillStyle = 'rgba(15, 24, 56, 0.82)'
        ctx.fillRect(left, y - 13, tw + 16, 26)
      }
      ctx.fillStyle = '#FFFFFF'
      ctx.textBaseline = 'middle'
      ctx.fillText(props.labels[i], left + 8, isActive ? y + 1 : y - 13)
    }
  })
  ctx.globalAlpha = 1
}

function tick(time) {
  const goal = targetAngle(props.active)
  if (goal === null) {
    if (held === null) {
      angle += spin
      spin += (0.0016 - spin) * 0.03
    }
  } else {
    // Shortest way round, then a gentle sway so it never freezes
    if (held === null) offset *= 0.95
    const sway = goal + offset + Math.sin(time / 2400) * 0.16
    const delta = Math.atan2(Math.sin(sway - angle), Math.cos(sway - angle))
    angle += delta * (held === null ? 0.045 : 0.4)
  }
  draw(time)
  frame = requestAnimationFrame(tick)
}

watch(
  () => props.active,
  (index) => {
    if (still) {
      angle = targetAngle(index) ?? angle
      draw()
    }
  }
)

onMounted(() => {
  if (still) {
    observer = new ResizeObserver(() => draw())
    observer.observe(canvas.value)
  } else {
    frame = requestAnimationFrame(tick)
  }
})

onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  observer?.disconnect()
})
</script>
