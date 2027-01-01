#!/usr/bin/env node
import './node-version.mjs';
// Prints ui-materials' paint roles, by one of two routes. By default, the ui-colors request fragment
// { "translucent": { "paint-<use>": { of, alpha, … } } }, from which ui-colors generates the colours. With --css, for a
// palette ui-colors did not generate, a stylesheet of every role as --colors-paint-<use>: light-dark(<light>, <dark>), from
// base colours given as flags. Either way the alphas come from references/paint.json and the cast and recess alphas from
// ui-geometry's elevation layers (its inset series for the recess), computed by derive.mjs, this skill's generated copy of its calculator. Node built-ins only; reads no network.
//
//   node scripts/request.mjs                          the fragment, on stdout
//   node scripts/request.mjs --merge request.json     that request with the paint roles merged into its `translucent` key
//   node scripts/request.mjs --layers 5               five cast layers (default: paint.json › cast.layers)
//   node scripts/request.mjs --no-casts               without cast and recess roles (also what happens when scripts/derive.mjs is missing)
//   node scripts/request.mjs --css --shade <c> [--dark-shade <c>] --face <light> <dark> --ground <light> <dark> --signal <light> <dark>
//                                                     the stylesheet; each <c> an opaque #hex or oklch(L C H). Lit is white and the
//                                                     dark shade black (paint.json › bases) unless given; a base not given leaves its roles out
//   node scripts/request.mjs --paint <file>           read the roles from that copy of paint.json

import { readFileSync, existsSync, realpathSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const DERIVE = join(ROOT, 'scripts', 'derive.mjs');
const round = (x) => +x.toFixed(4);

export const loadPaint = (file = join(ROOT, 'references', 'paint.json')) => JSON.parse(readFileSync(file, 'utf8'));

/**
 * ui-geometry's cast alphas per scheme, { light: [α_0…], dark: [α_0…], recess: { light, dark } }, or null when
 * scripts/derive.mjs is missing. `recess` holds the alphas of its inset series (paint.json › recess), one per layer.
 */
export function castAlphas(paint, layers = paint.cast.layers) {
  if (!existsSync(DERIVE)) return null;
  const one = (level, n, scheme) => JSON.parse(execFileSync(process.execPath, [DERIVE, '--elevation', level, '--json', '--layers', String(n), '--scheme', scheme], { encoding: 'utf8' }))[0].layers.map((l) => l.alpha);
  const R = paint.recess;
  return { light: one(paint.cast.level, layers, 'light'), dark: one(paint.cast.level, layers, 'dark'),
    recess: R ? { light: one(R.level, R.layers, 'light'), dark: one(R.level, R.layers, 'dark') } : null };
}

/** The request fragment. casts: the result of castAlphas(), or null to leave the cast roles out. */
export function fragment(paint, casts) {
  const out = {};
  for (const [name, r] of Object.entries(paint.roles)) {
    const base = paint.bases[r.base];
    if (!base) throw new Error(`paint.json: role ${name} names the unknown base ${r.base}`);
    const e = { of: base.of };
    if (base.darkOf != null) e.darkOf = base.darkOf;
    if (r.cast != null || r.recess != null) {
      const series = r.cast != null ? casts : casts && casts.recess;
      if (!series) continue;
      const k = (r.cast ?? r.recess) - 1;
      if (series.light[k] == null || series.dark[k] == null) continue;    // a layer this run of derive.mjs does not have
      e.alpha = round(series.light[k]); e.darkAlpha = round(series.dark[k]);
    } else {
      e.alpha = r.alpha;
      if (r.darkAlpha != null) e.darkAlpha = r.darkAlpha;
      else if (!r.fixed && base.darkScale != null) e.darkAlpha = round(Math.min(1, r.alpha * base.darkScale));
    }
    out[paint.prefix + name] = e;
  }
  return { translucent: out };
}

// An opaque colour as OKLCH [L, C, H], from #rgb, #rrggbb or oklch(L C H) (L a number or a percentage); null otherwise.
export function parseColour(s) {
  const t = String(s).trim().toLowerCase();
  let m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/.exec(t);
  if (m) {
    const h = m[1].length === 3 ? [...m[1]].map((x) => x + x).join('') : m[1];
    const lin = [0, 2, 4].map((i) => { const c = parseInt(h.slice(i, i + 2), 16) / 255; return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; });
    const [r, g, b] = lin;
    const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b);
    const mm = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
    const q = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
    const L = 0.2104542553 * l + 0.793617785 * mm - 0.0040720468 * q, A = 1.9779984951 * l - 2.428592205 * mm + 0.4505937099 * q, B = 0.0259040371 * l + 0.7827717662 * mm - 0.808675766 * q;
    return [L, Math.hypot(A, B), (Math.atan2(B, A) * 180) / Math.PI];
  }
  m = /^oklch\(\s*([\d.]+%?)\s+([\d.]+)\s+([\d.]+|none)\s*(?:\/\s*(1|1\.0*|100%)\s*)?\)$/.exec(t);
  if (m) return [m[1].endsWith('%') ? parseFloat(m[1]) / 100 : parseFloat(m[1]), parseFloat(m[2]), m[3] === 'none' ? 0 : parseFloat(m[3])];
  return null;
}

