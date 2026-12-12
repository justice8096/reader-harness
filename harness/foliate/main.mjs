// foliate-js harness page.
// URL parameters:
//   book=sample.epub   file under fixtures/dist (sample.pdf works too)
//   tool=number-readback   which tool to run (see web/tools.mjs)
//   walk=1             visit every section once, then return to the first
//                      (test mode; the runner waits for window.__RH__.done)
import 'foliate-js/view.js'
import { runOnDocument, recorder, unitIdFromUrl, CARD_CSS } from '../../web/adapter/dom-adapter.mjs'
import { toolFromUrl } from '../../web/tools.mjs'

const { id: toolId, tool } = toolFromUrl()
const rec = recorder('foliate', toolId)
const status = document.getElementById('status')
const params = new URLSearchParams(location.search)
const bookName = params.get('book') || 'sample.epub'
const walk = params.get('walk') === '1'

const view = document.createElement('foliate-view')
document.body.prepend(view)

// PDF pages (foliate's PDF.js adapter) draw their text layer after the page
// frame loads, so wait for text before marking. Gives up after 15 seconds.
async function textReady(doc) {
  const layer = doc.querySelector('.textLayer')
  if (!layer) return null
  const sleep = ms => new Promise(r => setTimeout(r, ms))
  for (let i = 0; i < 150 && !layer.textContent.trim(); i++) await sleep(100)
  // wait until the layer stops changing (a resize can draw it again)
  let last = -1
  for (let i = 0; i < 30 && layer.textContent.length !== last; i++) { last = layer.textContent.length; await sleep(250) }
  // foliate-js draws the text layer again on each zoom without clearing it;
  // every pass ends with div.endOfContent. Read only the newest pass.
  const ends = layer.querySelectorAll(':scope > .endOfContent')
  return { startAfter: ends.length > 1 ? ends[ends.length - 2] : null }
}

// PDF text sits on a transparent layer over the page image, so the marks
// must be see-through and must not recolour the text.
const PDF_CSS = `
::highlight(rh-number), ::highlight(rh-code) { background-color: rgba(255, 214, 102, 0.55); }
`

const waiters = new Map()
view.addEventListener('load', async e => {
  const { doc, index } = e.detail
  try {
    const section = view.book.sections[index]
    const isPage = typeof section.id === 'number'
    const id = isPage ? `p${index + 1}` : unitIdFromUrl(section.id)
    const pdf = await textReady(doc)
    const lang = view.book.metadata?.language || undefined
    rec.add(runOnDocument(doc, id, tool, pdf ? { css: PDF_CSS + CARD_CSS, lang: lang || 'en', startAfter: pdf.startAfter } : {}))
  } catch (err) {
    rec.error(err?.stack || err)
  }
  waiters.get(index)?.()
  waiters.delete(index)
})

const loaded = index => new Promise(resolve => waiters.set(index, resolve))

try {
  const res = await fetch(bookName)
  if (!res.ok) throw new Error(`cannot fetch ${bookName}: ${res.status}`)
  const file = new File([await res.blob()], bookName)
  await view.open(file)
  view.renderer.setAttribute('flow', 'paginated')
  view.renderer.setAttribute('max-column-count', '1')
  const spine = view.book.sections.map((s, i) => (s.linear !== 'no' ? i : -1)).filter(i => i >= 0)
  const first = spine.find(i => /ch1/.test(String(view.book.sections[i].id))) ?? spine[0]
  const firstLoad = loaded(first)
  await view.goTo(first)
  await firstLoad
  if (walk) {
    for (const i of spine) {
      if (i === first || /nav/.test(String(view.book.sections[i].id))) continue
      const p = loaded(i)
      await view.goTo(i)
      await p
    }
    const back = loaded(first)
    await view.goTo(first)
    await back
  }
  status.textContent = 'ready'
} catch (err) {
  rec.error(err?.stack || err)
  status.textContent = 'error'
} finally {
  rec.finish()
}
