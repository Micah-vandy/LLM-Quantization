<script setup lang="ts">
import ModelLabel from './ModelLabel.vue'

const models = [
  { name: 'FP16', size: '6.18 GB', accuracy: '90%', best: false },
  { name: 'Q8', size: '3.29 GB', accuracy: '70%', best: false },
  { name: 'Q6', size: '2.54 GB', accuracy: '70%', best: false },
  { name: 'Q4', size: '1.93 GB', accuracy: '70%', best: true },
  { name: 'Q2', size: '1.27 GB', accuracy: '0%', best: false },
]
</script>

<template>
  <div class="conclusion-summary">
    <div class="section-label">Model comparison</div>
    <div class="conclusion-head">
      <span>Model</span>
      <span>File size</span>
      <span>Accuracy</span>
    </div>
    <div
      v-for="model in models"
      :key="model.name"
      :class="['conclusion-row', { 'is-best': model.best }]"
    >
      <div class="conclusion-name">
        <ModelLabel :name="model.name" />
        <span v-if="model.best" class="best-tag">Best trade-off</span>
      </div>
      <span class="mono conclusion-value">{{ model.size }}</span>
      <span class="mono conclusion-value">{{ model.accuracy }}</span>
    </div>
  </div>
</template>
