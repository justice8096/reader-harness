// probe-numbers: mark every number in a text unit.
// The reference Kind 1 tool used to prove each reader harness.
// Offsets are Unicode code points. JavaScript strings index by UTF-16
// units, so offsets are converted before they are returned.

export const TOOL = { id: 'probe-numbers', version: '0.1.0' }
const PATTERN = /[0-9]+(?:[.,:][0-9]+)*/g

// Code point index for each UTF-16 index (length + 1 entries).
function cpIndex(text) {
  const map = new Array(text.length + 1)
  let cp = 0
  for (let i = 0; i < text.length; i++) {
    map[i] = cp
    const c = text.charCodeAt(i)
    if (c >= 0xd800 && c <= 0xdbff && i + 1 < text.length) {
      map[i + 1] = cp
      i++
    }
    cp++
  }
  map[text.length] = cp
  return map
}

export function annotate(text, unitId = 'unit', _lang = 'en') { // the probe is language-blind
  const map = cpIndex(text)
  const items = []
  for (const m of text.matchAll(PATTERN)) {
    items.push({
      start: map[m.index],
      end: map[m.index + m[0].length],
      kind: 'number',
      text: m[0],
      // UTF-16 offsets for DOM use; not part of the contract
      _u16: [m.index, m.index + m[0].length],
    })
  }
  return {
    schema: 'rh-annotation/1',
    tool: { ...TOOL },
    unit: { id: unitId, length: map[text.length] },
    items,
  }
}

// Strip private fields before a result leaves the adapter.
export function publicResult(result) {
  return { ...result, items: result.items.map(({ _u16, ...rest }) => rest) }
}
