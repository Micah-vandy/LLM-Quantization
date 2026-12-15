<script setup lang="ts">
withDefaults(defineProps<{ text: string; refs?: string }>(), { refs: '' })
</script>

<template>
  <div class="source-note">
    {{ text }}<template v-if="refs"> <span class="refs">[{{ refs }}]</span></template>
  </div>
</template>
