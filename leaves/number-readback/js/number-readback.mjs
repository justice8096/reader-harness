// number-readback: give every number on a page a read-back form.
// Same rules as py/number_readback.py (the reference); ../cases.json keeps
// the ports in agreement. Languages: en, fr (1990 spelling), es (Panama
// style: decimal point), es-ES (decimal comma). See the Python file for the
// rules in prose. Offsets returned are Unicode code points; _u16 holds
// UTF-16 offsets for DOM use and is not part of the contract.

export const TOOL = { id: 'number-readback', version: '0.2.0' }

const NBSP = ' '
const NNBSP = ' '
const SPACES = [' ', NBSP, NNBSP]

// ---------------------------------------------------------------- English
const EN_ONES = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine',
  'ten', 'eleven', 'twelve', 'thirteen', 'fourteen', 'fifteen', 'sixteen',
  'seventeen', 'eighteen', 'nineteen']
const EN_TENS = ['', '', 'twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety']
const EN_SCALES = ['', 'thousand', 'million', 'billion', 'trillion']

function enBelowThousand(n) {
  const words = []
  if (n >= 100) { words.push(EN_ONES[Math.floor(n / 100)], 'hundred'); n %= 100 }
  if (n >= 20) words.push(EN_TENS[Math.floor(n / 10)] + (n % 10 ? '-' + EN_ONES[n % 10] : ''))
  else if (n > 0) words.push(EN_ONES[n])
  return words
}

function enInteger(n) {
  if (n === 0) return 'zero'
  const groups = []
  while (n) { groups.push(n % 1000); n = Math.floor(n / 1000) }
  const words = []
  for (let i = groups.length - 1; i >= 0; i--) {
    if (groups[i]) {
      words.push(...enBelowThousand(groups[i]))
      if (EN_SCALES[i]) words.push(EN_SCALES[i])
    }
  }
  return words.join(' ')
}

function enTime(h, m) {
  const hw = enInteger(h)
  if (m === 0) return hw + " o'clock"
  if (m < 10) return hw + ' oh ' + EN_ONES[m]
  return hw + ' ' + enInteger(m)
}

// ---------------------------------------------------------------- French (1990 reform)
const FR_ONES = ['zéro', 'un', 'deux', 'trois', 'quatre', 'cinq', 'six', 'sept', 'huit', 'neuf',
  'dix', 'onze', 'douze', 'treize', 'quatorze', 'quinze', 'seize']
const FR_TENS = { 2: 'vingt', 3: 'trente', 4: 'quarante', 5: 'cinquante', 6: 'soixante' }

function frBelowHundred(n, final = true) {
  if (n <= 16) return FR_ONES[n]
  if (n < 20) return 'dix-' + FR_ONES[n - 10]
  if (n < 70) {
    const t = Math.floor(n / 10), u = n % 10
    if (u === 0) return FR_TENS[t]
    return FR_TENS[t] + (u === 1 ? '-et-un' : '-' + FR_ONES[u])
  }
  if (n < 80) {
    const rest = n - 60
    return 'soixante-' + (rest === 11 ? 'et-onze' : frBelowHundred(rest))
  }
  if (n === 80) return final ? 'quatre-vingts' : 'quatre-vingt'
  return 'quatre-vingt-' + frBelowHundred(n - 80)
}

function frBelowThousand(n, final = true) {
  const h = Math.floor(n / 100), r = n % 100
  const parts = []
  if (h === 1) parts.push('cent')
  else if (h > 1) parts.push(FR_ONES[h] + '-cent' + (r === 0 && final ? 's' : ''))
  if (r || !parts.length) parts.push(frBelowHundred(r, final))
  return parts.join('-')
}

function frInteger(n) {
  if (n === 0) return 'zéro'
  const trillions = Math.floor(n / 1e12)
  let rest = n % 1e12
  const billions = Math.floor(rest / 1e9); rest %= 1e9
  const millions = Math.floor(rest / 1e6); rest %= 1e6
  const thousands = Math.floor(rest / 1000), units = rest % 1000
  const words = []
  if (trillions) words.push(`${frBelowThousand(trillions)} billion${trillions > 1 ? 's' : ''}`)
  if (billions) words.push(`${frBelowThousand(billions)} milliard${billions > 1 ? 's' : ''}`)
  if (millions) words.push(`${frBelowThousand(millions)} million${millions > 1 ? 's' : ''}`)
  const tail = []
  if (thousands === 1) tail.push('mille')
  else if (thousands) tail.push(frBelowThousand(thousands, false) + '-mille')
  if (units) tail.push(frBelowThousand(units))
  if (tail.length) words.push(tail.join('-'))
  return words.join(' ')
}

