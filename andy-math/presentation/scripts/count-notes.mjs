#!/usr/bin/env node
/** Estimate the spoken length of the main slide notes. */
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const ROOT = join(HERE, '..')
const text = readFileSync(join(ROOT, 'slides.md'), 'utf8')
const comments = [...text.matchAll(/<!--([\s\S]*?)-->/g)].map((match) => match[1].trim())
const main = comments.slice(0, 10)

let total = 0
main.forEach((note, index) => {
  const words = note
    .replace(/^.*?seconds\./s, '')
    .replace(/[#*_>`]/g, ' ')
    .split(/\s+/)
    .filter(Boolean).length
  total += words
  console.log(`Slide ${index + 1}: ${words} words`)
})
console.log(`Main notes: ${total} words across 10 slides`)
console.log(`Estimated speaking time at 145 wpm: ${(total / 145 * 60).toFixed(0)} seconds`)
if (total < 360 || total > 560) {
  console.error('count-notes: expected roughly 360–560 words for the math section')
  process.exit(1)
}
