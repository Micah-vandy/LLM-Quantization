<script setup lang="ts">
import DimensionIcon from './DimensionIcon.vue'

const dimensions = [
  { icon: 'math', title: 'Mathematical accuracy', copy: 'MT-Bench math subset' },
  { icon: 'code', title: 'Code generation', copy: 'Execution-level correctness' },
  { icon: 'speed', title: 'Inference speed', copy: 'Latency and throughput' },
  { icon: 'memory', title: 'Memory & storage', copy: 'RAM, VRAM and disk footprint' },
] as const
</script>

<template>
  <div class="dimension-grid">
    <div v-for="item in dimensions" :key="item.title" class="dimension">
      <DimensionIcon :name="item.icon" />
      <div class="dimension-title">{{ item.title }}</div>
      <div class="dimension-copy">{{ item.copy }}</div>
    </div>
  </div>
</template>
