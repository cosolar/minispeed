<template>
  <svg
    :width="width"
    :height="height"
    viewBox="0 0 100 32"
    preserveAspectRatio="none"
    class="spark"
  >
    <defs>
      <linearGradient :id="id" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0" :stop-color="color" stop-opacity="0.28" />
        <stop offset="1" :stop-color="color" stop-opacity="0" />
      </linearGradient>
    </defs>
    <path :d="area" :fill="`url(#${id})`" />
    <polyline
      :points="points"
      fill="none"
      :stroke="color"
      stroke-width="1.8"
      stroke-linecap="round"
      stroke-linejoin="round"
      vector-effect="non-scaling-stroke"
    />
  </svg>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  values: { type: Array, default: () => [] },
  color: { type: String, default: 'var(--brand-500)' },
  width: { type: Number, default: 92 },
  height: { type: Number, default: 34 }
})

const id = `spark-${Math.random().toString(36).slice(2, 8)}`

const normalized = computed(() => {
  const values = props.values.length ? props.values : [0, 0]
  const max = Math.max(...values, 1)
  const min = Math.min(...values, 0)
  const span = max - min || 1
  return values.map((value, index) => {
    const x = (index / Math.max(1, values.length - 1)) * 100
    const y = 30 - ((value - min) / span) * 26
    return [x, y]
  })
})

const points = computed(() =>
  normalized.value.map(([x, y]) => `${x.toFixed(2)},${y.toFixed(2)}`).join(' ')
)
const area = computed(() => {
  const line = normalized.value.map(([x, y]) => `${x.toFixed(2)} ${y.toFixed(2)}`).join(' L ')
  return `M 0 32 L ${line} L 100 32 Z`
})
</script>

<style scoped>
.spark {
  display: block;
  overflow: visible;
}
</style>
