#!/usr/bin/env node
/**
 * Verify that the presentation is built from the authoritative final math run.
 * Fails loudly if the committed scores change or stale preliminary values leak
 * into the slide source.
 */
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const ROOT = join(HERE, '..')
const MATH = join(ROOT, '..', 'math')
const errors = []
const notes = []

const fail = (message) => errors.push(message)
const csv = (name) => {
  const lines = readFileSync(join(MATH, 'results', name), 'utf8').trim().split(/\r?\n/)
  const headers = lines.shift().split(',')
  return lines.map((line) => Object.fromEntries(line.split(',').map((value, index) => [headers[index], value])))
}

const summary = Object.fromEntries(csv('summary.csv').map((row) => [row.model, row]))
const paired = Object.fromEntries(csv('paired_fp16.csv').map((row) => [row.model, row]))
const conditional = Object.fromEntries(csv('turn2_conditional.csv').map((row) => [row.model, row]))
const environment = JSON.parse(readFileSync(join(MATH, 'results', 'environment.json'), 'utf8'))
const run = environment['math-20261212']
if (!run) fail('run math-20261212 is missing from environment.json')

const tags = {
  FP16: 'qwen2.5:3b-instruct-fp16',
  Q8: 'qwen2.5:3b-instruct-q8_0',
  Q6: 'qwen2.5:3b-instruct-q6_K',
  Q4: 'qwen2.5:3b-instruct-q4_K_M',
  Q2: 'qwen2.5:3b-instruct-q2_K',
}

const expected = {
  FP16: { correct: '18', accuracy_pct: '90.0', turn1_pct: '100.0', turn2_pct: '80.0' },
  Q8: { correct: '14', accuracy_pct: '70.0', turn1_pct: '90.0', turn2_pct: '50.0' },
  Q6: { correct: '14', accuracy_pct: '70.0', turn1_pct: '100.0', turn2_pct: '40.0' },
  Q4: { correct: '14', accuracy_pct: '70.0', turn1_pct: '80.0', turn2_pct: '60.0' },
  Q2: { correct: '0', accuracy_pct: '0.0', turn1_pct: '0.0', turn2_pct: '0.0' },
}

for (const [label, tag] of Object.entries(tags)) {
  const row = summary[tag]
  if (!row) {
    fail(`summary.csv is missing ${tag}`)
    continue
  }
  for (const [field, value] of Object.entries(expected[label])) {
    if (row[field] !== value) fail(`summary.csv ${label}.${field}: expected ${value}, got ${row[field]}`)
  }
}

for (const label of ['Q8', 'Q6', 'Q4']) {
  const row = paired[tags[label]]
  if (!row) fail(`paired_fp16.csv is missing ${tags[label]}`)
  else if (row.only_fp16 !== '4' || row.both !== '14' || row.only_variant !== '0' || row.neither !== '2') {
    fail(`paired_fp16.csv ${label}: expected 14/4/0/2, got ${row.both}/${row.only_fp16}/${row.only_variant}/${row.neither}`)
  }
}
if (paired[tags.Q2]?.only_fp16 !== '18' || paired[tags.Q2]?.both !== '0' || paired[tags.Q2]?.neither !== '2') {
  fail('paired_fp16.csv Q2: expected 0 both, 18 only FP16, 2 neither')
}

const conditionalExpected = {
  FP16: ['8', '2', '0', '0'],
  Q8: ['5', '4', '0', '1'],
  Q6: ['4', '6', '0', '0'],
  Q4: ['5', '3', '1', '1'],
  Q2: ['0', '0', '0', '10'],
}
for (const [label, values] of Object.entries(conditionalExpected)) {
  const row = conditional[tags[label]]
  if (!row) {
    fail(`turn2_conditional.csv is missing ${tags[label]}`)
    continue
  }
  const actual = [
    row.turn1_correct_turn2_correct,
    row.turn1_correct_turn2_incorrect,
    row.turn1_incorrect_turn2_correct,
    row.turn1_incorrect_turn2_incorrect,
  ]
  if (actual.join('/') !== values.join('/')) {
    fail(`turn2_conditional.csv ${label}: expected ${values.join('/')}, got ${actual.join('/')}`)
  }
}

