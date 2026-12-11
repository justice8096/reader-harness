// Shared DOM adapter for web readers (foliate-js, Thorium Web, PDF.js later).
// It reads the text of one rendered document, runs a tool on it, and shows
// the results with the CSS Custom Highlight API. The book's DOM is never
// changed, so the reader's own layout and selection keep working.

const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'])
const UI_ATTR = 'data-rh-ui' // our own elements; never part of the book text

const STYLE_ID = 'rh-highlight-style'
const HIGHLIGHT_CSS = `
::highlight(rh-number), ::highlight(rh-code) { background-color: #ffe08a; color: #000; text-decoration: underline 2px #1f6f5c; }
`
export const CARD_CSS = `
[data-rh-ui="card"] {
  /* !important: reader stylesheets such as Readium CSS restyle every element in the book */
  position: absolute !important; z-index: 2147483647 !important; max-width: 22em !important;
  padding: 0.6em 0.8em !important; margin: 0 !important;
  font: 18px/1.5 "Atkinson Hyperlegible", Verdana, Arial, sans-serif !important; letter-spacing: 0.02em !important;
  color: #1b1b1b !important; background: #fdf8ec !important; opacity: 1 !important;
  border: 2px solid #1f6f5c !important; border-radius: 6px !important;
  box-shadow: 0 2px 8px rgba(0,0,0,0.25) !important; text-align: left !important; white-space: normal !important;
}
[data-rh-ui="card"] .rh-label { display: block !important; font-weight: 600 !important; color: #1b1b1b !important; }
[data-rh-ui="card"] .rh-suggestion { display: block !important; margin-top: 0.3em !important; color: #1b1b1b !important; }
`
const DEFAULT_CSS = HIGHLIGHT_CSS + CARD_CSS

// Text of the document body in DOM order, plus where each text node starts.
// startAfter: ignore text before this node (used when a reader leaves stale
// copies of a text layer in the page).
export function unitText(doc, startAfter = null) {
  const nodes = []
  let text = ''
  const walker = doc.createTreeWalker(doc.body || doc.documentElement, NodeFilter.SHOW_TEXT, {
    acceptNode(n) {
      for (let p = n.parentNode; p; p = p.parentNode) {
        if (SKIP.has(p.nodeName?.toUpperCase()) || p.getAttribute?.(UI_ATTR)) return NodeFilter.FILTER_REJECT
      }
      return NodeFilter.FILTER_ACCEPT
    },
  })
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    if (startAfter && !(startAfter.compareDocumentPosition(n) & Node.DOCUMENT_POSITION_FOLLOWING)) continue
    nodes.push({ node: n, start: text.length })
    text += n.data
  }
  return { text, nodes }
}

// Find the text node and offset for a UTF-16 index into the unit text.
function locate(nodes, index, preferEnd) {
  for (let i = 0; i < nodes.length; i++) {
    const { node, start } = nodes[i]
    const end = start + node.data.length
    if (index < end || (preferEnd && index === end)) return { node, offset: index - start }
  }
  const last = nodes[nodes.length - 1]
  return { node: last.node, offset: last.node.data.length }
}

function ensureStyle(doc, css) {
  if (doc.getElementById(STYLE_ID)) return
  const style = doc.createElement('style')
  style.id = STYLE_ID
  style.textContent = css
  ;(doc.head || doc.documentElement).appendChild(style)
}

// The language of a rendered document: <html lang>, then xml:lang, then
// the reader's own setting, then English.
export function docLang(doc, fallback = 'en') {
  const el = doc.documentElement
  return el?.getAttribute('lang') || el?.getAttributeNS?.('http://www.w3.org/XML/1998/namespace', 'lang')
    || el?.getAttribute('xml:lang') || fallback
}

