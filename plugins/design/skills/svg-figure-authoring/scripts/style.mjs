// The style and the drawing kit. Every figure draws through the kit, so all of them share line weights, type and
// both themes. The kit is made for one style: makeKit(loadStyle(own)), where `own` is a project's style file.
//
// A primitive returns an element, a plain object {tag, attrs, text?, meta?}. A figure is a scene
// {w, h, title, desc, body: [element, ...]} that render() writes as SVG. `meta` never reaches the SVG: it holds
// what the checks in rules.mjs measure (a label's box, an arrow's tip and target, the outline of a box).
import { readFileSync } from "node:fs";
import { add, sub, mul, unit, length, radians, rect_edge, pt, fmt, path_cubic, polyline } from "./geom.mjs";

// ---------- the style: assets/style.json with a project's own values laid over it
const BASE = JSON.parse(readFileSync(new URL("../assets/style.json", import.meta.url), "utf8"));
const NUMBER = /^(\d+|\d*\.\d+)$/;
// What a class may set. Nothing here can end the rule or the <style> element, or load a file.
const PROPERTIES = {
  "fill": /^[a-z0-9-]+$/, "stroke": /^[a-z0-9-]+$/, "stroke-width": NUMBER, "stroke-dasharray": /^(none|\d+( \d+)*)$/,
  "stroke-linejoin": /^(miter|round|bevel)$/, "stroke-linecap": /^(butt|round|square)$/,
  "font-size": /^\d+(\.\d+)?px$/, "font-weight": /^[1-9]00$/,
};
export const isObject = (v) => v !== null && typeof v === "object" && !Array.isArray(v);