if (run) {
  if (run.config?.values?.options?.num_ctx !== 8192) fail('environment num_ctx is not 8192')
  if (run.config?.values?.options?.num_predict !== 4096) fail('environment num_predict is not 4096')
  if (run.config?.values?.options?.num_gpu !== 99) fail('environment num_gpu is not 99')
  for (const [label, tag] of Object.entries(tags)) {
    const runtime = run.runtime?.[tag]
    if (!runtime) fail(`environment runtime missing ${label}`)
    else if (runtime.size !== runtime.size_vram) fail(`environment runtime ${label} is not 100% GPU-resident`)
    else if (runtime.context_length !== 8192) fail(`environment runtime ${label} context is not 8192`)
  }
}

const raw = readFileSync(join(MATH, 'results', 'raw_responses.jsonl'), 'utf8')
  .trim()
  .split(/\r?\n/)
  .map((line) => JSON.parse(line))
if (raw.length !== 100) fail(`raw_responses.jsonl has ${raw.length} records, expected 100`)
const aborted = raw.filter((record) => record.status === 'aborted')
const ok = raw.filter((record) => record.status === 'ok')
if (ok.length !== 80) fail(`raw responses has ${ok.length} normal records, expected 80`)
if (aborted.length !== 20) fail(`raw responses has ${aborted.length} aborts, expected 20`)
if (raw.some((record) => record.model === tags.Q2 && record.status !== 'aborted')) {
  fail('Q2 has a non-aborted record')
}
if (raw.some((record) => record.status === 'ok' && record.done_reason === 'length')) {
  fail('a functioning response still hit the output limit')
}

const requiredAssets = [
  'public/figures/accuracy_by_model.svg',
  'public/figures/turn_accuracy.svg',
  'public/figures/paired_fp16.svg',
  'public/figures/accuracy_vs_size.svg',
  'public/figures/correctness_heatmap.svg',
  'public/diagrams/quantization.svg',
  'public/diagrams/conversation-workflow.svg',
  'public/diagrams/circumcircle.svg',
  'public/diagrams/number-line.svg',
  'public/diagrams/bus-passengers.svg',
]
for (const relative of requiredAssets) {
  if (!existsSync(join(ROOT, relative))) fail(`missing asset ${relative}`)
}

const manifest = JSON.parse(readFileSync(join(ROOT, 'public', 'figures', 'manifest.json'), 'utf8'))
if (manifest.run_id !== 'math-20261212') fail('figure manifest run id is not math-20261212')

const slideFiles = [join(ROOT, 'slides.md')]
if (existsSync(join(ROOT, 'sections'))) {
  for (const name of readdirSync(join(ROOT, 'sections'))) {
    if (name.endsWith('.md') && !name.startsWith('_')) slideFiles.push(join(ROOT, 'sections', name))
  }
}
const forbidden = ['85%', '17/20', '59/100', '1024', '17-abort', '3-degenerate', 'math-20261211', '/home/andy']
for (const file of slideFiles) {
  const text = readFileSync(file, 'utf8')
  for (const word of forbidden) {
    if (text.includes(word)) fail(`${file} contains stale or non-portable text: ${word}`)
  }
  for (const match of text.matchAll(/src="([^"]+)"/g)) {
    const source = match[1]
    if (source.startsWith('figures/') || source.startsWith('diagrams/')) {
      if (!existsSync(join(ROOT, 'public', source))) fail(`${file} references missing public asset ${source}`)
    }
  }
}
const slidesText = readFileSync(join(ROOT, 'slides.md'), 'utf8')
for (const word of ['90%', '70%', 'math-20261212', 'provisional']) {
  if (!slidesText.includes(word)) fail(`slides.md is missing expected text: ${word}`)
}

if (errors.length) {
  console.error(`verify-results: ${errors.length} error(s)`)
  for (const error of errors) console.error(`  - ${error}`)
  process.exit(1)
}

console.log('verify-results: passed')
console.log('  run: math-20261212')
console.log('  scores: FP16 18/20, Q8 14/20, Q6 14/20, Q4 14/20, Q2 0/20')
console.log('  records: 100 (80 normal, 20 Q2 aborts)')
console.log('  runtime: 5/5 fully GPU-resident at 8192 context')
console.log(`  assets: ${requiredAssets.length} required figures/diagrams present`)
for (const note of notes) console.log(`  note: ${note}`)
