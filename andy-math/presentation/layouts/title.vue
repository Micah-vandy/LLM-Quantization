<script setup lang="ts">
import { computed } from 'vue'
import { useNav } from '@slidev/client'

const nav = useNav()

const frontmatter = computed<Record<string, unknown>>(() => {
  const value = nav.currentFrontmatter as unknown as { value?: Record<string, unknown> } | Record<string, unknown>
  return (value as { value?: Record<string, unknown> }).value ?? (value as Record<string, unknown>) ?? {}
})

const title = computed(() => String(frontmatter.value.title ?? ''))
const subtitle = computed(() => String(frontmatter.value.subtitle ?? ''))
const authors = computed(() => String(frontmatter.value.authors ?? ''))
const date = computed(() => String(frontmatter.value.date ?? ''))
</script>

<template>
  <div class="slidev-layout title-slide">
    <div class="title-main">
      <h1>{{ title }}</h1>
      <p class="subtitle">{{ subtitle }}</p>
      <div class="title-rule" />
    </div>

    <slot />

    <div class="title-authors">
      <span class="names">{{ authors }}</span>
      <span class="date">{{ date }}</span>
    </div>
  </div>
</template>
