<script setup lang="ts">
withDefaults(defineProps<{ name: 'math' | 'code' | 'speed' | 'memory' }>(), { name: 'math' })
</script>

<template>
  <svg class="dimension-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <template v-if="name === 'math'">
      <rect x="4" y="3.5" width="16" height="17" rx="1.5" />
      <path d="M7.5 7.5h4M7.5 11.5h4M7.5 15.5h4M15 8.2v2.6M13.7 9.5h2.6" />
    </template>
    <template v-else-if="name === 'code'">
      <path d="M9 7 4 12l5 5M15 7l5 5-5 5M13.5 4.5l-3 15" />
    </template>
    <template v-else-if="name === 'speed'">
      <circle cx="12" cy="13" r="7" />
      <path d="M12 13V8.5M12 13l3 2M9.5 4h5M12 4v2" />
    </template>
    <template v-else>
      <rect x="6" y="7" width="12" height="10" rx="1" />
      <path d="M9 7V4.5M12 7V4.5M15 7V4.5M9 19.5V17M12 19.5V17M15 19.5V17M3.5 10H6M3.5 14H6M18 10h2.5M18 14h2.5" />
    </template>
  </svg>
</template>
