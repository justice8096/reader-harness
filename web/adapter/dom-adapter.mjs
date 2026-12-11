// Shared DOM adapter for web readers (foliate-js, Thorium Web, PDF.js later).
// It reads the text of one rendered document, runs a tool on it, and shows
// the results with the CSS Custom Highlight API. The book's DOM is never
// changed, so the reader's own layout and selection keep working.

const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'])

const STYLE_ID = 'rh-highlight-style'
const DEFAULT_CSS = `
::highlight(rh-number) { background-color: #ffe08a; color: #000; text-decoration: underline 2px #1f6f5c; }
`

// Text of the document body in DOM order, plus where each text node starts.
export function unitText(doc) {
  const nodes = []
  let text = ''
  const walker = doc.createTreeWalker(doc.body || doc.documentElement, NodeFilter.SHOW_TEXT, {
    acceptNode(n) {
      for (let p = n.parentNode; p; p = p.parentNode) if (SKIP.has(p.nodeName?.toUpperCase())) return NodeFilter.FILTER_REJECT
      return NodeFilter.FILTER_ACCEPT
    },
  })
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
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

// Run `tool.annotate` on a document and draw its items.
// Returns a record the harness checks: what the tool said and what was drawn.
export function runOnDocument(doc, unitId, tool, { css = DEFAULT_CSS } = {}) {
  const { text, nodes } = unitText(doc)
  const result = tool.annotate(text, unitId)
  const win = doc.defaultView
  const applied = []
  const errors = []
  if (!win?.CSS?.highlights || typeof win.Highlight !== 'function') {
    errors.push('CSS Custom Highlight API not available in this engine')
  } else {
    ensureStyle(doc, css)
    const byKind = new Map()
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
      applied.push({ kind: item.kind, text: drawn })
    }
    for (const [kind, ranges] of byKind) win.CSS.highlights.set(`rh-${kind}`, new win.Highlight(...ranges))
  }
  return {
    unit: unitId,
    length: result.unit.length,
    tool: result.tool,
    items: result.items.map(({ _u16, ...rest }) => rest),
    applied,
    errors,
  }
}

// Unit id from a document URL: ".../OEBPS/ch1.xhtml" -> "ch1".
export function unitIdFromUrl(url) {
  const name = String(url).split(/[?#]/)[0].split('/').pop() || 'unit'
  return name.replace(/\.[^.]+$/, '')
}

// Collect results on the top window so a test runner can read them.
export function recorder(reader) {
  const top = globalThis
  top.__RH__ = top.__RH__ || { reader, units: {}, errors: [], done: false }
  return {
    add(record) { top.__RH__.units[record.unit] = record },
    error(msg) { top.__RH__.errors.push(String(msg)) },
    finish() { top.__RH__.done = true },
  }
}
