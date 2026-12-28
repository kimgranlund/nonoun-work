// Curve geometry for figures: points, cubic and quadratic Beziers, closed shapes, and number formatting.
// A figure computes what it shows with these functions, so a claim in it (a tangent, a join, a crossing) holds.
//
// Points are [x, y] in SVG user units with y pointing DOWN, and the sign of a curvature follows that; use
// Math.abs() when only the size matters. A shape is a list of contours, a contour a list of segments, and a
// segment 2 points (line), 3 (quadratic) or 4 (cubic). The functions were ported from a Python original, whose
// results stand in geom-expected.json; geom.test.mjs compares every function with them.

export const KAPPA = 4 * (Math.sqrt(2) - 1) / 3;  // 0.5522847..., handle ratio for a quarter-circle cubic
const RAD = Math.PI / 180, DEG = 180 / Math.PI;
export const radians = (d) => d * RAD;
export const degrees = (r) => r * DEG;

// ---------- vectors
export const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
export const mul = (a, s) => [a[0] * s, a[1] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1];
export const cross = (a, b) => a[0] * b[1] - a[1] * b[0];
export const length = (a) => Math.hypot(a[0], a[1]);
export const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
export function unit(a) {
  const n = length(a);
  if (n === 0) throw new Error("zero-length vector");
  return [a[0] / n, a[1] / n];
}
/** Left normal of a direction (unit). */
export function normal(a) { const u = unit(a); return [-u[1], u[0]]; }

// ---------- cubic Bezier
export function cubic_point(p, t) {
  const [p0, p1, p2, p3] = p, mt = 1 - t;
  return [mt ** 3 * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t ** 3 * p3[0],
          mt ** 3 * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t ** 3 * p3[1]];
}
export function cubic_d1(p, t) {
  const [p0, p1, p2, p3] = p, mt = 1 - t;
  return [3 * mt * mt * (p1[0] - p0[0]) + 6 * mt * t * (p2[0] - p1[0]) + 3 * t * t * (p3[0] - p2[0]),
          3 * mt * mt * (p1[1] - p0[1]) + 6 * mt * t * (p2[1] - p1[1]) + 3 * t * t * (p3[1] - p2[1])];
}
export function cubic_d2(p, t) {
  const [p0, p1, p2, p3] = p;
  return [6 * (1 - t) * (p2[0] - 2 * p1[0] + p0[0]) + 6 * t * (p3[0] - 2 * p2[0] + p1[0]),
          6 * (1 - t) * (p2[1] - 2 * p1[1] + p0[1]) + 6 * t * (p3[1] - 2 * p2[1] + p1[1])];
}
/** Signed curvature k = cross(B', B'') / |B'|^3. Zero-speed points throw. */
export function curvature(p, t) {
  const d1 = cubic_d1(p, t), d2 = cubic_d2(p, t), sp = length(d1);
  if (sp < 1e-12) throw new Error(`zero speed at t=${t}: a handle sits on its node; use endpoint_curvature`);
  return cross(d1, d2) / sp ** 3;
}
/** Curvature at t=0 (end=0) or t=1 (end=1): k0 = (2/3) * cross(P1-P0, P2-P1) / |P1-P0|^3. */
export function endpoint_curvature(p, end = 0) {
  const [p0, p1, p2] = end === 0 ? p : [...p].reverse();
  const h = sub(p1, p0);
  if (length(h) < 1e-12) throw new Error("retracted handle: curvature at this end is undefined");
  const k = (2 / 3) * cross(h, sub(p2, p1)) / length(h) ** 3;
  return end === 0 ? k : -k;  // reversing direction flips the sign
}
/** Cubic approximating a quarter circle from angle a0 to a0+90 (SVG y-down angles). */
export function arc_quarter(center, r, a0_deg) {
  const a0 = radians(a0_deg), a1 = radians(a0_deg + 90);
  const p0 = [center[0] + r * Math.cos(a0), center[1] + r * Math.sin(a0)];
  const p3 = [center[0] + r * Math.cos(a1), center[1] + r * Math.sin(a1)];
  const t0 = [-Math.sin(a0), Math.cos(a0)], t1 = [-Math.sin(a1), Math.cos(a1)];
  return [p0, add(p0, mul(t0, KAPPA * r)), sub(p3, mul(t1, KAPPA * r)), p3];
}
/** A straight segment as a cubic with handles at 1/3 and 2/3 (curvature 0, tangent defined). */
export const line_cubic = (p0, p3) => [p0, lerp(p0, p3, 1 / 3), lerp(p0, p3, 2 / 3), p3];

