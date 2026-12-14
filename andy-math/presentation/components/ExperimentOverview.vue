<script setup lang="ts">
import DimensionIcon from './DimensionIcon.vue'

const formats = [
  { name: 'FP16', color: '#5E7FA6' },
  { name: 'Q8', color: '#809FBD' },
  { name: 'Q6', color: '#87BFCD' },
  { name: 'Q4', color: '#A2BB8B' },
  { name: 'Q2', color: '#BD606A' },
]

const experiments = [
  {
    icon: 'math',
    title: 'Mathematical accuracy',
    question: 'Whether lower precision changes mathematical correctness.',
    owner: 'Andrew',
    current: false,
  },
  {
    icon: 'code',
    title: 'Code generation',
    question: 'Whether generated code still executes correctly.',
    owner: 'Person 2',
    current: false,
  },
  {
    icon: 'speed',
    title: 'Inference speed',
    question: 'How precision changes generation latency and throughput.',
    owner: 'Person 3',
    current: false,
  },
  {
    icon: 'memory',
    title: 'Memory & storage',
    question: 'How precision changes RAM, VRAM and storage.',
    owner: 'Person 4',
    current: false,
  },
] as const
</script>

<template>
  <div class="experiment-overview">
    <div class="overview-model">
      <DimensionIcon name="memory" class="overview-chip" />
      <div class="overview-model-name">Qwen2.5 3B Instruct</div>
      <div class="overview-formats">
        <span v-for="format in formats" :key="format.name" class="overview-format">
          <span class="format-dot" :style="{ background: format.color }" />
          {{ format.name }}
        </span>
      </div>
    </div>

    <div class="experiment-grid">
      <div v-for="experiment in experiments" :key="experiment.title" :class="['experiment', { 'is-current': experiment.current }]">
        <DimensionIcon :name="experiment.icon" class="experiment-icon" />
        <div class="experiment-copy">
          <div class="experiment-title">{{ experiment.title }}</div>
          <div class="experiment-question">{{ experiment.question }}</div>
          <div class="experiment-owner">{{ experiment.owner }}</div>
        </div>
      </div>
    </div>
  </div>
</template>
