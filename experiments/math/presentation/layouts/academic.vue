<script setup lang="ts">
import { computed } from 'vue'
import { useNav } from '@slidev/client'

const nav = useNav()

const frontmatter = computed<Record<string, unknown>>(() => {
  const value = nav.currentFrontmatter as unknown as { value?: Record<string, unknown> } | Record<string, unknown>
  return (value as { value?: Record<string, unknown> }).value ?? (value as Record<string, unknown>) ?? {}
})

const page = computed(() => {
  const value = nav.currentPage as unknown as { value?: number } | number
  const number = (value as { value?: number }).value ?? (value as number) ?? 1
  return String(number).padStart(2, '0')
})

const section = computed(() => String(frontmatter.value.section ?? ''))
const title = computed(() => String(frontmatter.value.title ?? ''))
const subtitle = computed(() => String(frontmatter.value.subtitle ?? ''))
</script>

<template>
  <div class="slidev-layout academic">
    <header class="academic-header">
      <div class="section-label">{{ section }}</div>
      <h1 v-if="title" class="slide-title">{{ title }}</h1>
      <p v-if="subtitle" class="slide-subtitle">{{ subtitle }}</p>
      <div class="header-rule" />
    </header>

    <main class="academic-main">
      <slot />
    </main>

    <footer class="academic-footer">
      <span class="footer-page">{{ page }}</span>
    </footer>
  </div>
</template>
