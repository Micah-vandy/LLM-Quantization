<script setup lang="ts">
withDefaults(
  defineProps<{
    value: string
    label: string
    tone?: 'accent' | 'positive' | 'negative' | 'warning'
    note?: string
  }>(),
  { tone: 'accent', note: '' },
)
</script>

<template>
  <div :class="['number-callout', `tone-${tone}`]">
    <div class="value">{{ value }}</div>
    <div class="label">{{ label }}</div>
    <div v-if="note" class="metric-note">{{ note }}</div>
  </div>
</template>
