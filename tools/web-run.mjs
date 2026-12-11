#!/usr/bin/env node
// Open a web reader harness page in headless Chromium, wait for the
// adapter to finish, then save result.json and a screenshot.
// Usage: node tools/web-run.mjs --reader foliate --url http://localhost:8701/?walk=1 --out out/foliate
import { chromium } from 'playwright'
import { mkdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, a, i, all) => (a.startsWith('--') ? [...acc, [a.slice(2), all[i + 1]]] : acc), []),
)
const reader = args.reader || 'web'
const url = args.url
const out = args.out || join('out', reader)
const timeout = Number(args.timeout || 60000)
if (!url) {
  console.error('missing --url')
  process.exit(2)
}

await mkdir(out, { recursive: true })
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 800, height: 1000 }, deviceScaleFactor: 1 })
const consoleLines = []
page.on('console', m => consoleLines.push(`${m.type()}: ${m.text()}`))
page.on('pageerror', e => consoleLines.push(`pageerror: ${e.stack || e.message}`))

let state
try {
  await page.goto(url, { waitUntil: 'load', timeout })
  await page.waitForFunction(() => globalThis.__RH__?.done === true, null, { timeout })
  // let fonts and highlight painting settle
  await page.waitForTimeout(Number(args.settle || 1500))
  state = await page.evaluate(() => globalThis.__RH__)
  await page.screenshot({ path: join(out, 'page.png') })
  // If the tool gives labels, click the first marked number like a reader
  // would, and record the text of the card that opens.
  for (const frame of page.frames()) {
    const mark = await frame.evaluate(() => (globalThis.__rhFirstMark ? globalThis.__rhFirstMark() : null)).catch(() => null)
    if (!mark) continue
    const box = await (await frame.frameElement()).boundingBox()
    await page.mouse.click(box.x + mark.x, box.y + mark.y)
    await page.waitForTimeout(400)
    const shown = await frame.evaluate(() => {
      const c = document.querySelector('[data-rh-ui="card"]')
      if (!c) return null
      const cs = getComputedStyle(c)
      return { text: c.textContent, background: cs.backgroundColor, visible: cs.visibility !== 'hidden' && cs.display !== 'none' }
    })
    state.card = { expected: mark, shown: shown?.text ?? null, background: shown?.background ?? null, visible: shown?.visible ?? false }
    await page.screenshot({ path: join(out, 'card.png') })
    break
  }
} catch (err) {
  state = { reader, units: {}, errors: [`runner: ${err.message}`], done: false }
  await page.screenshot({ path: join(out, 'page.png') }).catch(() => {})
} finally {
  await browser.close()
}

state.reader = reader
state.console = consoleLines
await writeFile(join(out, 'result.json'), JSON.stringify(state, null, 2))
console.log(`wrote ${join(out, 'result.json')} (${Object.keys(state.units || {}).length} units, ${state.errors?.length || 0} errors)`)