/** Intersection of the two handle lines (P0->P1 and P3->P2). null if parallel. */
export function handle_crossing(p) {
  const [p0, p1, p2, p3] = p, d1 = sub(p1, p0), d2 = sub(p2, p3), den = cross(d1, d2);
  if (Math.abs(den) < 1e-12) return null;
  const s = cross(sub(p3, p0), d2) / den;
  return add(p0, mul(d1, s));
}
/** [|P0P1|/|P0T|, |P3P2|/|P3T|]: each handle against its distance to the crossing T. */
export function handle_tensions(p) {
  const t = handle_crossing(p);
  if (t === null) return null;
  const [p0, p1, p2, p3] = p;
  return [length(sub(p1, p0)) / length(sub(t, p0)), length(sub(p2, p3)) / length(sub(t, p3))];
}
/** Continuity where cubic a ends and cubic b starts: 'G0', 'G1', 'G2' (best that holds) or 'none'. */
export function join_continuity(a, b, tol = 1e-6) {
  if (length(sub(a[3], b[0])) > tol) return "none";
  const ta = sub(a[3], a[2]), tb = sub(b[1], b[0]);
  if (length(ta) < tol || length(tb) < tol) return "G0";
  if (Math.abs(cross(unit(ta), unit(tb))) > 1e-6 || dot(ta, tb) < 0) return "G0";
  const ka = endpoint_curvature(a, 1), kb = endpoint_curvature(b, 0);
  return Math.abs(ka - kb) <= Math.max(1e-6, 1e-3 * Math.max(Math.abs(ka), Math.abs(kb))) ? "G2" : "G1";
}
/** Curvature comb: [base, tip] teeth along -normal * k * scale (outside a convex curve). */
export function comb(p, scale, n = 40, t0 = 0.0, t1 = 1.0) {
  const teeth = [];
  for (let i = 0; i <= n; i++) {
    const t = t0 + (t1 - t0) * i / n, tt = Math.min(Math.max(t, 1e-4), 1 - 1e-4);
    const k = curvature(p, tt), base = cubic_point(p, t), nrm = normal(cubic_d1(p, tt));
    teeth.push([base, sub(base, mul(nrm, k * scale))]);
  }
  return teeth;
}
/** Parameters in (0, 1) where x'(t) = 0 or y'(t) = 0: {x: [...], y: [...]}, sorted. A double root is not an extremum. */
export function cubic_extrema(p, eps = 1e-12) {
  const out = {};
  for (const [axis, i] of [["x", 0], ["y", 1]]) {
    const w = p.map((c) => c[i]);
    const d0 = w[1] - w[0], d1 = w[2] - w[1], d2 = w[3] - w[2];
    const a = d0 - 2 * d1 + d2, b = 2 * (d1 - d0), c = d0;
    let roots = [];
    if (Math.abs(a) < eps) roots = [-c / b];           // a constant gives NaN or an infinity, which the range below drops
    else {
      const disc = b * b - 4 * a * c;
      if (disc > eps) { const s = Math.sqrt(disc); roots = [(-b - s) / (2 * a), (-b + s) / (2 * a)]; }
    }
    out[axis] = roots.filter((r) => eps < r && r < 1 - eps).sort((x, y) => x - y);
  }
  return out;
}
/** Exact bounding box [xmin, ymin, xmax, ymax] of contours of cubics (the curve's box, not its controls'). */
export function bounds(contours) {
  const xs = [], ys = [];
  for (const segs of contours) for (const sg of segs) {
    const e = cubic_extrema(sg);
    for (const t of [0.0, 1.0, ...e.x, ...e.y]) { const [x, y] = cubic_point(sg, t); xs.push(x); ys.push(y); }
  }
  return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)];
}
/** de Casteljau split at t: [left, right], together the same curve. */
export function split_cubic(p, t) {
  const [p0, p1, p2, p3] = p;
  const a = lerp(p0, p1, t), b = lerp(p1, p2, t), c = lerp(p2, p3, t);
  const d = lerp(a, b, t), e = lerp(b, c, t), m = lerp(d, e, t);
  return [[p0, a, d, m], [m, e, c, p3]];
}
/** Length of a cubic by summing n chords. */
export function arc_length(p, n = 256) {
  let s = 0, prev = cubic_point(p, 0);
  for (let i = 1; i <= n; i++) { const q = cubic_point(p, i / n); s += length(sub(q, prev)); prev = q; }
  return s;
}
export function quadratic_point(q, t) { return lerp(lerp(q[0], q[1], t), lerp(q[1], q[2], t), t); }
/** Degree elevation: the cubic that traces exactly the same curve as quadratic q. */
export function quadratic_to_cubic(q) {
  const [q0, q1, q2] = q;
  return [q0, lerp(q0, q1, 2 / 3), lerp(q2, q1, 2 / 3), q2];
}
/** n quadratics joined smoothly that approximate cubic p: [quads, their middle points]. */
export function cubic_to_quadratics(p, n) {
  if (n < 1) throw new Error("n must be at least 1");
  const pieces = []; let rest = p, done = 0.0;
  for (let i = 1; i < n; i++) {
    const t = i / n; let left;
    [left, rest] = split_cubic(rest, (t - done) / (1 - done));
    pieces.push(left); done = t;
  }
  pieces.push(rest);
  const offs = pieces.map((c) => mul(sub(mul(add(c[1], c[2]), 3), add(c[0], c[3])), 0.25));
  const ons = [p[0]];
  for (let i = 0; i < n - 1; i++) ons.push(lerp(offs[i], offs[i + 1], 0.5));
  ons.push(p[3]);
  return [offs.map((o, i) => [ons[i], o, ons[i + 1]]), offs];
}
/** Line (2 points), quadratic (3) or cubic (4) segment as an exactly equivalent cubic. */
export function as_cubic(seg) {
  if (seg.length === 4) return seg;
  if (seg.length === 3) return quadratic_to_cubic(seg);
  if (seg.length === 2) return line_cubic(seg[0], seg[1]);
  throw new Error(`segment with ${seg.length} points; expected 2, 3 or 4`);
}
const GAUSS = [[-Math.sqrt(3 / 5), 5 / 9], [0.0, 8 / 9], [Math.sqrt(3 / 5), 5 / 9]];
/** Exact signed area of a closed contour; positive is counterclockwise in y-up (clockwise as drawn in SVG). */
export function signed_area(segments) {
  let total = 0.0;
  for (const seg of segments) {
    const c = as_cubic(seg);
    for (const [xi, wt] of GAUSS) {
      const t = 0.5 * (xi + 1), [x, y] = cubic_point(c, t), [dx, dy] = cubic_d1(c, t);
      total += 0.5 * wt * (x * dy - y * dx);
    }
  }
  return 0.5 * total;
}
/** 'counterclockwise', 'clockwise' or 'undefined'; y_up must be stated (false for SVG). */
export function contour_direction(segments, y_up, tol = 1e-9) {
  if (typeof y_up !== "boolean") throw new TypeError("y_up must be true or false (SVG); fix: pass it");
  const a = signed_area(segments);
  if (Math.abs(a) <= tol) return "undefined";
  return (a > 0) === y_up ? "counterclockwise" : "clockwise";
}
/** Transform carrying a1 to b1 (and a2 to b2): [f, scale, angle_deg]. */
export function similarity(a1, b1, a2 = null, b2) {
  if (a2 === null) { const d = sub(b1, a1); return [(p) => add(p, d), 1.0, 0.0]; }
  const u = sub(a2, a1), v = sub(b2, b1);
  if (length(u) === 0) throw new Error("the two source pins coincide");
  const k = length(v) / length(u);
  const ang = Math.atan2(v[1], v[0]) - Math.atan2(u[1], u[0]);
  const c = Math.cos(ang) * k, s_ = Math.sin(ang) * k;
  const f = (p) => { const q = sub(p, a1); return add(b1, [q[0] * c - q[1] * s_, q[0] * s_ + q[1] * c]); };
  return [f, k, degrees(ang)];
}
/** Where the ray from the centre of rect [x, y, w, h] toward a point leaves the rectangle. */
export function rect_edge(rect, toward) {
  const [x, y, w, h] = rect, c = [x + w / 2, y + h / 2], d = sub(toward, c);
  if (d[0] === 0 && d[1] === 0) throw new Error("toward is the rectangle's centre");
  return add(c, mul(d, Math.min(w / 2 / Math.abs(d[0]), h / 2 / Math.abs(d[1]))));
}
/** Point-by-point interpolation of two contours of cubics (needs equal segment counts). */
export function interpolate_contour(a, b, t) {
  if (a.length !== b.length) throw new Error(`incompatible: ${a.length} segments against ${b.length}`);
  return a.map((sa, i) => sa.map((p, j) => lerp(p, b[i][j], t)));
}
const minBy = (xs, f) => { let best = xs[0], bv = f(best); for (const x of xs) { const v = f(x); if (v < bv) { best = x; bv = v; } } return best; };
const maxBy = (xs, f) => { let best = xs[0], bv = f(best); for (const x of xs) { const v = f(x); if (v > bv) { best = x; bv = v; } } return best; };
function closest_on_cubic(c, q, coarse = 24, iters = 40) {
  const f = (t) => length(sub(cubic_point(c, t), q));
  const ts = []; for (let i = 0; i <= coarse; i++) ts.push(i / coarse);
  const best_t = minBy(ts, f);
  let lo = Math.max(0.0, best_t - 1 / coarse), hi = Math.min(1.0, best_t + 1 / coarse);
  const g = (Math.sqrt(5) - 1) / 2;
  for (let k = 0; k < iters; k++) {
    const m1 = hi - g * (hi - lo), m2 = lo + g * (hi - lo);
    if (f(m1) < f(m2)) hi = m2; else lo = m1;
  }
  return Math.min(f(best_t), f(0.5 * (lo + hi)));
}
function outline_cubics(outline) {
  const cubics = outline.flatMap((contour) => contour.map(as_cubic));
  if (!cubics.length) throw new Error("outline has no segments; an empty outline cannot match anything");
  return cubics;
}
const control_box = (c) => [Math.min(...c.map((p) => p[0])), Math.min(...c.map((p) => p[1])), Math.max(...c.map((p) => p[0])), Math.max(...c.map((p) => p[1]))];
/** Shape difference between two outlines (lists of contours of 2-, 3- or 4-point segments): {max, mean}. */
export function outline_distance(a, b, n = 32) {
  const ca = outline_cubics(a), cb = outline_cubics(b), ds = [];
  for (const [src, dst] of [[ca, cb], [cb, ca]])
    for (const c of src) for (let i = 0; i <= n; i++) { const q = cubic_point(c, i / n); ds.push(Math.min(...dst.map((d) => closest_on_cubic(d, q)))); }
  return { max: Math.max(...ds), mean: ds.reduce((s, x) => s + x, 0) / ds.length };
}
export const outlines_match = (a, b, tol, n) => outline_distance(a, b, n).max <= tol;

