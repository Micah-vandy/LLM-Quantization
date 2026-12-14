<script setup lang="ts">
const props = defineProps<{ name: string }>()
const slug = props.name.toLowerCase()
</script>

<template>
  <span :class="['model-label', `model-${slug}`]"><span class="model-dot" />{{ name }}</span>
</template>
