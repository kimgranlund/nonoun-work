#!/usr/bin/env node
import './node-version.mjs';
// ui-materials checks: the vocabulary and closed sets in references/terms.json against everything that copies or uses them,
// then a negative control per check (a mutated copy that must fail). Node built-ins only; reads no network and runs no
// project code. Exit 0 when every check passes and every control bites; 1 otherwise.
//
//   node scripts/check.mjs
//   node scripts/check.mjs --update-pin   rewrite references/paint-pin.json from paint.json; run it only after a deliberate alpha change
//   node scripts/check.mjs --help
//
// The `pin` check holds the role alphas of references/paint.json (alpha and darkAlpha, per role) against the record in
// references/paint-pin.json and names each role that moved, was added or was removed, so an in-range change (0.4 to 0.45)
// cannot pass unseen.
//
// What the peer skills say (ui-colors, ui-geometry, ui-showcase-bento) is read from scripts/peers.json, generated from
// them and cut to what these checks need: their vocabularies, ui-geometry's elevation levels, ui-showcase-bento's
// ui-materials source, and the paint roles of the colour system that ui-colors made from request.mjs's fragment. The
// `request` check fails when paint.json asks for something else than that fragment;
// the `paintCss` check runs this skill's request.mjs --css with the bases that system resolved.

import { readFileSync, readdirSync, existsSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lc } from './pixel.mjs';
import { fragment, castAlphas } from './request.mjs';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const read = (p) => readFileSync(p, 'utf8');
const readJson = (p) => JSON.parse(read(p));
const clone = (x) => JSON.parse(JSON.stringify(x));
const PIN = join(ROOT, 'references', 'paint-pin.json');
// The role alphas a paint.json states: { role: { alpha?, darkAlpha? } }, cast and recess roles (ui-geometry's alphas) have none.
const alphaTable = (paint) => Object.fromEntries(Object.entries(paint.roles).flatMap(([n, r]) => {
  const a = {}; if (r.alpha != null) a.alpha = r.alpha; if (r.darkAlpha != null) a.darkAlpha = r.darkAlpha;
  return Object.keys(a).length ? [[n, a]] : [];
}));
const pinText = (paint) => JSON.stringify({ $description: 'The role alphas of paint.json, pinned: scripts/check.mjs › pin fails naming each role whose alpha or darkAlpha differs. Rewrite it only after a deliberate change, with `node scripts/check.mjs --update-pin`.', roles: alphaTable(paint) }, null, 2) + '\n';
if (process.argv.includes('--help')) { console.log('usage: node scripts/check.mjs [--update-pin]\n  (no flag)     run every check and its negative controls\n  --update-pin  rewrite references/paint-pin.json from references/paint.json (after a deliberate alpha change), then run the checks'); process.exit(0); }
if (process.argv.includes('--update-pin')) { writeFileSync(PIN, pinText(readJson(join(ROOT, 'references', 'paint.json')))); console.log('updated ' + PIN); }
const REQUEST = join(dirname(fileURLToPath(import.meta.url)), 'request.mjs');