// A colour literal as ui-colors writes one: L and C to 4 places, hue to 2, an achromatic hue as 0, the alpha to 3 (none at 1).
const okCss = ([L, C, H], a) => {
  const grey = C < 1e-6 || !Number.isFinite(H), h = grey ? 0 : +(((H % 360) + 360) % 360).toFixed(2);
  return `oklch(${+L.toFixed(4)} ${grey ? 0 : +C.toFixed(4)} ${h}${a === 1 ? '' : ' / ' + +a.toFixed(3)})`;
};

/**
 * The stylesheet route: every role of the fragment as --colors-paint-<use>: light-dark(<light>, <dark>), from base colours
 * given here instead of a ui-colors system. colours: { <base>: { light: [L, C, H], dark: [L, C, H] } }. A base missing from
 * colours leaves its roles out; they are listed in `missing` by base.
 */
export function css(paint, casts, colours) {
  const frag = fragment(paint, casts).translucent, lines = [], missing = {};
  for (const [key, e] of Object.entries(frag)) {
    const base = paint.roles[key.slice(paint.prefix.length)].base, c = colours[base];
    if (!c) { (missing[base] ||= []).push(key.slice(paint.prefix.length)); continue; }
    lines.push(`  --colors-${key}: light-dark(${okCss(c.light, e.alpha)}, ${okCss(c.dark, e.darkAlpha ?? e.alpha)});`);
  }
  const text = '/* ui-materials paint roles from references/paint.json, for a palette ui-colors did not generate. light-dark() follows\n' +
    '   the color-scheme the page sets. Do not edit; regenerate with scripts/request.mjs --css. */\n:root {\n' + lines.join('\n') + '\n}\n';
  return { text, missing };
}

const isMain = () => { try { return realpathSync(process.argv[1]) === fileURLToPath(import.meta.url) } catch { return false } };
if (isMain()) {
  const args = process.argv.slice(2), val = (flag) => (args.includes(flag) ? args[args.indexOf(flag) + 1] : undefined);
  const paint = val('--paint') ? loadPaint(val('--paint')) : loadPaint(), layers = val('--layers') ? Number(val('--layers')) : paint.cast.layers;
  if (!Number.isInteger(layers) || layers < 1) { process.stderr.write('request: --layers must be a whole number\n'); process.exit(2); }
  const casts = args.includes('--no-casts') ? null : castAlphas(paint, layers);
  if (!casts && !args.includes('--no-casts')) process.stderr.write('request: scripts/derive.mjs is missing, so the cast and recess roles are left out\n');
  if (args.includes('--css')) {
    if (args.includes('--merge')) { process.stderr.write('request: --css prints a stylesheet; it takes no --merge\n'); process.exit(2); }
    // Each base: its colours from the flags, else from paint.json when it names a colour literal there.
    const FLAGS = { shade: ['--shade', '--dark-shade'], face: ['--face'], ground: ['--ground'], signal: ['--signal'] };
    const colour = (s, flag) => { const c = parseColour(s); if (!c) { process.stderr.write(`request: ${flag} ${s} is not an opaque #hex or oklch(L C H) colour\n`); process.exit(2); } return c; };
    const literal = (s) => (typeof s === 'string' ? parseColour(s) : null);
    const colours = {};
    for (const [name, b] of Object.entries(paint.bases)) {
      const fl = FLAGS[name] || [], at = fl.length ? args.indexOf(fl[0]) : -1;
      let light = literal(b.of), dark = b.darkOf != null ? literal(b.darkOf) : light;
      if (at >= 0) {
        light = colour(args[at + 1], fl[0]);
        if (fl.length === 1) { const d = args[at + 2]; if (d == null || d.startsWith('--')) { process.stderr.write(`request: ${fl[0]} takes two colours, <light> <dark>\n`); process.exit(2); } dark = colour(d, fl[0]); }
      }
      if (fl[1] && args.includes(fl[1])) dark = colour(val(fl[1]), fl[1]);
      if (light && dark) colours[name] = { light, dark };
    }
    const out = css(paint, casts, colours);
    for (const [base, roles] of Object.entries(out.missing)) process.stderr.write(`request: no ${base} colour given (${(FLAGS[base] || ['--' + base])[0]}), so its roles are left out: ${roles.join(', ')}\n`);
    process.stdout.write(out.text);
    process.exit(0);
  }
  const frag = fragment(paint, casts);
  let request = frag;
  if (val('--merge')) {
    const given = JSON.parse(readFileSync(val('--merge'), 'utf8'));
    request = { ...given, translucent: { ...(given.translucent || {}), ...frag.translucent } };
  }
  process.stdout.write(JSON.stringify(request, null, 1) + '\n');
}
