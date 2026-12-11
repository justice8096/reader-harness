// Thorium Web harness page.
// URL parameters:
//   manifest=sample/manifest.json   Readium manifest under fixtures/dist
//   tool=number-readback            which tool to run (see web/tools.mjs)
//   walk=1                          test mode: wait until every expected
//                                   chapter frame has been processed
import { useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ThStoreProvider,
  StatefulGlobalPreferencesProvider,
  StatefulReaderWrapper,
  usePublication,
} from '@edrlab/thorium-web/reader'
import '@edrlab/thorium-web/reader/styles'
import { runOnDocument, recorder, unitIdFromUrl } from '../../web/adapter/dom-adapter.mjs'
import { toolFromUrl } from '../../web/tools.mjs'

const { id: toolId, tool } = toolFromUrl()
const rec = recorder('thorium', toolId)
const params = new URLSearchParams(location.search)
const manifestUrl = new URL(params.get('manifest') || 'sample/manifest.json', location.href).href
const walk = params.get('walk') === '1'

// Readium loads each resource into an iframe. Frame URLs are not always the
// resource URL, so match the frame's <title> against the reading order too.
function unitIdFor(doc, publication) {
  const href = doc.URL || ''
  if (/\.x?html?(\?|#|$)/i.test(href) && !href.startsWith('blob:')) return unitIdFromUrl(href)
  const link = publication?.readingOrder?.items?.find(l => l.title && l.title === doc.title)
  return link ? unitIdFromUrl(link.href) : unitIdFromUrl(href)
}

function useFrameAdapter(publication) {
  useEffect(() => {
    if (!publication) return
    const seen = new WeakSet()
    const process = frame => {
      const doc = frame.contentDocument
      if (!doc || !doc.body || seen.has(doc) || !doc.body.textContent.trim()) return
      seen.add(doc)
      try {
        rec.add(runOnDocument(doc, unitIdFor(doc, publication), tool))
      } catch (err) {
        rec.error(err?.stack || err)
      }
    }
    const watch = frame => {
      frame.addEventListener('load', () => process(frame))
      process(frame)
    }
    document.querySelectorAll('iframe').forEach(watch)
    const mo = new MutationObserver(muts => {
      for (const m of muts) for (const n of m.addedNodes) {
        if (n.nodeName === 'IFRAME') watch(n)
        else n.querySelectorAll?.('iframe').forEach(watch)
      }
    })
    mo.observe(document.body, { childList: true, subtree: true })
    // poll as a fallback: some frames are filled without a load event
    const timer = setInterval(() => document.querySelectorAll('iframe').forEach(process), 500)
    return () => { mo.disconnect(); clearInterval(timer) }
  }, [publication])
}

function App() {
  const { publication, profile, localDataKey, isLoading, error } = usePublication({
    url: manifestUrl,
    onError: e => rec.error(`manifest: ${e?.message || e}`),
  })
  useFrameAdapter(publication)
  useEffect(() => {
    if (error) { rec.error(`publication: ${error.message || JSON.stringify(error)}`); rec.finish() }
  }, [error])
  if (error) return <p>Could not load {manifestUrl}</p>
  if (!publication) return <p>Loading</p>
  return (
    <StatefulReaderWrapper
      profile={profile}
      publication={publication}
      localDataKey={localDataKey}
      isLoading={isLoading}
    />
  )
}

// Finish when the expected units are in, or after a time limit.
const want = walk ? (params.get('units') || 'ch1').split(',') : ['ch1']
const started = Date.now()
const tick = setInterval(() => {
  const have = Object.keys(globalThis.__RH__?.units || {})
  const timedOut = Date.now() - started > 45000
  if (want.every(u => have.includes(u)) || timedOut) {
    if (timedOut) rec.error(`timed out waiting for units ${want.join(',')}; have ${have.join(',') || 'none'}`)
    globalThis.__RH__.units_checked = want
    clearInterval(tick)
    rec.finish()
  }
}, 250)

createRoot(document.getElementById('root')).render(
  <ThStoreProvider>
    <StatefulGlobalPreferencesProvider>
      <App />
    </StatefulGlobalPreferencesProvider>
  </ThStoreProvider>,
)
