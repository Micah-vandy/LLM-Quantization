<script setup lang="ts">
type IconName =
  | 'list'
  | 'turns'
  | 'thermometer'
  | 'window'
  | 'output'
  | 'cpu'
  | 'gpu'
  | 'ram'
  | 'os'
  | 'check'
  | 'flag'

withDefaults(defineProps<{ name: IconName }>(), { name: 'list' })
</script>

<template>
  <svg class="parameter-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <template v-if="name === 'list'">
      <path d="M9 6h11M9 12h11M9 18h11" />
      <circle cx="4.5" cy="6" r="1.2" fill="currentColor" stroke="none" />
      <circle cx="4.5" cy="12" r="1.2" fill="currentColor" stroke="none" />
      <circle cx="4.5" cy="18" r="1.2" fill="currentColor" stroke="none" />
    </template>
    <template v-else-if="name === 'turns'">
      <path d="M4 8h12l-3-3M20 16H8l3 3" />
    </template>
    <template v-else-if="name === 'thermometer'">
      <path d="M10 14V5a2 2 0 0 1 4 0v9a4 4 0 1 1-4 0Z" />
      <path d="M12 9v7" />
    </template>
    <template v-else-if="name === 'window'">
      <rect x="3" y="5" width="18" height="14" rx="1" />
      <path d="M3 9h18M7 7h.01M10 7h.01" />
    </template>
    <template v-else-if="name === 'output'">
      <path d="M4 12h12M12 7l5 5-5 5M20 5v14" />
    </template>
    <template v-else-if="name === 'cpu'">
      <rect x="7" y="7" width="10" height="10" rx="1" />
      <path d="M9 7V4.5M12 7V4.5M15 7V4.5M9 19.5V17M12 19.5V17M15 19.5V17M3.5 9H7M3.5 12H7M3.5 15H7M17 9h3.5M17 12h3.5M17 15h3.5" />
    </template>
    <template v-else-if="name === 'gpu'">
      <rect x="3" y="6" width="18" height="12" rx="1" />
      <circle cx="9" cy="12" r="2" />
      <circle cx="15" cy="12" r="2" />
      <path d="M7 18v2M12 18v2M17 18v2" />
    </template>
    <template v-else-if="name === 'ram'">
      <rect x="4" y="8" width="16" height="8" rx="1" />
      <path d="M7 8V5M10.5 8V5M14 8V5M17.5 8V5M7 16v3M10.5 16v3M14 16v3M17.5 16v3" />
    </template>
    <template v-else-if="name === 'check'">
      <path d="M4.5 12.5 10 18 19.5 7" />
    </template>
    <template v-else-if="name === 'flag'">
      <path d="M6 21V4M6 4h11l-2 4 2 4H6" />
    </template>
    <template v-else>
      <rect x="3" y="4" width="18" height="16" rx="1" />
      <path d="m7 9 3 3-3 3M13 15h4" />
    </template>
  </svg>
</template>