// ---------- containment and flatness
const closed = (segments, tol = 1e-9) => segments.length > 0 && length(sub(segments.at(-1).at(-1), segments[0][0])) <= tol;

/** Winding number of a closed contour around q (ray toward +x; curves counted exactly). */
export function winding_number(segments, q) {
  let w = 0;
  for (const seg of segments) {
    const c = as_cubic(seg), ts = [0.0, ...cubic_extrema(c).y, 1.0];
    for (let k = 1; k < ts.length; k++) {
      const t0 = ts[k - 1], t1 = ts[k];
      const y0 = cubic_point(c, t0)[1], y1 = cubic_point(c, t1)[1];
      const up = y1 > y0, lo = up ? y0 : y1, hi = up ? y1 : y0;
      if (!(lo <= q[1] && q[1] < hi)) continue;
      let a = t0, b = t1;
      for (let i = 0; i < 60; i++) { const m = 0.5 * (a + b); if ((cubic_point(c, m)[1] < q[1]) === up) a = m; else b = m; }
      if (cubic_point(c, 0.5 * (a + b))[0] > q[0]) w += up ? 1 : -1;
    }
  }
  return w;
}
export const point_in_contour = (segments, q) => winding_number(segments, q) !== 0;
/** Total winding of q over every closed contour; nonzero means filled. */
export const total_winding = (contours, q) => contours.filter((c) => closed(c)).reduce((s, c) => s + winding_number(c, q), 0);

