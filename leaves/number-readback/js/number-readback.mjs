// number-readback: give every number on a page a read-back form.
// Same rules as py/number_readback.py; leaves/number-readback/cases.json
// keeps the ports in agreement. Offsets returned are Unicode code points;
// _u16 holds UTF-16 offsets for DOM use and is not part of the contract.

export const TOOL = { id: 'number-readback', version: '0.1.0' }
const PATTERN = /[0-9]+(?:[.,:/][0-9]+)*/g

const ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine',
  'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen',
  'seventeen', 'eighteen', 'nineteen']
const TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']
const SCALES = ['', 'thousand', 'million', 'billion', 'trillion']
const SEP_WORDS = { ',': 'comma', '.': 'dot', ':': 'colon', '/': 'slash' }

function belowThousand(n) {
  const words = []
  if (n >= 100) { words.push(ONES[Math.floor(n / 100)], 'hundred'); n %= 100 }
  if (n >= 20) words.push(TENS[Math.floor(n / 10)] + (n % 10 ? '-' + ONES[n % 10] : ''))
  else if (n > 0) words.push(ONES[n])
  return words
}

export const digits = s => [...s].map(c => ONES[Number(c)]).join(' ')

// Words for a digit run. Up to 15 digits fit exactly in a double.
export function integer(s) {
  if (s.length > 15) return digits(s)
  let n = Number(s)
  if (n === 0) return 'zero'
  const groups = []
  while (n) { groups.push(n % 1000); n = Math.floor(n / 1000) }
  const words = []
  for (let i = groups.length - 1; i >= 0; i--) {
    if (groups[i]) {
      words.push(...belowThousand(groups[i]))
      if (SCALES[i]) words.push(SCALES[i])
    }
  }
  return words.join(' ')
}

export function group3(s, fromLeft = false) {
  const out = []
  if (fromLeft) {
    for (let i = 0; i < s.length; i += 3) out.push(s.slice(i, i + 3))
    return out.join(' ')
  }
  const head = s.length % 3 || 3
  out.push(s.slice(0, head))
  for (let i = head; i < s.length; i += 3) out.push(s.slice(i, i + 3))
  return out.join(' ')
}

const part = s => (s.length > 1 && s[0] === '0' ? digits(s) : integer(s))

// [kind, label, suggestion or null] for one matched number
export function read(text) {
  const parts = text.split(/([.,:/])/)
  const nums = parts.filter((_, i) => i % 2 === 0)
  const seps = parts.filter((_, i) => i % 2 === 1)

  if (!seps.length) {
    if (text.length > 1 && text[0] === '0') return ['code', digits(text), text.length >= 5 ? group3(text, true) : null]
    return ['number', integer(text), text.length >= 5 ? group3(text) : null]
  }

  let commaEnd = seps.length
  if (seps[seps.length - 1] === '.' && seps.length >= 2) commaEnd = seps.length - 1
  if (commaEnd > 0 && seps.slice(0, commaEnd).every(x => x === ',')
      && nums[0].length >= 1 && nums[0].length <= 3 && nums[0][0] !== '0'
      && nums.slice(1, commaEnd + 1).every(g => g.length === 3)) {
    let label = integer(nums.slice(0, commaEnd + 1).join(''))
    if (commaEnd < seps.length) label += ' point ' + digits(nums[nums.length - 1])
    return ['number', label, null]
  }

  if (seps.length === 1 && seps[0] === '.') return ['number', part(nums[0]) + ' point ' + digits(nums[1]), null]

  if (seps.length === 1 && seps[0] === ':' && (nums[0].length === 1 || nums[0][0] !== '0')
      && Number(nums[0]) <= 24 && nums[1].length === 2 && Number(nums[1]) < 60) {
    const h = integer(nums[0]), m = Number(nums[1])
    if (m === 0) return ['number', h + " o'clock", null]
    if (m < 10) return ['number', h + ' oh ' + ONES[m], null]
    return ['number', h + ' ' + integer(nums[1]), null]
  }

  const words = [part(nums[0])]
  seps.forEach((sep, i) => words.push(SEP_WORDS[sep], part(nums[i + 1])))
  return ['number', words.join(' '), null]
}

function cpIndex(text) {
  const map = new Array(text.length + 1)
  let cp = 0
  for (let i = 0; i < text.length; i++) {
    map[i] = cp
    const c = text.charCodeAt(i)
    if (c >= 0xd800 && c <= 0xdbff && i + 1 < text.length) { map[i + 1] = cp; i++ }
    cp++
  }
  map[text.length] = cp
  return map
}

export function annotate(text, unitId = 'unit') {
  const map = cpIndex(text)
  const items = []
  for (const m of text.matchAll(PATTERN)) {
    const [kind, label, suggestion] = read(m[0])
    const item = { start: map[m.index], end: map[m.index + m[0].length], kind, text: m[0], label }
    if (suggestion) item.suggestion = suggestion
    item._u16 = [m.index, m.index + m[0].length]
    items.push(item)
  }
  return { schema: 'rh-annotation/1', tool: { ...TOOL }, unit: { id: unitId, length: map[text.length] }, items }
}
