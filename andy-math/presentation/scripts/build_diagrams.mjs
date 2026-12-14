#!/usr/bin/env node
/**
 * Generate the custom SVG diagrams used by the Slidev deck.
 *
 * The geometry is computed from the actual mathematical values, not drawn by
 * hand. Outputs live in presentation/public/diagrams and can be regenerated
 * with `pnpm diagrams`.
 */
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const ROOT = join(HERE, '..')
const OUT = join(ROOT, 'public', 'diagrams')
mkdirSync(OUT, { recursive: true })

const C = {
  bg: '#FFFFFF',
  paper: '#FAFAF7',
  heading: '#20354B',
  body: '#334155',
  muted: '#64748B',
  accent: '#5E7FA6',
  accentPale: '#EAF0F6',
  border: '#DCE2E8',
  grid: '#E8ECF0',
  positive: '#6B9060',
  positivePale: '#EDF3E9',
  negative: '#BD606A',
  warning: '#D49A50',
  warningPale: '#FBF1E4',
}

const font = "font-family=\"'IBM Plex Sans', system-ui, sans-serif\""
const mono = "font-family=\"'IBM Plex Mono', monospace\""

const svg = (width, height, title, body, { background = true } = {}) => `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}" role="img" aria-labelledby="title">
  <title id="title">${title}</title>
  ${background ? `<rect width="${width}" height="${height}" fill="${C.bg}"/>` : ''}
  ${body}
</svg>
`

const escapeXml = (value) => String(value).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

const text = (x, y, value, { size = 18, fill = C.body, weight = 400, anchor = 'start', family = font } = {}) =>
  `<text x="${x}" y="${y}" fill="${fill}" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}" ${family}>${escapeXml(value)}</text>`

const line = (x1, y1, x2, y2, { stroke = C.border, width = 1.5, dash = '' } = {}) =>
  `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${stroke}" stroke-width="${width}"${dash ? ` stroke-dasharray="${dash}"` : ''}/>`

const rect = (x, y, width, height, { fill = 'none', stroke = C.border, radius = 0, strokeWidth = 1.5 } = {}) =>
  `<rect x="${x}" y="${y}" width="${width}" height="${height}" rx="${radius}" fill="${fill}" stroke="${stroke}" stroke-width="${strokeWidth}"/>`

const arrowDefs = `<defs><marker id="arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="${C.accent}"/></marker></defs>`

// 1. Quantization approximation.
{
  const high = ['0.837291', '-0.192847', '0.381729']
  const low = ['0.84', '-0.19', '0.38']
  const values = (items, y, color) =>
    items.map((value, index) => text(500, y + index * 36, value, { size: 25, fill: color, anchor: 'end', family: mono })).join('')
  const body = `
    ${rect(60, 40, 480, 158, { fill: C.accentPale, stroke: C.border })}
    ${text(84, 72, 'Higher-precision weights', { size: 17, fill: C.muted, weight: 600 })}
    ${values(high, 112, C.heading)}
    ${line(300, 210, 300, 286, { stroke: C.accent, width: 2.2 })}
    <path d="M 300 298 L 292 282 L 308 282 Z" fill="${C.accent}"/>
    ${text(322, 222, 'Lower-precision approximation', { size: 15, fill: C.accent, weight: 600 })}
    ${rect(60, 300, 480, 160, { fill: C.positivePale, stroke: C.border })}
    ${text(84, 332, 'Lower-precision representation', { size: 17, fill: C.muted, weight: 600 })}
    ${values(low, 368, C.positive)}
    ${line(312, 250, 622, 250, { stroke: C.accent, width: 1.8 })}
    <path d="M 634 250 L 618 243 L 618 257 Z" fill="${C.accent}"/>
    ${rect(640, 190, 220, 120, { fill: C.accentPale, stroke: C.accent, strokeWidth: 1.8 })}
    ${text(662, 225, 'Parameters', { size: 20, fill: C.heading, weight: 600 })}
    ${text(662, 252, 'stay the same', { size: 17, fill: C.body })}
    <path d="M 662 286 l 6 6 12 -14" fill="none" stroke="${C.positive}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
  `
  writeFileSync(join(OUT, 'quantization.svg'), svg(900, 520, 'Illustrative weight quantization with unchanged parameter count', body, { background: false }))
}

