<script setup lang="ts">
import { computed } from 'vue'
import type { TrendChart } from './types'

const props = defineProps<{
  chart: TrendChart
}>()

const points = computed(() => {
  const values = props.chart.values
  const width = 226
  const height = 78
  const min = Math.min(...values) - 8
  const max = Math.max(...values) + 8
  const span = Math.max(max - min, 1)

  return values
    .map((value, index) => {
      const x = (index / Math.max(values.length - 1, 1)) * width
      const y = height - ((value - min) / span) * height
      return `${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(' ')
})
</script>

<template>
  <section class="trend-panel">
    <header class="trend-head">
      <strong>{{ chart.title }}</strong>
      <span>最大：<b class="hot">{{ chart.max }}</b></span>
      <span>最小：<b class="ok">{{ chart.min }}</b></span>
    </header>
    <div class="trend-plot">
      <svg viewBox="0 0 226 78" role="img" :aria-label="chart.title">
        <defs>
          <linearGradient :id="`line-${chart.title}`" x1="0" x2="1" y1="0" y2="0">
            <stop offset="0%" stop-color="#25b8ff" />
            <stop offset="100%" stop-color="#40f0d0" />
          </linearGradient>
        </defs>
        <g class="grid-lines">
          <line x1="0" x2="226" y1="18" y2="18" />
          <line x1="0" x2="226" y1="40" y2="40" />
          <line x1="0" x2="226" y1="62" y2="62" />
        </g>
        <polyline :points="points" :stroke="`url(#line-${chart.title})`" />
      </svg>
      <div class="trend-axis">
        <span v-for="label in chart.labels" :key="label">{{ label }}</span>
      </div>
    </div>
  </section>
</template>