/** The default style with a project's own tokens, classes and font over it; stops at the first wrong value. */
export function loadStyle(own = {}) {
  const need = (ok, msg) => { if (!ok) throw new Error(`style: ${msg}`); };
  const keys = (v, where, names) => {
    need(isObject(v), `${where} must be an object; fix: write it as { ... }`);
    for (const k of Object.keys(v)) need(names.includes(k), `unknown key '${k}' in ${where}; fix: use one of ${names.join(", ")}`);
  };
  keys(own, "the file", ["font", "tokens", "classes"]);
  const { font = BASE.font, tokens = {}, classes = {} } = own;
  need(/^[\w ,'"-]+$/.test(font), `font '${font}'; fix: write a list of font names with letters, digits, spaces, commas, quotes and -`);
  keys(tokens, "tokens", ["dark", "light"]);
  const theme = { font, tokens: {}, classes: { ...BASE.classes } };
  for (const t of ["dark", "light"]) {
    theme.tokens[t] = { ...BASE.tokens[t], ...tokens[t] };
    for (const [k, v] of Object.entries(theme.tokens[t])) {
      need(/^[a-z][a-z0-9-]*$/.test(k) && k !== "none", `token name '${k}'; fix: use lower-case letters, digits and -, and not 'none'`);
      need(/^#[0-9a-f]{6}$/i.test(v), `token '${k}' in ${t} is '${v}'; fix: write it as #rrggbb`);
    }
  }
  for (const [a, b] of [["dark", "light"], ["light", "dark"]])
    for (const k of Object.keys(theme.tokens[a])) need(Object.hasOwn(theme.tokens[b], k), `token '${k}' is in ${a} and not in ${b}; fix: give it a colour in both`);
  need(isObject(classes), "classes must be an object; fix: write it as { ... }");
  for (const [cls, props] of Object.entries(classes)) {
    need(/^fig-[a-z0-9-]+$/.test(cls), `class '${cls}'; fix: start its name with fig- and use lower-case letters, digits and -`);
    keys(props, `class '${cls}'`, Object.keys(PROPERTIES));
    for (const [k, v] of Object.entries(props)) {
      need(PROPERTIES[k].test(v), `${k} of '${cls}' is '${v}'; fix: write a value that matches ${PROPERTIES[k].source}`);
      if (k === "fill" || k === "stroke") need(v === "none" || Object.hasOwn(theme.tokens.dark, v), `${k} of '${cls}' is '${v}', which is no token; fix: add it to tokens in dark and light, or write none`);
    }
    theme.classes[cls] = { ...theme.classes[cls], ...props };
  }
  return theme;
}

function css({ font, tokens, classes }) {
  const rules = (t, colourOnly) => Object.entries(classes).map(([cls, props]) => {
    const decl = Object.entries(props).filter(([, v]) => !colourOnly || Object.hasOwn(t, v)).map(([k, v]) => `${k}:${Object.hasOwn(t, v) ? t[v] : v}`);
    return decl.length ? `.${cls}{${decl.join(";")}}` : "";
  }).join("");
  return `svg{font-family:${font}}${rules(tokens.dark, false)}@media (prefers-color-scheme: light){${rules(tokens.light, true)}}`;
}

// ---------- writing the SVG
function esc(v) {
  const s = String(v);
  if (/[\0-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\p{Cs}]/u.test(s)) throw new Error(`${JSON.stringify(s)} holds a character that SVG cannot carry; fix: remove the control character`);
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
}
const value = (v, where) => {
  const s = typeof v === "number" ? fmt(v) : v;
  if (/NaN|Infinity/.test(s)) throw new Error(`${where} is ${s}; fix: find the calculation that gave no number`);
  return esc(s);
};

/** A scene as a standalone SVG: title and desc first, literal colours, no width or height. */
export function render({ w, h, title, desc, body }, theme) {
  const lines = body.map(({ tag, attrs, text }) => {
    const a = Object.entries(attrs).map(([k, v]) => ` ${k}="${value(v, `${k} of a ${tag}`)}"`).join("");
    return text === undefined ? `<${tag}${a}/>` : `<${tag}${a}>${esc(text)}</${tag}>`;
  });
  const [width, height] = [value(w, "the width"), value(h, "the height")];
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${height}" role="img">\n`
    + `<title>${esc(title)}</title>\n<desc>${esc(desc)}</desc>\n<style>${css(theme)}</style>\n`
    + `<rect class="fig-bg" width="${width}" height="${height}"/>\n${lines.join("\n")}\n</svg>\n`;
}

// ---------- shapes
/** The drawn outline of a box r = [x, y, w, h] as a polygon, clockwise on the page. The arcs of a terminal are sampled. */
export function outline([x, y, w, h], shape) {
  if (shape === "decision") return [[x + w / 2, y], [x + w, y + h / 2], [x + w / 2, y + h], [x, y + h / 2]];
  if (shape === "io") return [[x + 10, y], [x + w, y], [x + w - 10, y + h], [x, y + h]];
  if (shape === "terminal") {
    const r = Math.min(w, h) / 2, arc = (cx, cy, from) => Array.from({ length: 13 }, (_, i) => {
      const a = radians(from + i * 7.5);
      return [cx + r * Math.cos(a), cy + r * Math.sin(a)];
    });
    return [...arc(x + w - r, y + r, -90), ...arc(x + w - r, y + h - r, 0), ...arc(x + r, y + h - r, 90), ...arc(x + r, y + r, 180)]
      .filter((p, i, all) => length(sub(p, all.at(i - 1))) > 1e-6);   // two arcs can share their end
  }
  return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
}

/** Estimated width of a character, as a part of its font size. The viewer's font decides the real width. */
const CHAR_EM = 0.55;

/** The drawing primitives for one style. This is the `s` a figure module gets. */
export function makeKit(theme) {
  const drawn = new WeakSet();
  const el = (tag, attrs, text, meta) => {
    if (!Object.hasOwn(theme.classes, attrs.class)) throw new Error(`class '${attrs.class}' is not in the style; fix: use one that is, or add it to your style file`);
    const e = { tag, attrs, text, meta };
    drawn.add(e);
    return e;
  };
  const fontSize = (cls) => parseFloat(theme.classes[cls]?.["font-size"] ?? "14");
  const textWidth = (s, cls = "fig-label") => CHAR_EM * fontSize(cls) * [...s].length;
  const textBox = ([x, y], s, cls, anchor) => {
    const size = fontSize(cls), w = textWidth(s, cls);
    return [anchor === "middle" ? x - w / 2 : anchor === "end" ? x - w : x, y - 0.8 * size, w, size];
  };
  /** The figure: size, title, what a sighted reader would conclude, and the elements (lists in lists are fine). */
  function doc(w, h, title, desc, body) {
    const all = body.flat(Infinity), other = all.find((e) => !drawn.has(e));
    if (other !== undefined) throw new Error(`the body holds ${JSON.stringify(other)}, which the kit did not draw; fix: draw with s.path, s.circle, s.rect, s.text and the others`);
    return { w, h, title, desc, body: all };
  }
  const path = (d, cls = "fig-outline", meta) => el("path", { class: cls, d }, undefined, meta);
  const line = (a, b, cls = "fig-guide") => path(polyline([a, b]), cls);
  const curve = (c, cls) => path(path_cubic(c), cls);
  const circle = ([cx, cy], r, cls) => el("circle", { class: cls, cx, cy, r });
  /** A point on a curve, a control point, and the point the figure is about. */
  const anchor = (p) => circle(p, 4.5, "fig-anchor");
  const control = (p) => circle(p, 3.25, "fig-control");
  const mark = (p) => circle(p, 4.5, "fig-mark");
  const rect = ([x, y, width, height], cls, rx = 0, meta) => el("rect", { class: cls, x, y, width, height, rx }, undefined, meta);
  function text(p, v, cls = "fig-label", anchor = "start") {
    const s = String(v);
    return el("text", { class: cls, x: p[0], y: p[1], "text-anchor": anchor }, s, { box: textBox(p, s, cls, anchor) });
  }

  /** A box r = [x, y, w, h] with centred lines, the first one larger. shape: step, terminal, decision or io. */
  function box(r, lines = [], { hi, shape, id = `[${r.map((v) => fmt(v)).join(", ")}]` } = {}) {
    const [x, y, w, h] = r, cls = hi ? "fig-box-hi" : "fig-box", poly = outline(r, shape), meta = { node: { id, r, poly } };
    return [shape === "decision" || shape === "io" ? path(`${polyline(poly)} Z`, cls, meta) : rect(r, cls, shape === "terminal" ? Math.min(w, h) / 2 : 6, meta),
      ...lines.map((t, i) => text([x + w / 2, y + h / 2 + (i - (lines.length - 1) / 2) * 18 + 5], t, i === 0 ? "fig-label" : "fig-label-sm", "middle"))];
  }
  /** A dashed frame around a group, with its name in the top left corner. */
  const region = (r, name) => [rect(r, "fig-region", 10), text([r[0] + 12, r[1] + 20], name, "fig-label-sm")];

  /** An arrow through points; the tip is exactly the last one. target: the box ([x, y, w, h] or an outline) it must reach. */
  function elbow(points, { hi, target } = {}) {
    const cls = hi ? "fig-arrow-hi" : "fig-arrow", tip = points.at(-1), d = sub(tip, points.at(-2)), size = 9;
    if (length(d) <= size) throw new Error(`the last run of an arrow is ${fmt(length(d))} units and its head needs ${size}; fix: move its ends apart`);
    const u = unit(d), base = sub(tip, mul(u, size)), side = mul([-u[1], u[0]], size / 2);
    const poly = target && (typeof target[0] === "number" ? outline(target) : target);
    // the head is a filled path, not a <marker>, which some viewers and importers drop
    return [path(polyline([...points.slice(0, -1), base]), cls, { route: points }),
      path(`${polyline([tip, add(base, side), sub(base, side)])} Z`, `${cls}-head`, { arrow: { tip, target: poly } })];
  }
  /** A straight arrow from a to b, with an optional small label beside its middle (above it, or right of it). */
  function arrow(a, b, { label, ...rest } = {}) {
    const out = elbow([a, b], rest);
    if (label) {
      const u = unit(sub(b, a)), n = u[0] > 0 || (u[0] === 0 && u[1] > 0) ? [u[1], -u[0]] : [-u[1], u[0]];
      const clear = 4 + 0.5 * textWidth(label, "fig-label-sm") * Math.abs(n[0]) + 6 * Math.abs(n[1]);
      const c = add(mul(add(a, b), 0.5), mul(n, clear));
      out.push(text([c[0], c[1] + 4], label, "fig-label-sm", "middle"));
    }
    return out;
  }
  /** An arrow from box r1 to box r2 along the line between their centres. */
  function connect(r1, r2, options) {
    const centre = ([x, y, w, h]) => [x + w / 2, y + h / 2];
    const a = rect_edge(r1, centre(r2)), b = rect_edge(r2, centre(r1)), gap = mul(unit(sub(b, a)), 3);
    return arrow(add(a, gap), sub(b, gap), { ...options, target: r2 });
  }
  return { doc, path, line, curve, circle, anchor, control, mark, rect, text, textWidth, box, region, elbow, arrow, connect };
}