export function frHours(h) {
  if (h === 1) return 'une heure'
  let w = frInteger(h)
  if (w.endsWith('-et-un')) w = w.slice(0, -2) + 'une'
  return w + ' heures'
}

const frTime = (h, m) => (m === 0 ? frHours(h) : frHours(h) + ' ' + frInteger(m))

// ---------------------------------------------------------------- Spanish
const ES_ONES = ['cero', 'uno', 'dos', 'tres', 'cuatro', 'cinco', 'seis', 'siete', 'ocho', 'nueve',
  'diez', 'once', 'doce', 'trece', 'catorce', 'quince', 'dieciséis', 'diecisiete',
  'dieciocho', 'diecinueve', 'veinte', 'veintiuno', 'veintidós', 'veintitrés',
  'veinticuatro', 'veinticinco', 'veintiséis', 'veintisiete', 'veintiocho', 'veintinueve']
const ES_TENS = { 3: 'treinta', 4: 'cuarenta', 5: 'cincuenta', 6: 'sesenta', 7: 'setenta', 8: 'ochenta', 9: 'noventa' }
const ES_HUNDREDS = { 1: 'ciento', 2: 'doscientos', 3: 'trescientos', 4: 'cuatrocientos', 5: 'quinientos',
  6: 'seiscientos', 7: 'setecientos', 8: 'ochocientos', 9: 'novecientos' }

function esBelowHundred(n) {
  if (n < 30) return ES_ONES[n]
  const t = Math.floor(n / 10), u = n % 10
  return ES_TENS[t] + (u ? ' y ' + ES_ONES[u] : '')
}

function esBelowThousand(n) {
  const h = Math.floor(n / 100), r = n % 100
  if (h === 1 && r === 0) return 'cien'
  const parts = []
  if (h) parts.push(ES_HUNDREDS[h])
  if (r || !parts.length) parts.push(esBelowHundred(r))
  return parts.join(' ')
}

function esApocope(words) {
  if (words.endsWith('veintiuno')) return words.slice(0, -'veintiuno'.length) + 'veintiún'
  if (words === 'uno' || words.endsWith(' uno')) return words.slice(0, -3) + 'un'
  return words
}

function esBelowMillion(n) {
  const thousands = Math.floor(n / 1000), units = n % 1000
  const parts = []
  if (thousands === 1) parts.push('mil')
  else if (thousands) parts.push(esApocope(esBelowThousand(thousands)) + ' mil')
  if (units || !parts.length) parts.push(esBelowThousand(units))
  return parts.join(' ')
}

function esInteger(n) {
  if (n === 0) return 'cero'
  const trillions = Math.floor(n / 1e12)
  const rest = n % 1e12
  const millions = Math.floor(rest / 1e6), units = rest % 1e6
  const words = []
  if (trillions) words.push(trillions === 1 ? 'un billón' : esApocope(esBelowMillion(trillions)) + ' billones')
  if (millions) words.push(millions === 1 ? 'un millón' : esApocope(esBelowMillion(millions)) + ' millones')
  if (units) words.push(esBelowMillion(units))
  return words.join(' ')
}

function esTime(h, m) {
  const hw = h === 1 ? 'una' : h === 21 ? 'veintiuna' : esInteger(h)
  if (m === 0) return hw + ' en punto'
  if (m < 10) return hw + ' cero ' + ES_ONES[m]
  return hw + ' ' + esInteger(m)
}

// ---------------------------------------------------------------- languages
export const LANGS = {
  en: { ones: EN_ONES, integer: enInteger, time: enTime, decimal: '.', groups: [','], point: 'point',
    seps: { ',': 'comma', '.': 'dot', ':': 'colon', '/': 'slash' }, hTimes: false },
  fr: { ones: FR_ONES, integer: frInteger, time: frTime, decimal: ',', groups: SPACES, point: 'virgule',
    seps: { ',': 'virgule', '.': 'point', ':': 'deux-points', '/': 'barre oblique', ' ': 'espace', [NBSP]: 'espace', [NNBSP]: 'espace' },
    hTimes: true },
  es: { ones: ES_ONES, integer: esInteger, time: esTime, decimal: '.', groups: [','], point: 'punto',
    seps: { ',': 'coma', '.': 'punto', ':': 'dos puntos', '/': 'barra' }, hTimes: false },
  'es-ES': { ones: ES_ONES, integer: esInteger, time: esTime, decimal: ',', groups: ['.', ...SPACES], point: 'coma',
    seps: { ',': 'coma', '.': 'punto', ':': 'dos puntos', '/': 'barra', ' ': 'espacio', [NBSP]: 'espacio', [NNBSP]: 'espacio' },
    hTimes: false },
}

