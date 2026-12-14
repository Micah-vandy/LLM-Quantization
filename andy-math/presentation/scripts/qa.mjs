#!/usr/bin/env node
/**
 * Render every slide through Playwright and collect layout, font, image and
 * console diagnostics. Run the dev server first: pnpm dev
 */
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-chromium'

const HERE = dirname(fileURLToPath(import.meta.url))
const ROOT = join(HERE, '..')
const OUT = join(ROOT, 'exports', 'qa')
mkdirSync(OUT, { recursive: true })

const base = process.env.SLIDEV_URL || 'http://localhost:3030'
const browser = await chromium.launch()
const context = await browser.newContext({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 2 })
const page = await context.newPage()
const consoleErrors = []
const failedRequests = []
page.on('console', (message) => {
  if (message.type() === 'error') consoleErrors.push(message.text())
})
page.on('requestfailed', (request) => failedRequests.push(`${request.url()} :: ${request.failure()?.errorText}`))

const slides = []
for (let number = 1; number <= 10; number += 1) {
  await page.goto(`${base}/${number}`, { waitUntil: 'domcontentloaded' })
  await page.waitForSelector(`.slidev-page[data-slidev-no="${number}"]`, { state: 'attached', timeout: 30000 })
  await page.evaluate(async () => {
    await Promise.all([
      document.fonts.load('16px "IBM Plex Sans"'),
      document.fonts.load('16px "IBM Plex Mono"'),
    ])
    await document.fonts.ready
  })
  await page.waitForTimeout(600)
  await page.screenshot({ path: join(OUT, `slide-${String(number).padStart(2, '0')}.png`), fullPage: false })
  const diagnostics = await page.evaluate(() => {
    const root = document.querySelector('.slidev-page') || document.querySelector('.slidev-layout')
    const rect = root?.getBoundingClientRect()
    const missingImages = [...document.images]
      .filter((image) => !image.complete || image.naturalWidth === 0)
      .map((image) => image.getAttribute('src'))
    const overflow = [...document.querySelectorAll('.slidev-layout *')]
      .filter((element) => {
        const style = window.getComputedStyle(element)
        if (style.overflow === 'visible') return false
        return element.scrollWidth > element.clientWidth + 2 || element.scrollHeight > element.clientHeight + 2
      })
      .slice(0, 6)
      .map((element) => ({
        tag: element.tagName,
        className: String(element.className || '').slice(0, 80),
        scrollWidth: element.scrollWidth,
        clientWidth: element.clientWidth,
        scrollHeight: element.scrollHeight,
        clientHeight: element.clientHeight,
      }))
    return {
      title: document.title,
      fontLoaded: document.fonts.check('16px "IBM Plex Sans"'),
      monoLoaded: document.fonts.check('16px "IBM Plex Mono"'),
      slideRect: rect ? { width: Math.round(rect.width), height: Math.round(rect.height) } : null,
      missingImages,
      overflow,
    }
  })
  slides.push({ number, ...diagnostics })
  console.log(`slide ${String(number).padStart(2, '0')}: font=${diagnostics.fontLoaded} images_missing=${diagnostics.missingImages.length} overflow=${diagnostics.overflow.length}`)
}

await browser.close()
const report = {
  base,
  slides,
  consoleErrors,
  failedRequests,
}
writeFileSync(join(OUT, 'report.json'), JSON.stringify(report, null, 2) + '\n')

const missing = slides.flatMap((slide) => slide.missingImages.map((src) => `slide ${slide.number}: ${src}`))
if (consoleErrors.length || failedRequests.length || missing.length || slides.some((slide) => !slide.fontLoaded || !slide.monoLoaded)) {
  console.error('qa: FAILED')
  if (consoleErrors.length) console.error('  console errors:', consoleErrors)
  if (failedRequests.length) console.error('  failed requests:', failedRequests)
  if (missing.length) console.error('  missing images:', missing)
  for (const slide of slides) {
    if (!slide.fontLoaded || !slide.monoLoaded) console.error(`  slide ${slide.number}: font load failed`)
  }
  process.exit(1)
}
console.log(`qa: passed · ${slides.length} slides · screenshots in ${OUT}`)
