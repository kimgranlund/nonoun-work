// Generated copy of plugins/dev-tools/skills/chrome-extension/scripts/export-checks.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// The verdicts verify.mjs gives an exported crop and a clipboard summary, kept apart from the browser so that
// export-checks.test.mjs runs the same code offline. Each verdict is 'ok' or the reason it is not.

// The fixture page's marked block in CSS px: its left half is one colour, its right half the other.
export const TARGET = { x: 100, y: 80, width: 120, height: 60, left: [0xd0, 0x02, 0x1b], right: [0x00, 0x47, 0xab] }
const COLOUR_TOLERANCE = 16 // per RGB channel
const SCALE_TOLERANCE = 1e-6 // absolute, per axis

const near = (a, b) => a.every((v, i) => Math.abs(v - b[i]) <= COLOUR_TOLERANCE)
const whole = (v) => Math.abs(v - Math.round(v)) < 1e-6
// Bitmap pixels ignored beside each edge and the seam of one axis. Where the scale puts them all on whole pixels a
// correct crop is exact, so none; otherwise rounding moves an edge by less than one pixel, so one.
const rounding = (scale, start, size) => [start, start + size / 2, start + size].every((edge) => whole(edge * scale)) ? 0 : 1

// An image matches when it has the target's size at this scale and every pixel, out to all four edges, shows the
// colour of its half. Background at any edge means the crop was displaced.
export function judge(img, sx, sy) {
  const width = Math.round(TARGET.width * sx), height = Math.round(TARGET.height * sy)
  if (img.width !== width || img.height !== height) return `size ${img.width}x${img.height}, expected ${width}x${height}`
  const ax = rounding(sx, TARGET.x, TARGET.width), ay = rounding(sy, TARGET.y, TARGET.height), seam = TARGET.width * sx / 2
  if (seam < 2 * ax + 1 || height < 2 * ay + 1) return `size ${width}x${height} is too small to check`
  for (let y = ay; y < height - ay; y++) for (let x = ax; x < width - ax; x++) {
    const side = x + 1 <= seam - ax + 1e-6 ? 'left' : x >= seam + ax - 1e-6 ? 'right' : null
    if (!side) continue
    const seen = img.at(x, y)
    if (!near(seen, TARGET[side])) return `colour ${seen} at ${x},${y} of ${width}x${height}, expected ${TARGET[side]} (${side} half)`
  }
  return 'ok'
}

// Cuts the target out of a full capture with the given scale and judges it.
export function crop(img, sx, sy) {
  const x = Math.round(TARGET.x * sx), y = Math.round(TARGET.y * sy), width = Math.round(TARGET.width * sx), height = Math.round(TARGET.height * sy)
  const rect = `${x},${y} ${width}x${height}`
  if (x + width > img.width || y + height > img.height) return { rect, verdict: `out of bounds of ${img.width}x${img.height}` }
  return { rect, verdict: judge({ width, height, at: (cx, cy) => img.at(x + cx, y + cy) }, sx, sy) }
}

// Compares the summary read back from the clipboard with the decoded bitmap and the CSS viewport, both measured by
// the caller: the panel's own numbers are what is under test.
export function validateSummary({ status, text, bitmap, css }) {
  if (status !== 'copied') return `status ${JSON.stringify(status)}, expected "copied"`
  let copied
  try { copied = JSON.parse(text) } catch { return 'the clipboard text is not JSON' }
  if (copied?.kind !== 'synthetic-crop') return `kind ${JSON.stringify(copied?.kind)}, expected "synthetic-crop"`
  for (const side of ['width', 'height']) {
    const got = copied.bitmap?.[side]
    if (!Number.isInteger(got) || got !== bitmap[side]) return `bitmap.${side} ${JSON.stringify(got)}, measured ${bitmap[side]}`
  }
  for (const [axis, side] of [['x', 'width'], ['y', 'height']]) {
    const got = copied.scale?.[axis], measured = bitmap[side] / css[side]
    if (!Number.isFinite(got) || !(Math.abs(got - measured) <= SCALE_TOLERANCE)) return `scale.${axis} ${JSON.stringify(got)}, measured ${measured}`
  }
  return 'ok'
}