// request.mjs --css with the given flags, on a copy of paint.json when one is given; its stdout, or { error }.
function cssRun(args, paint) {
  const dir = paint && mkdtempSync(join(tmpdir(), 'ui-materials-css-'));
  try {
    if (dir) writeFileSync(join(dir, 'paint.json'), JSON.stringify(paint));
    return execFileSync(process.execPath, [REQUEST, '--css', ...args, ...(dir ? ['--paint', join(dir, 'paint.json')] : [])], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'] });
  } catch (e) { return { error: String((e.stderr && e.stderr.toString()) || e.message).trim().slice(0, 200) }; }
  finally { if (dir) rmSync(dir, { recursive: true, force: true }); }
}

function load() {
  const docs = { 'SKILL.md': read(join(ROOT, 'SKILL.md')) };
  for (const f of readdirSync(join(ROOT, 'references')).filter((f) => f.endsWith('.md')).sort()) docs['references/' + f] = read(join(ROOT, 'references', f));
  // The paint roles, ui-geometry's cast alphas for them, and the colour system ui-colors generated from the request fragment.
  const peers = readJson(join(ROOT, 'scripts', 'peers.json'));
  const paint = readJson(join(ROOT, 'references', 'paint.json')), casts = castAlphas(paint), paintRun = peers.paint;
  // The shade, lit, face, ground and signal the system resolved in its light and dark modes, as request.mjs --css flags.
  let cssArgs = null, css = null;
  if (paintRun && !paintRun.error && paintRun.modes.light && paintRun.modes.dark) {
    const baseOf = (b, id) => { const r = Object.keys(paint.roles).find((n) => paint.roles[n].base === b); return r && paintRun.modes[id].translucent[paint.prefix + r].base; };
    const pair = (b) => [baseOf(b, 'light'), baseOf(b, 'dark')];
    const [sl, sd] = pair('shade');
    cssArgs = ['--shade', sl, '--dark-shade', sd, '--face', ...pair('face'), '--ground', ...pair('ground'), '--signal', ...pair('signal')];
    css = cssRun(cssArgs);
  }
  const walk = (rel = '') => readdirSync(join(ROOT, rel), { withFileTypes: true }).flatMap((e) =>
    e.name.startsWith('.') ? [] : e.isDirectory() ? walk(join(rel, e.name)) : [[join(rel, e.name), read(join(ROOT, rel, e.name))]]);
  return {
    docs, paint, casts, paintRun, cssArgs, css, files: walk(),
    terms: readJson(join(ROOT, 'references', 'terms.json')),
    colors: peers.colors, elevationLevels: peers.elevationLevels, geometryTerms: peers.geometryTerms, bentoTerms: peers.bentoTerms, bento: peers.bento,
  };
}

// ---------------------------------------------------------------- helpers
const SIBLINGS = /ui-colors|ui-geometry|ui-showcase-bento|instrumental-modernism|Instrumental Modernism|Apple|Material Design/;
// Prose only: fenced blocks and inline code removed, split into paragraphs (blank-line separated, table rows one each).
function prose(text) {
  const noFences = text.replace(/^---[\s\S]*?\n---\n/, '').replace(/```[\s\S]*?```/g, '');
  const paras = [];
  for (const block of noFences.split(/\n\s*\n/)) {
    const lines = block.split('\n');
    if (lines.every((l) => l.trim().startsWith('|'))) lines.forEach((l) => paras.push(l)); else paras.push(block);
  }
  return paras.map((p) => p.replace(/`[^`]*`/g, ' ').replace(/\]\([^)]*\)/g, ']'));
}
const lineOf = (text, idx) => text.slice(0, idx).split('\n').length;
const normRole = (r) => r.replace(/-\d+$/, '-<n>');
function colorRoles(colors) {
  const R = colors.roles, set = new Set(Object.keys(R.page));
  for (const s of R.scaleRoles) for (const suf of Object.keys(R.scaleSuffixes)) set.add(s + suf);
  return set;
}
function codeBlocksAfter(text, heading) {
  const at = text.indexOf(heading); if (at < 0) return [];
  const next = text.indexOf('\n## ', at + heading.length);
  const section = text.slice(at, next < 0 ? undefined : next);
  return [...section.matchAll(/```[a-z]*\n([\s\S]*?)```/g)].map((m) => m[1]);
}

// CSS rules in a stylesheet, flat: { sel, body, forced } (forced: inside an @media (forced-colors: active) block).
function cssRules(css, forced = false, out = []) {
  css = css.replace(/\/\*[\s\S]*?\*\//g, '');
  let i = 0;
  while (i < css.length) {
    const open = css.indexOf('{', i); if (open < 0) break;
    let depth = 1, j = open + 1;
    for (; j < css.length && depth; j++) depth += css[j] === '{' ? 1 : css[j] === '}' ? -1 : 0;
    const head = css.slice(i, open).replace(/[\s\S]*[;}]/, '').trim(), body = css.slice(open + 1, j - 1);
    if (head.startsWith('@')) cssRules(body, forced || /forced-colors\s*:\s*active/.test(head), out);
    else out.push({ sel: head, body, forced });
    i = j;
  }
  return out;
}
// Marks whose paint is their content: a part painted with a gradient, image, mask or clip-path. A part that sets
// `color`, `font*` or `text-*` counts as text and may carry a gradient or image (it shows as its glyphs), but a mask or
// clip-path cuts the part itself to a mark, so those count whatever else the part sets.
function unansweredMarks(css) {
  const rules = cssRules(css), f = [];
  const answered = rules.filter((r) => r.forced).flatMap((r) => r.sel.split(',').map((s) => s.trim()));
  for (const r of rules.filter((x) => !x.forced)) {
    const decls = r.body.split(';').map((d) => d.split(':')).filter((d) => d.length > 1).map(([p, ...v]) => [p.trim().toLowerCase(), v.join(':').trim()]);
    const cut = decls.some(([p, v]) => /^(-webkit-)?(mask|mask-image|clip-path)$/.test(p) && !/^none\b/.test(v));
    const image = decls.some(([p, v]) => /^(background|background-image)$/.test(p) && /gradient\(|url\(|image(-set)?\(/.test(v));
    const text = decls.some(([p]) => p === 'color' || /^(font|text-)/.test(p));
    if (!cut && !(image && !text)) continue;
    for (const s of r.sel.split(',').map((x) => x.trim())) if (!answered.includes(s)) f.push(s);
  }
  return f;
}
// Shadow layers that keep a px length, written exactly, each with its reason (insetLengths).
const INSET_EXEMPT = {
  '0 0 6px var(--colors-paint-lamp-glow)': 'emitted light around a lamp that is on, not depth',
  'inset 0 -2px 0 var(--colors-paint-etch-edge)': 'a 1px line stacked on the 1px etch ledge, so its offset is two lines',
};
const MARK_FIXTURES = {
  caret: '.tree-caret { color: CanvasText; clip-path: polygon(0 0, 100% 50%, 0 100%); background: currentcolor; }',
  answer: '\n@media (forced-colors: active) {\n  .tree-caret { forced-color-adjust: none; forced-color-adjust: preserve-parent-color; color: inherit; background: currentcolor; }\n}',
};

// ---------------------------------------------------------------- checks (each returns a list of findings)
const CHECKS = {
  terms(c) {
    const f = [], T = c.terms, ids = new Set();
    for (const p of T.principles || []) if (!p.id || !p.rule || !p.why) f.push(`principle ${p.id || '?'} lacks id, rule or why`);
    for (const k of T.concepts || []) {
      if (ids.has(k.id)) f.push(`duplicate concept ${k.id}`); ids.add(k.id);
      for (const key of ['id', 'term', 'group', 'definition', 'intent']) if (!k[key]) f.push(`concept ${k.id || '?'} lacks ${key}`);
      for (const key of ['aliases', 'avoid', 'names', 'related']) if (k[key] && !Array.isArray(k[key])) f.push(`concept ${k.id} › ${key} is not a list`);
    }
    for (const k of T.concepts || []) for (const r of k.related || []) if (!ids.has(r)) f.push(`concept ${k.id} relates to unknown ${r}`);
    const S = T.sets, settings = S.settings;
    for (const [name, p] of Object.entries(S.presets)) {
      if (Object.keys(p).sort().join() !== Object.keys(settings).sort().join()) f.push(`preset ${name} does not set exactly the four settings`);
      for (const [k, v] of Object.entries(p)) if (!(settings[k] || []).includes(v)) f.push(`preset ${name} uses undeclared ${k}: ${v}`);
    }
    for (const [k, vals] of Object.entries(settings)) if (JSON.stringify(S.attributes['data-' + k]) !== JSON.stringify(vals)) f.push(`attribute data-${k} differs from setting ${k}`);
    if (JSON.stringify(S.attributes['data-material']) !== JSON.stringify(Object.keys(S.presets))) f.push('attribute data-material differs from the preset names');
    for (const [t, d] of Object.entries(T.tokens)) for (const w of d.writes || []) if (!S.passes.includes(w)) f.push(`token ${t} written by unknown pass ${w}`);
    for (const [i, d] of Object.entries(T.inputs)) if (!d.uiColors) f.push(`input ${i} has no ui-colors default`);
    return f;
  },

  // SKILL.md's two contract blocks equal the catalogue: material tokens, then palette inputs with their defaults.
  contract(c) {
    const f = [], [tokBlock, inBlock] = codeBlocksAfter(c.docs['SKILL.md'], '## The token contract');
    if (!tokBlock || !inBlock) return ['SKILL.md › The token contract lacks its two blocks (tokens, inputs)'];
    const listed = new Set(tokBlock.match(/--[a-z][a-z0-9-]*(?:<n>)?/g));
    const cat = new Set(Object.keys(c.terms.tokens));
    for (const t of listed) if (!cat.has(t)) f.push(`SKILL.md contract lists ${t}, which terms.json › tokens lacks`);
    for (const t of cat) if (!listed.has(t)) f.push(`terms.json › tokens has ${t}, which the SKILL.md contract does not list`);
    const pairs = Object.fromEntries([...inBlock.matchAll(/(--[a-z][a-z0-9-]*)\s*→\s*([a-z][a-z0-9-]*)/g)].map((m) => [m[1], m[2]]));
    for (const [i, d] of Object.entries(c.terms.inputs)) {
      if (!(i in pairs)) f.push(`SKILL.md inputs block lacks ${i}`);
      else if (pairs[i] !== d.uiColors) f.push(`SKILL.md maps ${i} → ${pairs[i]}, terms.json → ${d.uiColors}`);
    }
    for (const i of Object.keys(pairs)) if (!(i in c.terms.inputs)) f.push(`SKILL.md inputs block lists ${i}, which terms.json › inputs lacks`);
    return f;
  },

  // Every custom property any doc names is a declared token or input, a layer slot, or a ui-colors role (--colors-*). A flag inside an
  // inline request or elevation command is a command-line flag, not a property.
  closure(c) {
    const f = [], known = new Set([...Object.keys(c.terms.tokens), ...Object.keys(c.terms.inputs), ...(c.terms.concepts.find((k) => k.id === 'layer-slot')?.names || [])]);
    const roles = c.colors ? colorRoles(c.colors) : null, cmd = (t) => t.replace(/`node scripts\/derive\.mjs --elevation (?:popup|raised)`|`[^`\n]*request\.mjs[^`\n]*`/g, (x) => ' '.repeat(x.length));
    for (const [doc, text] of Object.entries(c.docs)) for (const m of cmd(text).matchAll(/--[a-z][a-z0-9-]*/g)) {
      const t = m[0]; if (t.endsWith('-')) continue;                       // a pattern such as --colors-<role>
      if (t.startsWith('--colors-paint-')) continue;                       // a paint role: the `paint` check holds these
      const n = t.replace(/-\d+$/, '-<n>');
      if (t.startsWith('--colors-')) { if (roles && !roles.has(normRole(t.slice(9)))) f.push(`${doc}:${lineOf(text, m.index)} ${t} is not a ui-colors role`); continue; }
      if (!known.has(t) && !known.has(n)) f.push(`${doc}:${lineOf(text, m.index)} ${t} is neither a material token nor a palette input`);
    }
    return [...new Set(f)];
  },

  // Every input and mark default names a role ui-colors emits. A role ui-colors emits only with `neutrals`
  // (its roles.splitOnly) needs a fallback that every system emits, written into fills.md's base block.
  inputs(c) {
    if (!c.colors) return null;
    const f = [], roles = colorRoles(c.colors), split = new Set(c.colors.roles.splitOnly || []);
    const block = codeBlocksAfter(c.docs['references/fills.md'], '## Base block')[0] || '';
    for (const [i, d] of Object.entries(c.terms.inputs)) {
      if (!roles.has(normRole(d.uiColors))) { f.push(`input ${i} defaults to ${d.uiColors}, which ui-colors does not emit`); continue; }
      if (split.has(d.uiColors)) {
        if (!d.fallback) { f.push(`input ${i} defaults to ${d.uiColors}, which ui-colors emits only with neutrals, and names no fallback`); continue; }
        // A fallback may be another input (written `--name`), which carries its own fallback and scheme choice.
        if (d.fallback.startsWith('--')) { if (!(d.fallback in c.terms.inputs) || d.fallback === i) { f.push(`input ${i} falls back to ${d.fallback}, which is not another declared input`); continue; } }
        else if (!roles.has(normRole(d.fallback)) || split.has(d.fallback)) { f.push(`input ${i} falls back to ${d.fallback}, which a default ui-colors system does not emit`); continue; }
      }
      // A `dark` role is what the input reads in the dark scheme, chosen by light-dark(); every system must emit it.
      if (d.dark != null && (!roles.has(normRole(d.dark)) || split.has(d.dark))) { f.push(`input ${i} reads ${d.dark} in the dark scheme, which a default ui-colors system does not emit`); continue; }
      const light = d.fallback ? `var(--colors-${d.uiColors}, var(${d.fallback.startsWith('--') ? d.fallback : '--colors-' + d.fallback}))` : `var(--colors-${d.uiColors})`;
      const value = d.dark != null ? `light-dark(${light}, var(--colors-${d.dark}))` : light;
      if (!block.includes(`${i}: ${value};`)) f.push(`fills.md base block does not set ${i} to ${value}`);
    }
    for (const [t, r] of Object.entries(c.terms.markDefaults || {})) {
      if (!roles.has(normRole(r))) f.push(`token ${t} defaults to ${r}, which ui-colors does not emit`);
      else if (split.has(r)) f.push(`token ${t} defaults to ${r}, which ui-colors emits only with neutrals`);
    }
    return f;
  },

  // fills.md's base block gives every fills-written token and every input a value.
  fills(c) {
    const f = [], block = codeBlocksAfter(c.docs['references/fills.md'], '## Base block')[0] || '';
    const defined = new Set([...block.matchAll(/(--[a-z][a-z0-9-]*)\s*:/g)].map((m) => m[1].replace(/^--data-\d+$/, '--data-<n>')));
    for (const [t, d] of Object.entries(c.terms.tokens)) if ((d.writes || []).includes('fills') && !defined.has(t)) f.push(`fills.md base block does not define ${t}`);
    for (const i of Object.keys(c.terms.inputs)) if (!defined.has(i)) f.push(`fills.md base block does not define input ${i}`);
    return f;
  },

  // An alias never names another concept, a preset, a setting value or a word a sibling owns.
  aliases(c) {
    const f = [], T = c.terms, taken = new Map();
    for (const k of T.concepts) taken.set(k.term.toLowerCase(), `the concept ${k.term}`);
    for (const p of Object.keys(T.sets.presets)) taken.set(p, `the ${p} preset`);
    for (const vals of Object.values(T.sets.settings)) for (const v of vals) if (!taken.has(v)) taken.set(v, `the setting value ${v}`);
    for (const w of T.foreign || []) taken.set(w.word.toLowerCase(), `${w.owner}'s word`);
    for (const k of T.concepts) for (const a of k.aliases || []) {
      const hit = taken.get(a.toLowerCase());
      if (hit && a.toLowerCase() !== k.term.toLowerCase()) f.push(`concept ${k.id}: alias "${a}" is ${hit}`);
    }
    return f;
  },

  // Every word listed as a sibling's is a concept, or an alias of one, in that sibling's own vocabulary.
  foreign(c) {
    const files = { 'ui-colors': c.colors, 'ui-geometry': c.geometryTerms, 'ui-showcase-bento': c.bentoTerms };
    if (Object.values(files).some((v) => !v)) return null;
    const label = (s) => s.toLowerCase().replace(/\s*\(.*\)\s*$/, '').trim(), f = [];
    for (const w of c.terms.foreign || []) {
      const T = files[w.owner];
      if (!T) { f.push(`foreign word "${w.word}" names ${w.owner}, which is not a sibling skill`); continue; }
      const known = new Set(T.concepts.flatMap((k) => [k.id, label(k.term), ...(k.aliases || []).map(label)]));
      if (!known.has(w.word.toLowerCase())) f.push(`foreign word "${w.word}" is not a concept or alias in ${w.owner}'s terms.json`);
    }
    return f;
  },

  // lighting.md's numbered paint passes equal terms.json › sets.paintPasses, in order.
  paintPasses(c) {
    const text = c.docs['references/lighting.md'], at = text.indexOf('## The paint passes');
    const next = text.indexOf('\n## ', at + 1);
    const got = at < 0 ? [] : [...text.slice(at, next < 0 ? undefined : next).matchAll(/^\d+\. \*\*([^*]+)\*\*/gm)].map((m) => m[1].toLowerCase());
    const want = c.terms.sets.paintPasses || [];
    return JSON.stringify(got) === JSON.stringify(want) ? [] : [`lighting.md lists the paint passes [${got.join(', ')}]; terms.json › sets.paintPasses says [${want.join(', ')}]`];
  },

  // A canvas size belongs to the brief it comes from and to ui-showcase-bento: no doc here repeats one.
  canvas(c) {
    const f = [];
    for (const [doc, text] of Object.entries(c.docs)) for (const m of text.matchAll(/\b\d{3,4} × \d{3,4}\b/g)) f.push(`${doc}:${lineOf(text, m.index)} "${m[0]}": cite the brief instead of copying its canvas size`);
    return f;
  },

  // Every paint role a doc names is declared in paint.json, every declared role is used by a doc, and each is well formed.
  paint(c) {
    const f = [], P = c.paint, roles = P.roles, used = new Set(); let castPattern = false, recessPattern = false;
    for (const [doc, text] of Object.entries(c.docs)) for (const m of text.matchAll(/--colors-paint-[a-z0-9<>-]+/g)) {
      if (m[0].includes('<')) { if (m[0].startsWith('--colors-paint-cast-<')) castPattern = true; if (m[0].startsWith('--colors-paint-recess-<')) recessPattern = true; continue; }
      const name = m[0].slice('--colors-paint-'.length).replace(/-$/, ''); used.add(name);
      if (!(name in roles)) f.push(`${doc}:${lineOf(text, m.index)} --colors-paint-${name} is not a role in paint.json`);
    }
    for (const [name, r] of Object.entries(roles)) {
      if (!/^[a-z][a-z0-9-]*$/.test(name)) f.push(`paint.json: role name ${name} is not lowercase letters, digits and hyphens`);
      if (!P.bases[r.base]) f.push(`paint.json: role ${name} names the unknown base ${r.base}`);
      if (!r.for) f.push(`paint.json: role ${name} does not say what it is for`);
      if (r.cast != null) {
        if (r.alpha != null || r.darkAlpha != null) f.push(`paint.json: cast role ${name} states an alpha; cast alphas are ui-geometry's`);
        if (!castPattern && !used.has(name)) f.push(`paint.json: cast role ${name} is declared, but no doc paints with --colors-paint-cast-<k>`);
        continue;
      }
      if (r.recess != null) {
        if (r.alpha != null || r.darkAlpha != null) f.push(`paint.json: recess role ${name} states an alpha; recess alphas are ui-geometry's inset series'`);
        if (!recessPattern && !used.has(name)) f.push(`paint.json: recess role ${name} is declared, but no doc paints with --colors-paint-recess-<k>`);
        continue;
      }
      for (const k of ['alpha', 'darkAlpha']) if ((k === 'alpha' || r[k] != null) && !(typeof r[k] === 'number' && r[k] >= 0 && r[k] <= 1)) f.push(`paint.json: role ${name}.${k} is not a number from 0 to 1`);
      if (!used.has(name)) f.push(`paint.json: role ${name} is declared, but no doc paints with it`);
    }
    // A glass face is the raised face at an alpha, so its base follows the --element input in both schemes.
    const el = c.terms.inputs['--element'], face = P.bases.face || {};
    if (JSON.stringify([].concat(face.of)) !== JSON.stringify([el.uiColors, el.fallback].filter(Boolean)) || (face.darkOf ?? null) !== (el.dark ?? null)) f.push('paint.json › bases.face does not follow the --element input (its default, fallback and dark-scheme role)');
    const casts = Object.values(roles).filter((r) => r.cast != null).map((r) => r.cast).sort((a, b) => a - b);
    if (JSON.stringify(casts) !== JSON.stringify([...Array(P.cast.layers)].map((_, i) => i + 1))) f.push(`paint.json: cast roles [${casts.join(', ')}] do not match cast.layers ${P.cast.layers}`);
    const recesses = Object.values(roles).filter((r) => r.recess != null).map((r) => r.recess).sort((a, b) => a - b);
    if (!P.recess || JSON.stringify(recesses) !== JSON.stringify([...Array(P.recess.layers)].map((_, i) => i + 1))) f.push(`paint.json: recess roles [${recesses.join(', ')}] do not match recess.layers ${P.recess && P.recess.layers}`);
    return f;
  },

  // The recess, pressed, display and etched shadows (and a lamp's glow and hole) take their depth from ui-geometry's inset
  // series: every layer of those four tokens, whatever its colour, and every layer painted with a lamp or hole role states
  // a px length only as a fixed line, a ring (inset 0 0 0 .5px or 1px) or a lip (0 ±.5px or 1px 0), unless the layer is a
  // named exemption (INSET_EXEMPT). Each token must be declared in lighting.md, and each exemption must still be met.
  insetLengths(c) {
    const f = [], seen = new Set(), hit = new Set();
    const ring = /^inset 0 0 0 (?:0?\.5|1)px$/, lip = /^(?:inset )?0 -?(?:0?\.5|1)px 0$/;
    const judge = (doc, line, layer) => {
      layer = layer.replace(/\s+/g, ' ').trim();
      const lengths = layer.replace(/var\([^)]*\)/g, '').trim();
      if (!/\d*\.?\d+px/.test(lengths) || ring.test(lengths) || lip.test(lengths)) return;
      if (layer in INSET_EXEMPT) { hit.add(layer); return; }
      f.push(`${doc}:${line} "${layer}" states a length; take it from ui-geometry's inset series (derive.mjs --elevation inset-<level>)`);
    };
    const split = (v) => { const out = []; let depth = 0, cur = ''; for (const ch of v) { depth += ch === '(' ? 1 : ch === ')' ? -1 : 0; if (ch === ',' && !depth) { out.push(cur); cur = ''; } else cur += ch; } return [...out, cur]; };
    for (const [doc, text] of Object.entries(c.docs)) {
      for (const m of text.matchAll(/--(recessed|pressed|display|etched)-shadow\s*:([^;`]*)/g)) {
        const layers = split(m[2].replace(/\/\*[\s\S]*?\*\//g, '')).filter((l) => l.trim());
        if (doc === 'references/lighting.md' && layers.some((l) => /var\(--colors-paint-/.test(l))) seen.add(m[1]);
        for (const l of layers) judge(doc, lineOf(text, m.index), l);
      }
      text.split('\n').forEach((line, i) => {
        for (const m of line.matchAll(/var\(--colors-paint-(?:hole|lamp)-[a-z0-9-]+\)/g)) judge(doc, i + 1, line.slice(0, m.index).split(/[,:`]|\*\//).pop() + m[0]);
      });
    }
    for (const t of ['recessed', 'pressed', 'display', 'etched']) if (!seen.has(t)) f.push(`lighting.md declares no lit --${t}-shadow`);
    for (const l of Object.keys(INSET_EXEMPT)) if (!hit.has(l)) f.push(`insetLengths exempts "${l}", which no doc paints: drop the exemption`);
    return f;
  },

  // No doc prescribes a colour the browser derives: every such colour is a paint role that ui-colors generates.
  derived(c) {
    const f = [], re = /color-mix\(\s*in\b|\bcalc\(\s*[^)\s]|\bfrom\s+var\(|\b(?:oklch|oklab|rgb|hsl|color)\(\s*from\b/g;
    for (const [doc, text] of Object.entries(c.docs)) for (const m of text.matchAll(re)) f.push(`${doc}:${lineOf(text, m.index)} "${m[0]}": a derived colour; paint with a role from paint.json`);
    return f;
  },

  // The role alphas in paint.json equal the pinned record in references/paint-pin.json: an in-range change is still a change.
  pin(c) {
    if (!existsSync(PIN)) return [`references/paint-pin.json is missing; write it with node scripts/check.mjs --update-pin`];
    const f = [], want = readJson(PIN).roles, got = alphaTable(c.paint), fmt = (a) => (a ? JSON.stringify(a) : 'none');
    for (const n of new Set([...Object.keys(want), ...Object.keys(got)])) if (JSON.stringify(want[n]) !== JSON.stringify(got[n])) f.push(`paint role ${n}: paint.json has ${fmt(got[n])}, the pin says ${fmt(want[n])}; if deliberate, run node scripts/check.mjs --update-pin`);
    return f;
  },

  // scripts/request.mjs turns paint.json into a request ui-colors accepts, and the generated system holds every paint role
  // in every mode at the alpha paint.json asks for that mode's scheme (a cast role: ui-geometry's alpha for its layer).
  request(c) {
    if (!c.paintRun) return null;
    if (c.paintRun.error) return [`ui-colors refused the request from request.mjs: ${c.paintRun.error}`];
    const f = [], frag = fragment(c.paint, c.casts).translucent, num = (s) => s.match(/-?[\d.]+/g).map(Number);
    for (const name of Object.keys(c.paint.roles)) if (!(c.paint.prefix + name in frag)) f.push(`request.mjs leaves out the paint role ${name}`);
    for (const [id, M] of Object.entries(c.paintRun.modes)) for (const [name, e] of Object.entries(frag)) {
      const got = M.variables['--colors-' + name], want = M.scheme === 'dark' && e.darkAlpha != null ? e.darkAlpha : e.alpha;
      if (!got) { f.push(`${id}: the generated system lacks --colors-${name}`); continue; }
      const n = num(got), alpha = n.length > 3 ? n[3] : 1;
      if (Math.abs(alpha - want) > 5e-4 + 1e-9) f.push(`${id}: --colors-${name} has alpha ${alpha}, paint.json asks ${want}`);
    }
    if (JSON.stringify(frag) !== JSON.stringify(c.paintRun.request)) f.push('scripts/peers.json holds the system of another request; regenerate it (scripts/generated.json names the script)');
    return f;
  },

  // request.mjs --css, given the shade, face, ground and signal the generated system resolved, prints every role that
  // system's translucent output holds, each as light-dark() of its light and dark mode values (every number to 1e-4).
  paintCss(c) {
    if (!c.paintRun || c.paintRun.error || !c.cssArgs) return null;
    if (typeof c.css !== 'string') return [`request.mjs --css failed: ${c.css && c.css.error}`];
    const f = [], got = {}, num = (s) => { const n = s.match(/-?[\d.]+/g).map(Number); return n.length > 3 ? n : [...n, 1]; };
    for (const m of c.css.matchAll(/^\s*--colors-(paint-[a-z0-9-]+):\s*light-dark\((oklch\([^)]*\)),\s*(oklch\([^)]*\))\);\s*$/gm)) got[m[1]] = [m[2], m[3]];
    const L = c.paintRun.modes.light, D = c.paintRun.modes.dark, want = Object.keys(L.translucent);
    for (const name of want) {
      if (!got[name]) { f.push(`request.mjs --css lacks --colors-${name}`); continue; }
      for (const [i, M] of [L, D].entries()) {
        const a = num(got[name][i]), b = num(M.variables['--colors-' + name]);
        if (a.length !== b.length || a.some((x, k) => Math.abs(x - b[k]) > 1e-4 + 1e-9)) f.push(`request.mjs --css gives --colors-${name} ${got[name][i]} for ${M.scheme}; the system has ${M.variables['--colors-' + name]}`);
      }
    }
    for (const name of Object.keys(got)) if (!want.includes(name)) f.push(`request.mjs --css prints --colors-${name}, which the system's translucent output lacks`);
    return f;
  },

  // Check the glass recipes a reader copies and the measured pair in the legibility example.
  glass(c) {
    const f = [], doc = c.docs['references/transmission.md'];
    const definition = c.terms.concepts.find((k) => k.id === 'transmission')?.definition || '';
    for (const [kind, blur] of [['frosted', 8], ['clear', 3]]) {
      const css = doc.split(`[data-transmission="${kind}"] {`)[1]?.split('}')[0] || '';
      if (!css.includes(`--overlay-face: linear-gradient(180deg, var(--colors-paint-glass-${kind}-top), var(--colors-paint-glass-${kind}-bottom))`) ||
          !css.includes(`--overlay-backdrop: blur(${blur}px)`) || !definition.includes(`(${blur}px blur`))
        f.push(`${kind}: check the face stops and ${blur}px blur in transmission.md and terms.json`);
    }
    const sample = doc.match(/lc\((\[\d+,\d+,\d+\]), (\[\d+,\d+,\d+\])\)/);
    const expected = doc.match(/prints Lc ([\d.]+) /);
    if (!sample || !expected || lc(JSON.parse(sample[1]), JSON.parse(sample[2])).toFixed(2) !== expected[1])
      f.push('transmission.md: check the ink and backdrop against the printed Lc');
    if (/worse than the default material/.test(c.docs['references/construction.md']))
      f.push('construction.md: the default material can miss the text target too');
    return f;
  },

  // Contrast floors are ui-colors' APCA thresholds: no doc or term here states a contrast ratio or a WCAG criterion number.
  ratios(c) {
    const f = [], re = /(?<![\d.])\d+(?:\.\d+)?:1\b|\b1\.4\.11\b/g;
    for (const [doc, text] of Object.entries(c.docs)) for (const m of text.matchAll(re)) f.push(`${doc}:${lineOf(text, m.index)} "${m[0]}": cite ui-colors' APCA threshold (apca.ui), not a ratio`);
    for (const m of JSON.stringify(c.terms).matchAll(re)) f.push(`references/terms.json "${m[0]}": cite ui-colors' APCA threshold (apca.ui), not a ratio`);
    return f;
  },

  // SKILL.md's transmission invariant names every scheme constant in the reach.
  reachRow(c) {
    const row = (c.docs['SKILL.md'].match(/^\| Transmission writes only[^\n]*$/m) || [''])[0];
    if (!row) return ['SKILL.md has no "Transmission writes only" invariant'];
    return c.terms.transmissionReach.filter((t) => (c.terms.tokens[t] || {}).scheme && !row.includes(t)).map((t) => `SKILL.md's transmission invariant does not name ${t}, which transmissionReach lists`);
  },

  // Under `line` a face that loses its fill hands its marks to the page's ink: where delineation writes a face token,
  // it also writes every mark token of that face (terms.json › tokens: `face`, `mark`, `writes`).
  lineMarks(c) {
    const tokens = Object.entries(c.terms.tokens), writes = (d) => (d.writes || []).includes('delineation');
    const faces = new Set(tokens.filter(([, d]) => d.face && !d.mark && writes(d)).map(([, d]) => d.face));
    return tokens.filter(([, d]) => d.mark && faces.has(d.face) && !writes(d))
      .map(([t, d]) => `delineation writes the ${d.face} face and not its mark ${t}: under line the mark keeps an ink made for the fill`);
  },

  // Transmission writes only its reach, and the reach lists only what transmission writes.
  reach(c) {
    const f = [], reach = new Set(c.terms.transmissionReach);
    const writes = Object.entries(c.terms.tokens).filter(([, d]) => (d.writes || []).includes('transmission')).map(([t]) => t);
    for (const t of writes) if (!reach.has(t)) f.push(`transmission writes ${t}, outside its reach`);
    for (const t of reach) if (!writes.includes(t)) f.push(`transmissionReach lists ${t}, which transmission does not write`);
    return f;
  },

  // Every copy of the presets equals terms.json: composition.md's PRESETS and SKILL.md's preset table.
  presets(c) {
    const f = [], want = c.terms.sets.presets, keys = ['lighting', 'transmission', 'delineation', 'chroma'];
    const comp = {}; for (const m of c.docs['references/composition.md'].matchAll(/^\s*(\w+):\s*\{([^}]*)\}/gm)) comp[m[1]] = Object.fromEntries([...m[2].matchAll(/(\w+):\s*'(\w+)'/g)].map((x) => [x[1], x[2]]));
    const table = {}; for (const m of c.docs['SKILL.md'].matchAll(/^\| \*\*([\w ]+)\*\*(?: \(`(\w+)`\))? \| (\w+) \| (\w+) \| (\w+) \| (\w+) \|$/gm)) table[m[2] || m[1].toLowerCase()] = { lighting: m[3], transmission: m[4], delineation: m[5], chroma: m[6] };   // a display name may carry its id: **Frosted glass** (`frosted`)
    for (const [where, got] of [['composition.md PRESETS', comp], ['SKILL.md preset table', table]]) {
      for (const name of Object.keys(want)) { if (!got[name]) { f.push(`${where} lacks ${name}`); continue; }
        for (const k of keys) if (got[name][k] !== want[name][k]) f.push(`${where} › ${name}.${k} is ${got[name][k]}, terms.json says ${want[name][k]}`); }
      for (const name of Object.keys(got)) if (!want[name]) f.push(`${where} has ${name}, which terms.json › presets lacks`);
    }
    return f;
  },

  // Attribute selectors in code blocks name declared attributes and values, and a setting is never matched by presence
  // alone (prose may name the trap; code may not use it).
  selectors(c) {
    const f = [], A = c.terms.sets.attributes;
    for (const [doc, full] of Object.entries(c.docs)) {
      const text = full.replace(/```[\s\S]*?```|[^`]+/g, (s) => (s.startsWith('```') ? s : s.replace(/[^\n]/g, ' ')));
      for (const m of text.matchAll(/\[(data-[a-z-]+)="([^"]+)"\]/g)) {
        if (!(m[1] in A)) { if (/^data-(layer|relief|face|material|lighting|transmission|delineation|chroma|lens)$/.test(m[1])) f.push(`${doc}:${lineOf(text, m.index)} ${m[1]} is not declared`); continue; }
        if (!A[m[1]].includes(m[2])) f.push(`${doc}:${lineOf(text, m.index)} [${m[1]}="${m[2]}"] uses an undeclared value`);
      }
      for (const m of text.matchAll(/\[data-(lighting|transmission|delineation|chroma)\](?!:not\()/g)) f.push(`${doc}:${lineOf(text, m.index)} [data-${m[1]}] matches every value, ${m[1] === 'transmission' ? 'opaque' : 'the plainest'} included; add :not(…)`);
    }
    return f;
  },

  // A part's box is identical in every material: no reference table (a doc's css blocks) sets a border width or a
  // padding inside a setting block (a rule whose selector names a setting or the material). Only a border's colour may
  // change there.
  boxes(c) {
    const f = [], names = [...Object.keys(c.terms.sets.settings), 'material'].join('|');
    const setting = new RegExp(`\\[data-(${names})[\\]=~|^$*]`);
    const width = /\b(\d*\.?\d+[a-z%]*|thin|medium|thick)\b/;
    for (const [doc, text] of Object.entries(c.docs)) {
      const css = [...text.matchAll(/```css\n([\s\S]*?)```/g)].map((m) => m[1]).join('\n');
      for (const r of cssRules(css).filter((x) => setting.test(x.sel))) for (const d of r.body.split(';')) {
        const [p, ...v] = d.split(':'), prop = p.trim().toLowerCase(), val = v.join(':').trim();
        if (/^padding(-[a-z-]+)?$/.test(prop) || /^border(-(top|right|bottom|left|block|inline)(-(start|end))?)?-width$/.test(prop)
          || (/^border(-(top|right|bottom|left|block|inline)(-(start|end))?)?$/.test(prop) && width.test(val)))
          f.push(`${doc}: ${r.sel} sets ${prop}: ${val}, which changes the box between materials (only a border's colour may change)`);
      }
    }
    return f;
  },

  // ui-showcase-bento's ui-materials source switches over the same sets.
  bento(c) {
    if (!c.bento) return null;
    const f = [], axis = (n) => (c.bento.axes || []).find((a) => a.name === n);
    const mat = axis('material'), anat = axis('anatomy');
    if (!mat || JSON.stringify(mat.values) !== JSON.stringify(Object.keys(c.terms.sets.presets))) f.push(`bento material axis ${JSON.stringify(mat && mat.values)} differs from the presets`);
    if (!anat || JSON.stringify(anat.values) !== JSON.stringify(c.terms.sets.anatomy)) f.push(`bento anatomy axis ${JSON.stringify(anat && anat.values)} differs from sets.anatomy`);
    return f;
  },

  // Every sentence in that source (acceptance, token commands, captions, note) keeps to this vocabulary, plurals included.
  bentoWords(c) {
    if (!c.bento) return null;
    const f = [], B = c.bento;
    const texts = [...(B.acceptance || []), ...((B.tokens || {}).commands || []), ...(B.axes || []).flatMap((a) => Object.values(a.captions || {})), B.note || ''];
    for (const a of texts) for (const k of c.terms.concepts) for (const w of k.avoid || [])
      if (!w.includes('(') && new RegExp(`\\b${w}s?\\b`, 'i').test(a)) f.push(`bento source uses "${w}", avoided for ${k.term}: ${a.slice(0, 60)}…`);
    return f;
  },

  // Elevation levels are ui-geometry's names, and no doc numbers them.
  levels(c) {
    const f = [];
    const names = c.elevationLevels;
    for (const [part, lvl] of Object.entries(c.terms.sets.levels)) if (!names.includes(lvl)) f.push(`level for ${part} is ${lvl}, not one of ui-geometry's (${names.join(', ')})`);
    for (const [doc, text] of Object.entries(c.docs)) for (const m of text.matchAll(/\blevel[- ][12]\b/gi)) f.push(`${doc}:${lineOf(text, m.index)} "${m[0]}": name ui-geometry's level instead`);
    return f;
  },

  // Words a sibling owns, and words avoided for a concept, stay out of prose (a paragraph naming the sibling is exempt).
  words(c) {
    const f = [];
    const banned = [/\bmodes?\b/i, /\bthemes?\b/i, /\brole tokens?\b/i, /\baccent\b/i, /\bpaint layers?\b/i, /\bsurfaces?\b/i, /\bplanes?\b/i, /\b(?:each|five|same) steps?\b/i, /\btheme constants?\b/i];
    for (const [doc, text] of Object.entries(c.docs)) for (const p of prose(text)) {
      if (SIBLINGS.test(p)) continue;
      for (const re of banned) { const m = re.exec(p); if (m) f.push(`${doc}: "${m[0]}" in "${p.trim().slice(0, 70)}…"`); }
    }
    return f;
  },

  // Rule docs carry no hedges.
  hedges(c) {
    const f = [], banned = /\b(a little|slightly|often|optionally|a few|small step|faint enough|probably|rarely|as needed|if appropriate)\b/i;
    for (const [doc, text] of Object.entries(c.docs)) for (const p of prose(text)) { const m = banned.exec(p); if (m) f.push(`${doc}: hedge "${m[0]}" in "${p.trim().slice(0, 70)}…"`); }
    return f;
  },

  // Forced colours drop every ground and background image, so a mark whose paint is its content needs its own answer:
  // every stylesheet (a doc's css blocks) that paints a non-text part with a gradient, image, mask or clip-path has a
  // forced-colors block for that selector. The detector is tested on the clip-path fixture both ways first.
  forcedMarks(c) {
    const f = [];
    if (!unansweredMarks(MARK_FIXTURES.caret).length) f.push('forcedMarks detector passed the clip-path fixture with no forced-colors block');
    if (unansweredMarks(MARK_FIXTURES.caret + MARK_FIXTURES.answer).length) f.push('forcedMarks detector failed the clip-path fixture with its forced-colors block');
    for (const [doc, text] of Object.entries(c.docs)) {
      const css = [...text.matchAll(/```css\n([\s\S]*?)```/g)].map((m) => m[1]).join('\n');
      for (const s of unansweredMarks(css)) f.push(`${doc}: ${s} paints a mark with a gradient, image, mask or clip-path and has no forced-colors answer`);
    }
    return f;
  },

  // The routing surface: a description within the host's limit that names every nearest NOT-case.
  description(c) {
    const f = [], m = /^description: (.*)$/m.exec(c.docs['SKILL.md']);
    if (!m) return ['SKILL.md has no description'];
    if (m[1].length > 1024) f.push(`description is ${m[1].length} characters (limit 1024)`);
    if (/: | #/.test(m[1])) f.push('description holds ": " or " #", which ends a plain YAML scalar: a strict host refuses the file');
    for (const s of ['ui-colors', 'ui-geometry', 'ui-showcase-bento']) if (!m[1].includes(s)) f.push(`description does not name ${s} as a NOT-case`);
    return f;
  },

  // The entry: under 18,000 characters, every link resolves, every contents anchor names a heading.
  entry(c) {
    const f = [], text = c.docs['SKILL.md'];
    if (text.length >= 18000) f.push(`SKILL.md is ${text.length} characters (limit 18,000)`);
    for (const [doc, body] of Object.entries(c.docs)) for (const m of body.matchAll(/\]\(([^)#\s]+)(#[^)]+)?\)/g)) {
      if (/^https?:/.test(m[1])) continue;
      const base = doc.includes('/') ? join(ROOT, dirname(doc)) : ROOT;
      if (!existsSync(join(base, m[1]))) f.push(`${doc}: link ${m[1]} does not resolve`);
    }
    const slug = (h) => h.toLowerCase().replace(/[^a-z0-9 -]/g, '').trim().replace(/ /g, '-');
    const heads = new Set([...text.matchAll(/^#{2,3} (.+)$/gm)].map((m) => slug(m[1])));
    for (const m of text.matchAll(/\]\(#([^)]+)\)/g)) if (!heads.has(m[1])) f.push(`SKILL.md: anchor #${m[1]} names no heading`);
    return f;
  },
  // Host-project names, stored reversed so this file does not contain them.
  hostNames: (c) => {
    const names = ['omissam', 'nosiam'].map((w) => [...w].reverse().join(''));
    return c.files.flatMap(([path, text]) => names.filter((w) => text.toLowerCase().includes(w)).map(() => `${path}: names a host project`));
  },
};

// ---------------------------------------------------------------- negative controls: each mutation must make its check fail
const addDoc = (c, s) => { c.docs['references/fills.md'] += '\n\n' + s + '\n'; return c; };
const CONTROLS = {
  terms: (c) => { c.terms.concepts.push(clone(c.terms.concepts[0])); return c; },
  contract: (c) => { delete c.terms.tokens['--hole-face']; return c; },
  closure: [
    (c) => addDoc(c, 'Paint it with `--undeclared-face`.'),
    (c) => addDoc(c, 'Run `node scripts/derive.mjs --elevation popup`, then paint with `--elevation`.'),
  ],
  inputs: [
    (c) => { c.terms.inputs['--bg'].uiColors = 'bg-nonexistent'; return c; },
    (c) => { delete c.terms.inputs['--element'].fallback; return c; },
    (c) => { c.terms.inputs['--overlay'].fallback = '--undeclared'; return c; },
    (c) => { c.docs['references/fills.md'] = c.docs['references/fills.md'].replace('var(--colors-bg-overlay, var(--element))', 'var(--colors-bg-overlay)'); return c; },
    (c) => { c.docs['references/fills.md'] = c.docs['references/fills.md'].replace('var(--colors-surface, var(--colors-bg))', 'var(--colors-surface)'); return c; },
    (c) => { delete c.terms.inputs['--recess'].dark; return c; },
    (c) => { c.terms.inputs['--element-pressed'].dark = 'bg'; return c; },
    (c) => { c.terms.inputs['--element'].dark = 'surface'; return c; },
  ],
  fills: (c) => { c.docs['references/fills.md'] = c.docs['references/fills.md'].replace('--hole-face: var(--hole);', ''); return c; },
  aliases: (c) => { c.terms.concepts.find((k) => k.id === 'transmission').aliases = ['glass']; return c; },
  foreign: (c) => { c.terms.foreign.push({ word: 'gradient', owner: 'ui-geometry', meaning: 'not a ui-geometry word' }); return c; },
  paintPasses: (c) => { c.terms.sets.paintPasses.pop(); return c; },
  canvas: (c) => addDoc(c, 'The sheet sits on a 1280 × 960 canvas.'),
  pin: [
    (c) => { c.paint.roles['face-top'].alpha = 0.45; return c; },
    (c) => { c.paint.roles['face-top'].darkAlpha = 0.04; return c; },
    (c) => { c.paint.roles['lamp-glow'].alpha = 0.59; return c; },
    (c) => { delete c.paint.roles['etch-ledge'].alpha; return c; },
  ],
  paint: [
    (c) => { delete c.paint.roles['bevel-ring']; return c; },
    (c) => { c.paint.roles['spare'] = { base: 'lit', alpha: 0.2, for: 'nothing' }; return c; },
    (c) => { c.paint.roles['cast-1'].alpha = 0.07; return c; },
    (c) => { c.paint.bases.face.darkOf = 'bg'; return c; },
  ],
  derived: [
    (c) => addDoc(c, '`--overlay-face: color-mix(in srgb, var(--element) 62%, transparent)`'),
    (c) => addDoc(c, '`oklch(from var(--shade) l c h / calc(a * var(--shade-k)))`'),
  ],
  insetLengths: [
    (c) => { c.docs['references/lighting.md'] = c.docs['references/lighting.md'].replace('inset 0 y_1 blur_1 var(--colors-paint-recess-2),  /* inset-recessed */', 'inset 0 2px 6px var(--colors-paint-recess-2),  /* inset-recessed */'); return c; },
    (c) => { c.docs['references/lighting.md'] = c.docs['references/lighting.md'].replace('inset 0 y_1 blur_1 var(--colors-paint-recess-2),  /* inset-recessed */', 'inset 0 2px 6px var(--colors-paint-bevel-bottom),  /* inset-recessed */'); return c; },
    (c) => { c.docs['references/lighting.md'] = c.docs['references/lighting.md'].replace('inset 0 y_1 blur_1 var(--colors-paint-recess-2),  /* inset-recessed */', 'inset 0 2px 6px var(--colors-paint-etch-edge),  /* inset-recessed */'); return c; },
  ],
  request: [
    (c) => { c.paint.roles['bevel-top'].alpha = 0.9; return c; },
    (c) => { c.paint.roles['spare'] = { base: 'lit', alpha: 0.2, for: 'nothing' }; return c; },
    (c) => { c.paintRun = { error: 'request: translucent.x.alpha must be a number from 0 to 1' }; return c; },
  ],
  paintCss: [
    (c) => { if (c.cssArgs) { const p = clone(c.paint); p.roles['bevel-top'].alpha = 0.9; c.css = cssRun(c.cssArgs, p); } return c; },
    (c) => { if (c.cssArgs) { const p = clone(c.paint); p.roles['glass-clear-top'].alpha = 0.6; c.css = cssRun(c.cssArgs, p); } return c; },
  ],
  glass: [
    (c) => { const t = c.terms.concepts.find((k) => k.id === 'transmission'); t.definition = t.definition.replace('8px blur', '16px blur'); return c; },
    (c) => { c.docs['references/transmission.md'] = c.docs['references/transmission.md'].replace('glass-clear-top)', 'glass-frosted-top)'); return c; },
    (c) => { c.docs['references/transmission.md'] = c.docs['references/transmission.md'].replace('[87,87,87]', '[48,48,48]'); return c; },
    (c) => { c.docs['references/construction.md'] += 'Fail only if worse than the default material.'; return c; },
  ],
  ratios: [
    (c) => addDoc(c, 'Its boundary must reach 3:1.'),
    (c) => { c.terms.inputs['--line-strong'].for += ' (4.5:1)'; return c; },
  ],
  reachRow: (c) => { c.docs['SKILL.md'] = c.docs['SKILL.md'].replace('the display cover and `--glass-k`', 'and the display cover'); return c; },
  lineMarks: (c) => { c.terms.tokens['--on-display'].writes = c.terms.tokens['--on-display'].writes.filter((w) => w !== 'delineation'); return c; },
  reach: (c) => { c.terms.tokens['--raised-face'].writes.push('transmission'); return c; },
  presets: (c) => { c.docs['references/composition.md'] = c.docs['references/composition.md'].replace("glass:    { lighting: 'lit',  transmission: 'clear'", "glass:    { lighting: 'lit',  transmission: 'frosted'"); return c; },
  selectors: (c) => addDoc(c, '```css\n[data-transmission][data-lighting="lit"] { }\n```'),
  boxes: [
    (c) => addDoc(c, '```css\n[data-lighting="lit"] { border-width: 2px }\n```'),
    (c) => addDoc(c, '```css\n@media (forced-colors: active) {\n  [data-delineation="line"] .key { border: 1px solid CanvasText; padding: 0 }\n}\n```'),
  ],
  bento: (c) => { c.bento.axes.find((a) => a.name === 'anatomy').values = ['off', 'on']; return c; },
  bentoWords: (c) => { if (c.bento) c.bento.tokens.commands.push('write the role tokens per relief to materials.css'); return c; },
  levels: (c) => addDoc(c, 'A card casts at level 2.'),
  words: (c) => addDoc(c, 'The same in every mode.'),
  hedges: (c) => addDoc(c, 'Make it slightly brighter.'),
  description: [
    (c) => { c.docs['SKILL.md'] = c.docs['SKILL.md'].replace('the showcase canvas and its packing (ui-showcase-bento), ', ''); return c; },
    (c) => { c.docs['SKILL.md'] = c.docs['SKILL.md'].replace(/^description: /m, 'description: Paint: '); return c; },
  ],
  forcedMarks: [
    (c) => addDoc(c, '```css\n' + MARK_FIXTURES.caret + '\n```'),
    (c) => addDoc(c, '```css\n.slider-fill { background: linear-gradient(90deg, Highlight, transparent); }\n```'),
  ],
  entry: (c) => addDoc(c, 'See [the missing file](missing.md).'),
  hostNames: (c) => { c.files = [...c.files, ['references/x.md', 'Built for ' + 'omissam'.split('').reverse().join('').toUpperCase() + ' UI.']]; return c; },
};

// ---------------------------------------------------------------- run
const base = load();
let passed = 0, failed = 0, skipped = 0, bit = 0, missed = 0;
for (const [name, check] of Object.entries(CHECKS)) {
  const out = check(base);
  if (out === null) { skipped++; console.log(`skip ${name}: scripts/peers.json lacks what it reads`); continue; }
  if (out.length) { failed++; console.log(`FAIL ${name}`); for (const x of out) console.log(`     ${x}`); } else { passed++; console.log(`ok   ${name}`); }
}
for (const [name, mutates] of Object.entries(CONTROLS)) for (const [n, mutate] of [].concat(mutates).entries()) {
  if (base.bento === null && name === 'bento') continue;
  const c = mutate({ ...base, docs: { ...base.docs }, terms: clone(base.terms), paint: clone(base.paint), bento: base.bento && clone(base.bento) });
  const out = CHECKS[name](c), label = n ? `${name} (${n + 1})` : name;
  if (out === null) continue;
  if (out.length) { bit++; console.log(`ok   control ${label} fails as it must (${out[0].slice(0, 80)})`); } else { missed++; console.log(`FAIL control ${label}: the mutated copy passed`); }
}
const verdict = failed || missed ? 'FAILED' : 'passed';
console.log(`ui-materials check ${verdict}: ${passed} checks passed, ${failed} failed, ${skipped} skipped; ${bit} controls bit, ${missed} did not`);
process.exit(failed || missed ? 1 : 0);
