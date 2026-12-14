<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    src: string
    alt: string
    imgClass?: string
  }>(),
  { imgClass: '' },
)

const base = import.meta.env.BASE_URL || '/'
const url = computed(() => `${base.replace(/\/$/, '')}/${props.src.replace(/^\/+/, '')}`)
</script>

<template>
  <img :src="url" :alt="alt" :class="['asset-image', imgClass]" loading="eager" decoding="sync" />
</template>
