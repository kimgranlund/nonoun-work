import './node-version.mjs';
// Worked cubic studies in source coordinates. Each input is four ordered [x,y] points.
const delta = (a, b) => [a[0] - b[0], a[1] - b[1]]
const cross = ([x, y], [u, v]) => x * v - y * u
const length = v => Math.hypot(...v)

export function splitCubic([p, a, b, q], s) {
  if (!(s > 0 && s < 1)) throw new RangeError('Expected an interior split')
  const mix = (u, v) => u.map((x, i) => x + s * (v[i] - x))
  const l = mix(p, a), m = mix(a, b), r = mix(b, q)
  const left = mix(l, m), right = mix(m, r)
  const anchor = mix(left, right)
  return [[p, l, left, anchor], [anchor, right, r, q]]
}

// The first two differences determine velocity and acceleration at either end.
export function endpoint(cubic, end) {
  const [a, b, c] = end === 'start' ? cubic : cubic.slice(1)
  const first = delta(b, a), second = delta(c, b)
  const v = (end === 'start' ? first : second).map(x => 3 * x)
  const acceleration = delta(second, first).map(x => 6 * x)
  const speed = length(v)
  if (!speed) return null
  return { direction: v.map(x => x / speed), curvature: cross(v, acceleration) / speed ** 3 }
}

// Solve p + s*u = q + t*v. Only compare corresponding segments.
export function tension([p, a, b, q]) {
  const u = delta(a, p), v = delta(b, q), span = delta(q, p)
  const det = cross(u, v)
  if (!det) return null
  const s = cross(span, v) / det, t = cross(span, u) / det
  if (!s || !t) return null
  return {
    intersection: p.map((x, i) => x + s * u[i]),
    lengths: [length(u), length(v)],
    ratios: [1 / Math.abs(s), 1 / Math.abs(t)]
  }
}
