<script setup lang="ts">
import AssetImage from './AssetImage.vue'
import SourceNote from './SourceNote.vue'

withDefaults(
  defineProps<{
    src: string
    alt: string
    caption?: string
    source?: string
    refs?: string
    height?: string
    figureClass?: string
  }>(),
  { caption: '', source: '', refs: '', height: '', figureClass: '' },
)
</script>

<template>
  <figure :class="['figure-frame', figureClass]">
    <div :class="['figure-canvas', { 'has-height': Boolean(height) }]" :style="height ? { height } : undefined">
      <AssetImage :src="src" :alt="alt" />
    </div>
    <figcaption v-if="caption" class="figure-caption">{{ caption }}</figcaption>
    <div v-if="source" class="figure-source">
      <SourceNote :text="source" :refs="refs" />
    </div>
  </figure>
</template>
