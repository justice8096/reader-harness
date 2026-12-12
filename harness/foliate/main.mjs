// foliate-js harness page.
// URL parameters:
//   book=sample.epub   file under fixtures/dist
//   tool=number-readback   which tool to run (see web/tools.mjs)
//   walk=1             visit every section once, then return to the first
//                      (test mode; the runner waits for window.__RH__.done)
import 'foliate-js/view.js'
import { runOnDocument, recorder, unitIdFromUrl } from '../../web/adapter/dom-adapter.mjs'
import { toolFromUrl } from '../../web/tools.mjs'

const { id: toolId, tool } = toolFromUrl()
const rec = recorder('foliate', toolId)
const status = document.getElementById('status')
const params = new URLSearchParams(location.search)
const bookName = params.get('book') || 'sample.epub'
const walk = params.get('walk') === '1'

const view = document.createElement('foliate-view')
document.body.prepend(view)

const waiters = new Map()
view.addEventListener('load', e => {
  const { doc, index } = e.detail
  try {
    const id = unitIdFromUrl(view.book.sections[index].id)
    rec.add(runOnDocument(doc, id, tool))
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
  const first = spine.find(i => /ch1/.test(view.book.sections[i].id)) ?? spine[0]
  const firstLoad = loaded(first)
  await view.goTo(first)
  await firstLoad
  if (walk) {
    for (const i of spine) {
      if (i === first || /nav/.test(view.book.sections[i].id)) continue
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
