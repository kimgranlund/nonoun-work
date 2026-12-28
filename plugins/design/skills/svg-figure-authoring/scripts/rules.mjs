// The checks. They read the scene, whose elements carry what the kit recorded about them, and the style.
// Every finding reads 'rule: message; fix: ...'. A figure can accept one finding with an entry in its `allow` list,
// {rule, match, reason}; an entry that lacks a part, hits nothing or hits several findings is a finding itself.
import { outline } from "./style.mjs";
import { sub, unit, dot, cross, length, lerp, fmt } from "./geom.mjs";

// ---------- shapes: a polygon runs clockwise on the page, so its inside is to the right of each edge
const edges = (poly) => poly.map((a, i) => [a, poly[(i + 1) % poly.length]]);
const depth = (p, [a, b]) => cross(unit(sub(b, a)), sub(p, a));
/** Does the segment pq run through the polygon, deeper than `by` units? */
function crosses(p, q, poly, by) {
  let from = 0, to = 1;
  for (const e of edges(poly)) {
    const dp = depth(p, e) - by, dq = depth(q, e) - by;
    if (dp <= 0 && dq <= 0) return false;
    if (dp < 0) from = Math.max(from, dp / (dp - dq));
    if (dq < 0) to = Math.min(to, dp / (dp - dq));
  }
  return to > from;
}
/** Distance from p to the nearest point of the polygon's outline. */
const distance = (p, poly) => Math.min(...edges(poly).map(([a, b]) => {
  const d = sub(b, a), t = dot(sub(p, a), d) / dot(d, d);
  return length(sub(p, lerp(a, b, Math.min(1, Math.max(0, t)))));
}));
const overlap = (a, b, by) => a[0] + by < b[0] + b[2] && b[0] + by < a[0] + a[2] && a[1] + by < b[1] + b[3] && b[1] + by < a[1] + a[3];
/** Does the outline cut the label's box? A pixel at each edge of the box is free. */
function cut([x, y, w, h], poly) {
  const label = outline([x + 1, y + 1, w - 2, h - 2]);
  return edges(poly).some(([a, b]) => crosses(a, b, label, 0));
}
const show = (v) => `[${v.map((n) => fmt(n, 1)).join(", ")}]`;

// ---------- layout
function layout(scene, found) {
  const { w, h, title, desc, body } = scene;
  if (!title?.trim()) found("title", "the figure has no title", "give one; a screen reader announces it");
  if (!desc?.trim()) found("desc", "the figure has no description", "say what a sighted reader would conclude from it");
  const labels = body.filter((e) => e.tag === "text").map((e) => ({ s: e.text, box: e.meta.box }));
  const meta = (k) => body.filter((e) => e.meta?.[k]).map((e) => e.meta[k]);
  const boxes = meta("node"), arrows = meta("arrow"), routes = meta("route");

  const outside = ([x, y, bw, bh]) => !(x >= 0 && y >= 0 && x + bw <= w && y + bh <= h);
  for (const t of labels) if (outside(t.box)) found("off-canvas", `label '${t.s}' at ${show(t.box)} runs off the ${w} x ${h} canvas`, "shorten it, move it in, or widen the canvas");
  for (const b of boxes) if (outside(b.r)) found("off-canvas", `box ${b.id} runs off the canvas`, "move it in or widen the canvas");
  for (const a of arrows) if (outside([...a.tip, 0, 0])) found("off-canvas", `the arrow tip ${show(a.tip)} is off the canvas`, "move it in or widen the canvas");
  labels.forEach((a, i) => labels.slice(i + 1).forEach((b) => {
    if (overlap(a.box, b.box, 1)) found("label-overlap", `'${a.s}' and '${b.s}' overlap`, "move or shorten one; widths are estimates");
  }));
  boxes.forEach((a, i) => boxes.slice(i + 1).forEach((b) => {
    if (overlap(a.r, b.r, 1)) found("box-overlap", `boxes ${a.id} and ${b.id} overlap`, "move one");
  }));
  for (const t of labels) for (const b of boxes) if (cut(t.box, b.poly)) found("label-over-box", `label '${t.s}' lies across the edge of box ${b.id}`, "move it in or out, shorten it, or widen the box");
  for (const { tip, target } of arrows) if (target && distance(tip, target) > 4)
    found("dangling-arrow", `the arrow tip ${show(tip)} is ${fmt(distance(tip, target), 1)} units from its target`, "end it at the edge of the target, at most 4 units away");
  for (const r of routes) for (const b of boxes) if (r.some((p, i) => i && crosses(r[i - 1], p, b.poly, 2)))
    found("edge-through-box", `the arrow to ${show(r.at(-1))} runs through box ${b.id}`, "lead it around the box, or name other sides");
}

// ---------- contrast in both themes (WCAG 2.x): text on every surface it can stand on, and the lines a reader follows
const TEXT_MIN = 4.5, LINE_MIN = 3;
const LINES = ["fig-outline", "fig-box", "fig-box-hi", "fig-arrow", "fig-arrow-hi", "fig-arrow-head", "fig-arrow-hi-head"];
function luminance(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((u) => (u <= 0.04045 ? u / 12.92 : ((u + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
export function ratio(a, b) {
  const [light, dark] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (light + 0.05) / (dark + 0.05);
}
function contrast(scene, { tokens, classes }, found) {
  const used = new Set(scene.body.map((e) => `${e.tag === "text" ? "text" : "line"} ${e.attrs.class}`));
  for (const entry of used) for (const theme of ["dark", "light"]) {
    const [kind, cls] = entry.split(" ");
    if (kind === "line" && !LINES.includes(cls)) continue;
    const { fill, stroke } = classes[cls], token = kind === "text" ? fill : stroke ?? fill, min = kind === "text" ? TEXT_MIN : LINE_MIN;
    for (const surface of kind === "text" ? ["bg", "panel"] : ["bg"]) {
      const r = Object.hasOwn(tokens[theme], token) ? ratio(tokens[theme][token], tokens[theme][surface]) : 1;
      if (r < min) found("contrast", `${theme} theme: ${kind} in ${cls} (${token}) on ${surface} is ${r.toFixed(2)}:1, under ${min}:1`, "choose a stronger colour for that token in the style file");
    }
  }
}

/** Every finding of a scene in one style, less the ones its `allow` list accepts. */
export function check(scene, theme, allow = []) {
  let findings = [];
  const found = (rule, msg, fix) => findings.push(`${rule}: ${msg}; fix: ${fix}`);
  layout(scene, found);
  contrast(scene, theme, found);
  const wrong = [];
  for (const entry of allow) {
    const { rule, match, reason, ...rest } = entry ?? {};
    const name = `allow: ${JSON.stringify(entry)}`;
    if (![rule, match, reason].every((v) => typeof v === "string" && v.trim()) || Object.keys(rest).length) { wrong.push(`${name} is not complete; fix: give exactly rule, match (a part of the one finding) and reason`); continue; }
    const hits = findings.filter((f) => f.startsWith(`${rule}: `) && f.includes(match));
    if (hits.length === 0) wrong.push(`${name} is not used; fix: remove it`);
    else if (hits.length > 1) wrong.push(`${name} fits ${hits.length} findings; fix: make match name one of them`);
    else findings = findings.filter((f) => f !== hits[0]);
  }
  return [...findings, ...wrong];
}