// 2. Conversation workflow.
{
  const steps = [
    ['Fresh conversation', 'Empty history'],
    ['Question 1', 'Original benchmark text'],
    ['Actual model response', 'Saved and appended'],
    ['Follow-up question', 'Uses the actual answer'],
    ['Response evaluation', 'Binary score vs frozen key'],
  ]
  const x0 = 24
  const gap = 34
  const width = 258
  const body = []
  body.push(arrowDefs)
  steps.forEach(([title, sub], index) => {
    const x = x0 + index * (width + gap)
    const highlight = index === 2
    body.push(rect(x, 64, width, 104, {
      fill: highlight ? C.accentPale : C.bg,
      stroke: highlight ? C.accent : C.border,
      strokeWidth: highlight ? 2.2 : 1.4,
    }))
    body.push(text(x + 18, 96, `${index + 1}`, { size: 13, fill: highlight ? C.accent : C.muted, weight: 700, family: mono }))
    body.push(text(x + 18, 124, title, { size: 19, fill: C.heading, weight: highlight ? 700 : 600 }))
    body.push(text(x + 18, 150, sub, { size: 13, fill: C.muted }))
    if (index < steps.length - 1) {
      body.push(line(x + width + 6, 116, x + width + gap - 8, 116, { stroke: C.accent, width: 1.8 }))
      body.push(`<path d="M ${x + width + gap - 8} 116 L ${x + width + gap - 18} 110 L ${x + width + gap - 18} 122 Z" fill="${C.accent}"/>`)
    }
  })
  body.push(line(48, 214, 1436, 214, { stroke: C.border, width: 1.2, dash: '5 6' }))
  body.push(text(48, 242, 'Frozen answer key — used only for grading; it never enters the model context.', { size: 14, fill: C.muted }))
  writeFileSync(join(OUT, 'conversation-workflow.svg'), svg(1500, 270, 'Conversation workflow', body.join('\n')))
}

// 3. Circumcircle geometry. Equal scale on both axes.
{
  const xmin = -2
  const xmax = 4
  const ymin = -1
  const ymax = 4.5
  const scale = 80
  const left = 70
  const bottom = 490
  const px = (x) => left + (x - xmin) * scale
  const py = (y) => bottom - (y - ymin) * scale
  const A = [0, 0]
  const B = [-1, 1]
  const Cc = [3, 3]
  const O = [1, 2]
  const radius = Math.sqrt(5) * scale
  const body = []
  body.push(arrowDefs)
  // Grid.
  for (let x = xmin; x <= xmax; x += 1) {
    body.push(line(px(x), py(ymin), px(x), py(ymax), { stroke: C.grid, width: 1 }))
  }
  for (let y = Math.ceil(ymin); y <= ymax; y += 1) {
    body.push(line(px(xmin), py(y), px(xmax), py(y), { stroke: C.grid, width: 1 }))
  }
  // Axes.
  body.push(line(px(xmin), py(0), px(xmax) + 22, py(0), { stroke: C.heading, width: 1.7 }))
  body.push(`<path d="M ${px(xmax) + 30} ${py(0)} L ${px(xmax) + 18} ${py(0) - 6} L ${px(xmax) + 18} ${py(0) + 6} Z" fill="${C.heading}"/>`)
  body.push(line(px(0), py(ymin), px(0), py(ymax) - 22, { stroke: C.heading, width: 1.7 }))
  body.push(`<path d="M ${px(0)} ${py(ymax) - 30} L ${px(0) - 6} ${py(ymax) - 18} L ${px(0) + 6} ${py(ymax) - 18} Z" fill="${C.heading}"/>`)
  // Ticks and labels.
  for (let x = xmin; x <= xmax; x += 1) {
    if (x === 0) continue
    body.push(line(px(x), py(0) - 5, px(x), py(0) + 5, { stroke: C.heading, width: 1.2 }))
    body.push(text(px(x), py(0) + 26, `${x}`, { size: 16, fill: C.muted, anchor: 'middle', family: mono }))
  }
  for (let y = Math.ceil(ymin); y <= ymax; y += 1) {
    if (y === 0) continue
    body.push(line(px(0) - 5, py(y), px(0) + 5, py(y), { stroke: C.heading, width: 1.2 }))
    body.push(text(px(0) - 12, py(y) + 5, `${y}`, { size: 16, fill: C.muted, anchor: 'end', family: mono }))
  }
  // Triangle.
  body.push(`<polygon points="${px(A[0])},${py(A[1])} ${px(B[0])},${py(B[1])} ${px(Cc[0])},${py(Cc[1])}" fill="${C.accent}" fill-opacity="0.16" stroke="${C.accent}" stroke-width="2.4"/>`)
  // Circumcircle.
  body.push(`<circle cx="${px(O[0])}" cy="${py(O[1])}" r="${radius.toFixed(2)}" fill="none" stroke="${C.accent}" stroke-width="2.4"/>`)
  // Radius.
  body.push(line(px(O[0]), py(O[1]), px(Cc[0]), py(Cc[1]), { stroke: C.accent, width: 1.4, dash: '5 5' }))
  body.push(text((px(O[0]) + px(Cc[0])) / 2 + 10, (py(O[1]) + py(Cc[1])) / 2 - 8, 'R = √5', { size: 16, fill: C.accent, weight: 600, family: mono }))
  // Center.
  body.push(`<circle cx="${px(O[0])}" cy="${py(O[1])}" r="4.5" fill="${C.heading}"/>`)
  body.push(text(px(O[0]) + 10, py(O[1]) - 10, 'O (1, 2)', { size: 16, fill: C.heading, weight: 600, family: mono }))
  // Vertices.
  for (const [point, name, dx, dy] of [
    [A, 'A (0, 0)', 14, -12],
    [B, 'B (-1, 1)', -12, -14],
    [Cc, 'C (3, 3)', 14, -14],
  ]) {
    body.push(`<circle cx="${px(point[0])}" cy="${py(point[1])}" r="5" fill="${C.bg}" stroke="${C.accent}" stroke-width="2.2"/>`)
    body.push(text(px(point[0]) + dx, py(point[1]) + dy, name, { size: 18, fill: C.heading, weight: 600, family: mono, anchor: dx < 0 ? 'end' : 'start' }))
  }
  body.push(text(px(xmax) + 24, py(0) + 30, 'x', { size: 18, fill: C.heading, weight: 600, anchor: 'middle' }))
  body.push(text(px(0) - 30, py(ymax) - 18, 'y', { size: 18, fill: C.heading, weight: 600, anchor: 'middle' }))
  writeFileSync(join(OUT, 'circumcircle.svg'), svg(620, 520, 'Triangle with its circumscribed circle', body.join('\n')))
}