export function resolveLang(tag) {
  const t = String(tag || 'en').trim().replace(/_/g, '-').toLowerCase()
  if (t.startsWith('fr')) return 'fr'
  if (t === 'es-es') return 'es-ES'
  if (t.startsWith('es')) return 'es'
  return 'en'
}

function patternFor(lang) {
  const cfg = LANGS[lang]
  let extra = ''
  if (cfg.groups.some(g => SPACES.includes(g))) extra = `|[${NBSP}${NNBSP}](?=[0-9])| (?=[0-9]{3}(?![0-9]))`
  const general = `[0-9]+(?:(?:[.,:/]${extra})[0-9]+)*`
  if (cfg.hTimes) return new RegExp(`[0-9]{1,2}h[0-9]{2}(?![0-9])|[0-9]{1,2}h(?![0-9A-Za-zÀ-ÿ])|${general}`, 'g')
  return new RegExp(general, 'g')
}

const PATTERNS = Object.fromEntries(Object.keys(LANGS).map(l => [l, patternFor(l)]))

// ---------------------------------------------------------------- shared rules
export const digits = (s, lang = 'en') => [...s].map(c => LANGS[lang].ones[Number(c)]).join(' ')

// Up to 15 digits fit exactly in a double.
export const integer = (s, lang = 'en') => (s.length > 15 ? digits(s, lang) : LANGS[lang].integer(Number(s)))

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

const part = (s, lang) => (s.length > 1 && s[0] === '0' ? digits(s, lang) : integer(s, lang))
const isClock = (h, m) => (h.length === 1 || h[0] !== '0') && Number(h) <= 24 && m.length === 2 && Number(m) < 60

// [kind, label, suggestion or null] for one matched number
export function read(text, lang = 'en') {
  const cfg = LANGS[lang]

  if (cfg.hTimes && text.includes('h')) {
    const i = text.indexOf('h')
    const h = text.slice(0, i), m = text.slice(i + 1)
    if (!m) {
      if (h.length === 1 || h[0] !== '0') return ['number', frHours(Number(h)), null]
      return ['number', digits(h, lang) + ' h', null]
    }
    if (isClock(h, m)) return ['number', cfg.time(Number(h), Number(m)), null]
    return ['number', part(h, lang) + ' h ' + part(m, lang), null]
  }

  const parts = text.split(/([.,:/   ])/)
  const nums = parts.filter((_, i) => i % 2 === 0)
  const seps = parts.filter((_, i) => i % 2 === 1)

  if (!seps.length) {
    if (text.length > 1 && text[0] === '0') return ['code', digits(text, lang), text.length >= 5 ? group3(text, true) : null]
    return ['number', integer(text, lang), text.length >= 5 ? group3(text) : null]
  }

  let groupEnd = seps.length
  if (seps[seps.length - 1] === cfg.decimal && seps.length >= 2) groupEnd = seps.length - 1
  const groupSeps = seps.slice(0, groupEnd)
  if (groupEnd > 0 && groupSeps.every(s => cfg.groups.includes(s)) && new Set(groupSeps).size === 1
      && nums[0].length >= 1 && nums[0].length <= 3 && nums[0][0] !== '0'
      && nums.slice(1, groupEnd + 1).every(g => g.length === 3)) {
    let label = integer(nums.slice(0, groupEnd + 1).join(''), lang)
    if (groupEnd < seps.length) label += ' ' + cfg.point + ' ' + digits(nums[nums.length - 1], lang)
    return ['number', label, null]
  }

  if (seps.length === 1 && seps[0] === cfg.decimal) {
    return ['number', part(nums[0], lang) + ' ' + cfg.point + ' ' + digits(nums[1], lang), null]
  }

  if (seps.length === 1 && seps[0] === ':' && isClock(nums[0], nums[1])) {
    return ['number', cfg.time(Number(nums[0]), Number(nums[1])), null]
  }

  const words = [part(nums[0], lang)]
  seps.forEach((sep, i) => words.push(cfg.seps[sep], part(nums[i + 1], lang)))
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

export function annotate(text, unitId = 'unit', langTag = 'en') {
  const lang = resolveLang(langTag)
  const map = cpIndex(text)
  const items = []
  for (const m of text.matchAll(PATTERNS[lang])) {
    const [kind, label, suggestion] = read(m[0], lang)
    const item = { start: map[m.index], end: map[m.index + m[0].length], kind, text: m[0], label }
    if (suggestion) item.suggestion = suggestion
    item._u16 = [m.index, m.index + m[0].length]
    items.push(item)
  }
  return { schema: 'rh-annotation/1', tool: { ...TOOL }, lang, unit: { id: unitId, length: map[text.length] }, items }
}
