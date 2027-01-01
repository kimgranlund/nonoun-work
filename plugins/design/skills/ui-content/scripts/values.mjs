// Print and read values: numbers, changes, counts, times, field drafts and dimensions. No dependency; runs in Node and in a page.
//
// Four forms of one number stay apart: the committed value (a Number), the text a reader sees (format...), the draft
// being typed (raw text, untouched until commitDraft) and the text a machine reads (serialize, ASCII).

const MINUS = '\u2212', TIMES = '\u00D7', NBSP = '\u00A0'

// Display only. The minus is a part of the formatted number, not always its first character: ar-EG and he-IL put a
// direction mark before it. Swap that part and keep every other one.
const printNumber = (value, locale, options) => new Intl.NumberFormat(locale, options)
  .formatToParts(value).map((p) => (p.type === 'minusSign' ? MINUS : p.value)).join('')

// A change: a gain, an offset, a delta. Above zero it prints +.
export function formatSigned(value, locale = 'en-US', options = {}) {
  return printNumber(value, locale, { signDisplay: 'exceptZero', maximumFractionDigits: 1, ...options })
}

// A plain quantity: a volume, a count, a price. It never prints +, and a value that rounds to zero prints no minus.
export function formatNumber(value, locale = 'en-US', options = {}) {
  if (value == null || (typeof value === 'string' && !value.trim())) return 'Not set'
  return printNumber(value, locale, { signDisplay: 'negative', maximumFractionDigits: 1, ...options })
}

// A rough size in the locale's short form: 1.2K. Keep the full number in reach.
export function formatCompact(value, locale = 'en-US', options = {}) {
  return formatNumber(value, locale, { notation: 'compact', ...options })
}

// A count with its noun. forms holds one whole form per plural category of the locale: { one: 'track', other: 'tracks' }.
// A missing form throws, because falling back to another one prints wrong grammar without a word.
export function formatCount(count, forms, locale = 'en-US') {
  const category = new Intl.PluralRules(locale).select(count)
  if (!Object.hasOwn(forms, category)) throw new Error(`no "${category}" form for ${locale}`)
  return `${formatNumber(count, locale)}${NBSP}${forms[category]}`
}

// A media position, a length or a timer, from seconds: m:ss, and h:mm:ss from an hour. The fraction is dropped.
export function formatTime(seconds) {
  if (!Number.isFinite(seconds)) throw new RangeError(`not a time in seconds: ${seconds}`)
  const s = Math.floor(Math.abs(seconds)), two = (n) => String(n).padStart(2, '0')
  const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60
  return `${seconds < 0 && s ? MINUS : ''}${h ? `${h}:${two(m)}` : m}:${two(s % 60)}`
}

// A number as [digits without the point, count of decimals], so range and step are compared as whole numbers.
const plain = (n) => {
  if (!Number.isFinite(n)) throw new RangeError(`min, max and step must be finite: ${n}`)
  const text = String(n)
  return /e/.test(text) ? n.toFixed(20).replace(/0+$/, '') : text
}
const decimals = (text) => (text.split('.')[1] ?? '').length
const units = (text, places) => {
  const [whole, fraction = ''] = text.replace('-', '').split('.')
  return BigInt(whole + fraction.padEnd(places, '0')) * (text.startsWith('-') ? -1n : 1n)
}

// An en-US draft: an optional sign (+, - or U+2212), ASCII digits, a full stop as the decimal mark, no grouping and no
// unit. The whole text must match. min, max and step are the field's own, given all three or not at all; steps
// count from min. Without them the field is the worked example: -12 to +12 in steps of 0.1.
export function parseDraft(text, { min, max, step } = { min: -12, max: 12, step: 0.1 }) {
  const limits = [min, max, step].map(plain)
  if (!(step > 0) || min > max) throw new RangeError(`not a field: min ${min}, max ${max}, step ${step}`)
  const draft = text.trim()
  if (!draft) return { ok: false, reason: 'empty' }
  const m = /^([+\-\u2212]?)(\d*)(?:\.(\d+))?$/.exec(draft)
  if (!m || !(m[2] || m[3])) return { ok: false, reason: 'not a number' }
  const number = `${m[1] === '-' || m[1] === MINUS ? '-' : ''}${m[2] || '0'}.${m[3] ?? '0'}`
  const places = Math.max(decimals(number), ...limits.map(decimals))
  const value = units(number, places), [low, high, stride] = limits.map((t) => units(t, places))
  if (value < low || value > high) return { ok: false, reason: 'range' }
  if ((value - low) % stride !== 0n) return { ok: false, reason: 'step' }
  return { ok: true, value: Number(number) || 0 }
}

// Enter or leaving the field commits. A draft that does not parse changes nothing but the reason.
export function commitDraft(value, draft, parse = parseDraft) {
  const read = parse(draft)
  return read.ok ? { value: read.value, reason: '' } : { value, reason: read.reason }
}

// What a machine reads: a value attribute, a data- value, an export.
export const serialize = (value) => String(value)

// A pair of numbers in one named pixel space. Pass the size of the output itself, after clipping and rounding, never
// the size of a zoomed preview. The numbers stay numbers; only this text holds the multiplication sign and the spaces.
const SPACES = { css: 'CSS px', image: 'image px' }
export function formatDimensions({ width, height, space }) {
  if (!Object.hasOwn(SPACES, space)) throw new Error(`unknown pixel space: ${space}`)
  return `${width} ${TIMES} ${height} ${SPACES[space]}`.replaceAll(' ', NBSP)
}