// 4. Number line for 117.2.
{
  const xmin = -16
  const xmax = -4
  const scale = 96
  const left = 60
  const y = 116
  const px = (x) => left + (x - xmin) * scale
  const body = []
  body.push(arrowDefs)
  body.push(text(60, 50, '-15 < x < -5', { size: 30, fill: C.heading, weight: 600, family: mono }))
  body.push(line(px(xmin), y, px(xmax) + 46, y, { stroke: C.heading, width: 2 }))
  body.push(`<path d="M ${px(xmax) + 54} ${y} L ${px(xmax) + 40} ${y - 7} L ${px(xmax) + 40} ${y + 7} Z" fill="${C.heading}"/>`)
  body.push(rect(px(-15), y - 18, px(-5) - px(-15), 36, { fill: C.accentPale, stroke: 'none', radius: 0 }))
  // Open endpoints.
  for (const value of [-15, -5]) {
    body.push(`<circle cx="${px(value)}" cy="${y}" r="9" fill="${C.bg}" stroke="${C.accent}" stroke-width="2.5"/>`)
    body.push(text(px(value), y + 40, `${value}`, { size: 16, fill: C.accent, weight: 600, anchor: 'middle', family: mono }))
  }
  for (let value = xmin; value <= xmax; value += 1) {
    if (value <= -15 || value >= -5) continue
    body.push(line(px(value), y - 5, px(value), y + 5, { stroke: C.heading, width: 1 }))
    body.push(text(px(value), y - 24, `${value}`, { size: 14, fill: C.muted, anchor: 'middle', family: mono }))
    body.push(`<circle cx="${px(value)}" cy="${y}" r="7" fill="${C.positive}"/>`)
  }
  body.push(text(600, 208, 'Nine integers: −14 through −6', { size: 18, fill: C.positive, weight: 600, anchor: 'middle' }))
  writeFileSync(join(OUT, 'number-line.svg'), svg(1400, 230, 'Number line for the inequality negative fifteen less than x less than negative five', body.join('\n')))
}

// 5. Bus passenger workflow.
{
  const cards = [
    { x: 24, title: 'Terminal', detail: 'Start of route', value: '38', unit: 'board' },
    { x: 516, title: 'First stop', detail: '19 leave · 4 board', value: '23', unit: 'aboard' },
    { x: 1008, title: 'Second stop', detail: '6 leave · 8 board', value: '25', unit: 'aboard' },
  ]
  const body = [arrowDefs]
  cards.forEach((card, index) => {
    body.push(rect(card.x, 56, 450, 150, { fill: index === 0 ? C.accentPale : C.bg, stroke: index === 0 ? C.accent : C.border, strokeWidth: index === 0 ? 2 : 1.4 }))
    body.push(text(card.x + 22, 88, card.title, { size: 16, fill: C.muted, weight: 600 }))
    body.push(text(card.x + 22, 154, card.value, { size: 54, fill: C.heading, weight: 600, family: mono }))
    body.push(text(card.x + 92, 154, card.unit, { size: 16, fill: C.body }))
    body.push(text(card.x + 22, 184, card.detail, { size: 15, fill: C.body }))
    if (index < cards.length - 1) {
      body.push(line(card.x + 458, 131, card.x + 484, 131, { stroke: C.accent, width: 2 }))
      body.push(`<path d="M ${card.x + 492} 131 L ${card.x + 480} 124 L ${card.x + 480} 138 Z" fill="${C.accent}"/>`)
    }
  })
  body.push(text(750, 242, 'Total boardings: 38 + 4 + 8 = 50', { size: 16, fill: C.muted, anchor: 'middle' }))
  writeFileSync(join(OUT, 'bus-passengers.svg'), svg(1500, 270, 'Bus passenger workflow', body.join('\n')))
}


