// The worked example for signed values, their editing, and dimensions. No dependency; runs in Node and in a page.
//
// Four forms of one number stay apart: the committed value (a Number), the text a reader sees (formatSigned), the draft
// being typed (raw text, untouched until commitDraft) and the text a machine reads (serialize, ASCII).

const MINUS = '\u2212', TIMES = '\u00D7', NBSP = '\u00A0'

// Display only. The minus is a part of the formatted number, not always its first character: ar-EG and he-IL put a
// direction mark before it. Swap that part and keep every other one.
export function formatSigned(value, locale = 'en-US', options = {}) {
  return new Intl.NumberFormat(locale, { signDisplay: 'exceptZero', maximumFractionDigits: 1, ...options })
    .formatToParts(value).map((p) => (p.type === 'minusSign' ? MINUS : p.value)).join('')
}

// An en-US draft: an optional sign (+, - or U+2212), ASCII digits, a full stop as the decimal mark, no grouping and no
// unit. The whole text must match. Range and step are checked in integer tenths read from the digits, so 0.1 is exact.
export function parseDraft(text, { maxTenths = 120 } = {}) {
  const draft = text.trim()
  if (!draft) return { ok: false, reason: 'empty' }
  const m = /^([+\-\u2212]?)(\d*)(?:\.(\d+))?$/.exec(draft)
  if (!m || !(m[2] || m[3])) return { ok: false, reason: 'not a number' }
  const [, sign, whole, fraction = ''] = m
  if (/[1-9]/.test(fraction.slice(1))) return { ok: false, reason: 'step' }
  const tenths = Number(whole) * 10 + Number(fraction[0] ?? 0)
  if (tenths > maxTenths) return { ok: false, reason: 'range' }
  return { ok: true, value: tenths === 0 ? 0 : (sign === '-' || sign === MINUS ? -tenths : tenths) / 10 }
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