function inside_point(segments) {
  const seg = maxBy(segments, (s) => length(sub(s.at(-1), s[0])));
  return cubic_point(as_cubic(seg), 0.37);
}
/** The holes of a shape: [found, reports]; a contour that breaks the nesting is reported, not guessed. */
export function holes(contours, y_up = true, tol) {
  const info = [], reports = [];
  contours.forEach((c, i) => {
    if (!closed(c)) { reports.push({ contour: i, reason: "open contour" }); info.push(null); return; }
    const d = contour_direction(c, y_up, tol);
    if (d === "undefined") { reports.push({ contour: i, reason: "zero area" }); info.push(null); return; }
    info.push({ dir: d, area: signed_area(c), box: bounds([c.map(as_cubic)]) });
  });
  const found = [];
  contours.forEach((c, i) => {
    if (info[i] === null) return;
    const q = inside_point(c), outers = [];
    contours.forEach((o, j) => {
      if (j === i || info[j] === null) return;
      const bi = info[i].box, bj = info[j].box;
      if (!(bj[0] <= bi[0] && bj[1] <= bi[1] && bi[2] <= bj[2] && bi[3] <= bj[3])) return;
      if (point_in_contour(o, q)) outers.push(j);
    });
    if (!outers.length) return;
    const depth = outers.length, smallest = minBy(outers, (j) => Math.abs(info[j].area));
    const opposite = info[i].dir !== info[smallest].dir;
    if (depth % 2 === 1 && opposite) found.push({ contour: i, enclosing: smallest, area: info[i].area });
    else if (depth % 2 === 1) reports.push({ contour: i, reason: `inside contour ${smallest} with the same direction: overlap or wrong direction` });
    else if (!opposite) reports.push({ contour: i, reason: `filled shape with the same direction as the hole ${smallest} around it` });
  });
  return [found, reports];
}
/** Largest distance of a segment's control points from its chord. */
export function flatness(seg) {
  const c = as_cubic(seg), ch = sub(c[3], c[0]), L = length(ch);
  if (L === 0) return Math.max(...c.map((p) => length(sub(p, c[0]))));
  return Math.max(...[c[1], c[2]].map((p) => Math.abs(cross(ch, sub(p, c[0]))) / L));
}
// ---------- thickness, crossings, contour structure
/** Distances along a ray at which it crosses the outline of the closed contours, sorted. */
export function ray_hits(contours, origin, direction) {
  const u = unit(direction), rot = (p) => [dot(sub(p, origin), u), cross(u, sub(p, origin))];
  const out = [];
  for (const c of contours) {
    if (!closed(c)) continue;
    for (const seg of c) {
      const cc = as_cubic(seg).map(rot), ts = [0.0, ...cubic_extrema(cc).y, 1.0];
      for (let k = 1; k < ts.length; k++) {
        const t0 = ts[k - 1], t1 = ts[k], y0 = cubic_point(cc, t0)[1], y1 = cubic_point(cc, t1)[1];
        if (!(Math.min(y0, y1) <= 0 && 0 < Math.max(y0, y1))) continue;
        let a = t0, b = t1; const up = y1 > y0;
        for (let i = 0; i < 60; i++) { const m = 0.5 * (a + b); if ((cubic_point(cc, m)[1] < 0) === up) a = m; else b = m; }
        const x = cubic_point(cc, 0.5 * (a + b))[0];
        if (x > 1e-9) out.push(x);
      }
    }
  }
  return out.sort((x, y) => x - y);
}
/** Perpendicular thickness of the shape at parameter t of segment seg, into the filled side; null if degenerate. */
export function thickness(contours, seg, t, probe = 0.5) {
  const c = as_cubic(seg), p = cubic_point(c, t);
  let n = normal(cubic_d1(c, t));
  if (total_winding(contours, add(p, mul(n, probe))) === 0) {
    n = mul(n, -1);
    if (total_winding(contours, add(p, mul(n, probe))) === 0) return null;
  }
  return ray_hits(contours, p, n).find((h) => h > probe * 0.01);
}
export function thickness_profile(contours, index, samples = 8) {
  const out = [];
  for (const seg of contours[index]) for (let k = 0; k < samples; k++) {
    const t = (k + 0.5) / samples;
    out.push([cubic_point(as_cubic(seg), t), thickness(contours, seg, t)]);
  }
  return out;
}
const boxes_meet = (a, b) => a[0] <= b[2] && b[0] <= a[2] && a[1] <= b[3] && b[1] <= a[3];
/** Points where cubics a and b cross, by subdividing their control hulls down to tol units. */
export function cubics_intersect(a, b, tol = 1e-3, budget = 200000) {
  const pts = [], stack = [[a, b]]; let seen = 0;
  while (stack.length) {
    const [x, y] = stack.pop(); seen++;
    if (seen > budget) throw new Error("cubics_intersect: subdivision budget exceeded");
    const ba = control_box(x), bb = control_box(y);
    if (!boxes_meet(ba, bb)) continue;
    if (Math.max(ba[2] - ba[0], ba[3] - ba[1]) <= tol && Math.max(bb[2] - bb[0], bb[3] - bb[1]) <= tol) {
      pts.push(lerp(lerp(x[0], x[3], 0.5), lerp(y[0], y[3], 0.5), 0.5)); continue;
    }
    const [a1, a2] = split_cubic(x, 0.5), [b1, b2] = split_cubic(y, 0.5);
    for (const p of [a1, a2]) for (const q of [b1, b2]) stack.push([p, q]);
  }
  const merged = [];
  for (const q of pts) if (merged.every((m) => length(sub(q, m)) > 10 * tol)) merged.push(q);
  return merged;
}
/** Pairs of closed contours whose outlines cross: [{contours: [i, j], points}]. */
export function find_overlaps(contours, tol) {
  const cs = contours.map((c) => (closed(c) ? c.map(as_cubic) : null)), out = [];
  for (let i = 0; i < cs.length; i++) for (let j = i + 1; j < cs.length; j++) {
    if (!cs[i] || !cs[j]) continue;
    const pts = [];
    for (const a of cs[i]) for (const b of cs[j]) pts.push(...cubics_intersect(a, b, tol));
    if (pts.length) out.push({ contours: [i, j], points: pts });
  }
  return out;
}
/** Per contour: [closed, points on the curve, control points]. */
export const contour_structure = (contours) => contours.map((c) => {
  const cl = closed(c);
  return [cl, c.length + (cl ? 0 : 1), c.reduce((s, x) => s + x.length - 2, 0)];
});
export const structure_differs = (a, b) => JSON.stringify(contour_structure(a)) !== JSON.stringify(contour_structure(b));

