<script setup lang="ts">
import ModelLabel from './ModelLabel.vue'

const models = [
  { name: 'FP16', size: 6.18, color: '#5E7FA6', baseline: true },
  { name: 'Q8', size: 3.29, color: '#809FBD', baseline: false },
  { name: 'Q6', size: 2.54, color: '#87BFCD', baseline: false },
  { name: 'Q4', size: 1.93, color: '#A2BB8B', baseline: false },
  { name: 'Q2', size: 1.27, color: '#BD606A', baseline: false },
]
const max = Math.max(...models.map((model) => model.size))
</script>

<template>
  <div class="size-chart" role="img" aria-label="Nominal model file sizes: FP16 6.18 GB, Q8 3.29 GB, Q6 2.54 GB, Q4 1.93 GB, Q2 1.27 GB">
    <div v-for="model in models" :key="model.name" class="size-row">
      <div class="size-name">
        <ModelLabel :name="model.name" />
        <span v-if="model.baseline" class="baseline">baseline</span>
      </div>
      <div class="size-track">
        <div class="size-bar" :style="{ width: `${(model.size / max) * 100}%`, background: model.color }" />
      </div>
      <div class="size-value mono">{{ model.size.toFixed(2) }} GB</div>
    </div>
  </div>
</template>

<style scoped>
.size-chart {
  display: flex;
  flex-direction: column;
  gap: 18px;
  width: 100%;
}

.size-row {
  display: grid;
  grid-template-columns: 104px minmax(0, 1fr) 78px;
  align-items: center;
  gap: 14px;
  min-height: 62px;
}

.size-name {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.baseline {
  color: var(--muted);
  font-size: 9px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  padding-left: 15px;
}

.size-track {
  height: 22px;
  background: #EEF2F5;
  border-bottom: 1px solid var(--border);
}

.size-bar {
  height: 100%;
  min-width: 2px;
}

.size-value {
  color: var(--heading);
  font-size: 15px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
</style>