// 6. Small geometry example thumbnail for the methodology slide.
{
  const xmin = -2
  const xmax = 4
  const ymin = -1
  const ymax = 4
  const scale = 28
  const left = 52
  const bottom = 158
  const px = (x) => left + (x - xmin) * scale
  const py = (y) => bottom - (y - ymin) * scale
  const A = [0, 0]
  const B = [-1, 1]
  const Cc = [3, 3]
  const O = [1, 2]
  const body = `
    <circle cx="${px(O[0])}" cy="${py(O[1])}" r="${(Math.sqrt(5) * scale).toFixed(2)}" fill="none" stroke="${C.accent}" stroke-width="2.2"/>
    <polygon points="${px(A[0])},${py(A[1])} ${px(B[0])},${py(B[1])} ${px(Cc[0])},${py(Cc[1])}" fill="${C.accent}" fill-opacity="0.16" stroke="${C.accent}" stroke-width="2.2"/>
    <circle cx="${px(O[0])}" cy="${py(O[1])}" r="4" fill="${C.heading}"/>
    <circle cx="${px(A[0])}" cy="${py(A[1])}" r="4" fill="${C.bg}" stroke="${C.accent}" stroke-width="2"/>
    <circle cx="${px(B[0])}" cy="${py(B[1])}" r="4" fill="${C.bg}" stroke="${C.accent}" stroke-width="2"/>
    <circle cx="${px(Cc[0])}" cy="${py(Cc[1])}" r="4" fill="${C.bg}" stroke="${C.accent}" stroke-width="2"/>
    ${text(px(A[0]) + 8, py(A[1]) + 16, 'A', { size: 12, fill: C.heading, weight: 600, family: mono })}
    ${text(px(B[0]) - 12, py(B[1]) - 8, 'B', { size: 12, fill: C.heading, weight: 600, family: mono })}
    ${text(px(Cc[0]) + 9, py(Cc[1]) - 8, 'C', { size: 12, fill: C.heading, weight: 600, family: mono })}
  `
  writeFileSync(join(OUT, 'example-geometry.svg'), svg(260, 180, 'Triangle with circumscribed circle', body, { background: false }))
}

// 7. Two-turn integer-inequality number lines.
{
  const width = 280
  const left = 30
  const unit = 11
  const px = (x) => left + (x + 15) * unit
  const open = (x, y) => `<circle cx="${px(x)}" cy="${y}" r="5.5" fill="${C.bg}" stroke="${C.accent}" stroke-width="2"/>`
  const dot = (x, y) => `<circle cx="${px(x)}" cy="${y}" r="3.4" fill="${C.positive}"/>`
  const range = (from, to) => Array.from({ length: to - from + 1 }, (_, i) => from + i)
  const row = (y, label, from, to, note) => `
    ${text(left, y, label, { size: 12, fill: C.muted, weight: 500, family: mono })}
    ${line(px(from) - 10, y + 22, px(to) + 10, y + 22, { stroke: C.heading, width: 1.6 })}
    ${rect(px(from), y + 8, px(to) - px(from), 28, { fill: C.accentPale, stroke: 'none' })}
    ${open(from, y + 22)}${open(to, y + 22)}
    ${range(from + 1, to - 1).map((value) => dot(value, y + 22)).join('')}
    ${text(px(from), y + 44, '−15', { size: 10, fill: C.accent, anchor: 'middle', family: mono })}
    ${text(px(to), y + 44, note, { size: 10, fill: C.accent, anchor: 'middle', family: mono })}
  `
  const body = `
    ${row(24, '|x + 5| < 10', -15, 5, '5')}
    ${row(98, '|x + 10| < 5', -15, -5, '−5')}
  `
  writeFileSync(join(OUT, 'example-inequality.svg'), svg(width, 150, 'Number lines for the two inequality turns', body, { background: false }))
}

console.log(`wrote diagrams to ${OUT}`)