// ---------- number formatting and SVG path output
/** v with nd decimals, like toFixed, but an exact tie rounds half to even. */
export function fixed(v, nd = 0) {
  const neg = v < 0 || Object.is(v, -0), r = Math.abs(v).toFixed(nd);
  const exact = Math.abs(v).toFixed(100), i = exact.indexOf(".");
  let out = r;
  if (/^50*$/.test(exact.slice(i + 1 + nd))) {                 // an exact tie: round half to even
    const head = exact.slice(0, i + 1 + nd).replace(/\.$/, "");
    if (head.at(-1) % 2 === 0) out = head;
  }
  return (neg ? "-" : "") + out;
}
export function fmt(v, nd = 2) {
  let s = fixed(v, nd);
  if (s.includes(".")) s = s.replace(/0+$/, "").replace(/\.$/, "");
  return s === "-0" ? "0" : s;
}
export const pt = (p, nd) => `${fmt(p[0], nd)} ${fmt(p[1], nd)}`;
export const path_cubic = (p, move = true, nd) => `${move ? `M${pt(p[0], nd)} ` : ""}C${pt(p[1], nd)} ${pt(p[2], nd)} ${pt(p[3], nd)}`;
export const polyline = (points, nd) => "M" + points.map((q) => pt(q, nd)).join(" L");
/** v as a percentage with nd decimals. */
export const pct = (v, nd) => fixed(v * 100, nd) + "%";
/** v with nd decimals and thousands separators. */
export function grouped(v, nd) {
  const [i, d] = fixed(v, nd).split("."), neg = i.startsWith("-"), digits = neg ? i.slice(1) : i;
  return (neg ? "-" : "") + digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (d !== undefined ? "." + d : "");
}