// Run `tool.annotate` on a document and draw its items.
// Returns a record the harness checks: what the tool said and what was drawn.
export function runOnDocument(doc, unitId, tool, { css = DEFAULT_CSS, lang, startAfter = null } = {}) {
  const { text, nodes } = unitText(doc, startAfter)
  const language = lang || docLang(doc)
  const result = tool.annotate(text, unitId, language)
  const win = doc.defaultView
  const applied = []
  const errors = []
  if (!win?.CSS?.highlights || typeof win.Highlight !== 'function') {
    errors.push('CSS Custom Highlight API not available in this engine')
  } else {
    ensureStyle(doc, css)
    const byKind = new Map()
    const marks = []
    for (const item of result.items) {
      const [s, e] = item._u16
      const a = locate(nodes, s, false)
      const b = locate(nodes, e, true)
      const range = doc.createRange()
      range.setStart(a.node, a.offset)
      range.setEnd(b.node, b.offset)
      const drawn = range.toString()
      if (drawn !== item.text) errors.push(`offset mismatch: wanted "${item.text}", range covers "${drawn}"`)
      if (!byKind.has(item.kind)) byKind.set(item.kind, [])
      byKind.get(item.kind).push(range)
      const shown = { kind: item.kind, text: drawn }
      if (item.label) shown.label = item.label
      if (item.suggestion) shown.suggestion = item.suggestion
      applied.push(shown)
      marks.push({ range, item: shown })
    }
    for (const [kind, ranges] of byKind) win.CSS.highlights.set(`rh-${kind}`, new win.Highlight(...ranges))
    if (marks.some(m => m.item.label)) attachCards(doc, marks)
  }
  return {
    unit: unitId,
    lang: result.lang || language,
    length: result.unit.length,
    tool: result.tool,
    items: result.items.map(({ _u16, ...rest }) => rest),
    applied,
    errors,
  }
}

// Tap or click a marked number to see its read-back in a small card.
// The card is our own element, absolutely placed, so the book text and the
// reader's layout do not change. Tap anywhere else, or press Escape, to close.
function attachCards(doc, marks) {
  const win = doc.defaultView
  let card = null
  const close = () => { card?.remove(); card = null }
  const hit = (x, y) => marks.find(m => [...m.range.getClientRects()].some(r => x >= r.left && x <= r.right && y >= r.top && y <= r.bottom))
  const open = mark => {
    close()
    card = doc.createElement('div')
    card.setAttribute(UI_ATTR, 'card')
    card.setAttribute('role', 'note')
    const label = doc.createElement('span')
    label.className = 'rh-label'
    label.textContent = mark.item.label
    card.appendChild(label)
    if (mark.item.suggestion) {
      const sug = doc.createElement('span')
      sug.className = 'rh-suggestion'
      sug.textContent = `In groups: ${mark.item.suggestion}`
      card.appendChild(sug)
    }
    // Inline !important beats any reader stylesheet (Readium CSS resets
    // backgrounds and borders on every element with !important rules).
    const important = { background: '#fdf8ec', color: '#1b1b1b', border: '2px solid #1f6f5c', opacity: '1' }
    for (const [k, v] of Object.entries(important)) card.style.setProperty(k, v, 'important')
    for (const el of card.children) el.style.setProperty('color', '#1b1b1b', 'important')
    const r = mark.range.getBoundingClientRect()
    card.style.setProperty('left', `${r.left + win.scrollX}px`, 'important')
    card.style.setProperty('top', `${r.bottom + win.scrollY + 6}px`, 'important')
    doc.body.appendChild(card)
    return card
  }
  doc.addEventListener('click', e => {
    const mark = hit(e.clientX, e.clientY)
    if (mark) { e.preventDefault(); e.stopPropagation(); open(mark) } else close()
  }, true)
  doc.addEventListener('keydown', e => { if (e.key === 'Escape') close() })
  // for test runners: where the first labelled mark is, so they can click it
  win.__rhFirstMark = () => {
    const m = marks.find(x => x.item.label)
    if (!m) return null
    const r = m.range.getClientRects()[0]
    return { x: r.left + r.width / 2, y: r.top + r.height / 2, label: m.item.label, suggestion: m.item.suggestion || null }
  }
}

// Unit id from a document URL: ".../OEBPS/ch1.xhtml" -> "ch1".
export function unitIdFromUrl(url) {
  const name = String(url).split(/[?#]/)[0].split('/').pop() || 'unit'
  return name.replace(/\.[^.]+$/, '')
}

// Collect results on the top window so a test runner can read them.
export function recorder(reader, tool) {
  const top = globalThis
  top.__RH__ = top.__RH__ || { reader, tool, units: {}, errors: [], done: false }
  return {
    add(record) { top.__RH__.units[record.unit] = record },
    error(msg) { top.__RH__.errors.push(String(msg)) },
    finish() { top.__RH__.done = true },
  }
}
