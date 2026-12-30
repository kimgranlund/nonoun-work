// Generated copy of plugins/design/skills/ui-colors/scripts/fit-seeds.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Fit one OKLab line segment per step over every family and both schemes.
// One editable seed per family: the light solid also drives the dark ramp.
import { readFileSync, realpathSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { apcaLc } from './system/contrast.js';
import { toneOfY } from './system/anchors.js';

const round = x => +x.toFixed(6);
const schemes = ['light', 'dark'];
export const lab = ([l,c,h]) => [l, c*Math.cos(h*Math.PI/180), c*Math.sin(h*Math.PI/180)];
export const mix = (seed, neutral, share) => seed.map((x,i) => neutral[i] + share*(x-neutral[i]));
const dot = (a,b) => a.reduce((sum,x,i) => sum + x*b[i], 0);
const minus = (a,b) => a.map((x,i) => x-b[i]);
const distance = (a,b) => Math.hypot(...minus(a,b));
const chroma = ([,a,b]) => Math.hypot(a,b);

function samples(system) {
  return Object.keys(system.modes).flatMap(mode => system.families.accents.map(family => {
    const ramps = system.modes[mode].ramps;
    return { mode, family, seed: lab(system.modes.light.ramps[family][8].oklch),
      target: ramps[family].map(s => lab(s.oklch)), neutral: ramps.gray.map(s => lab(s.oklch)) };
  }));
}

function fit(rows, i, example) {
  let best;
  for (let n = 0; n < 12; n++) {
    if (example && n !== example.neutral - 1) continue;
    let numerator = 0, denominator = 0;
    for (const {seed, neutral, target} of rows) {
      const direction = minus(seed, neutral[n]);
      numerator += dot(direction, minus(target[i], neutral[n]));
      denominator += dot(direction, direction);
    }
    // Project onto the segment. Keep at least 1% so a seed edit reaches even step 1.
    const share = example?.share ?? (i === 8 ? 1 : round(Math.max(.01, Math.min(1, numerator / (denominator || 1)))));
    const errors = rows.map(r => distance(mix(r.seed, r.neutral[n], share), r.target[i]));
    const rms = Math.sqrt(dot(errors, errors) / rows.length);
    if (!best || rms < best.rms) best = { step: i+1, share, neutral: n+1, rms };
    if (i === 8) break;
  }
  return { ...best, rms: round(best.rms) };
}

// CSS Color 4 OKLab to linear RGB, clipped independently for each display.
function tone([L,a,b], wide) {
  const l = (L+.3963377774*a+.2158037573*b)**3;
  const m = (L-.1055613458*a-.0638541728*b)**3;
  const s = (L-.0894841775*a-1.291485548*b)**3;
  const r = 4.0767416621*l-3.3077115913*m+.2309699292*s;
  const g = -1.2684380046*l+2.6097574011*m-.3413193965*s;
  const z = -.0041960863*l-.7034186147*m+1.707614701*s;
  const rgb = wide ? [.8224621*r+.177538*g,.0331941*r+.9668058*g,.0170827*r+.0723974*g+.9105199*z] : [r,g,z];
  return toneOfY(dot(rgb.map(x => Math.max(0,Math.min(1,x))), wide ? [.2289746,.6917385,.0792869] : [.2126,.7152,.0722]));
}

function losses(mode, ramps) {
  const values = new Map();
  for (const [family,ramp] of Object.entries(ramps)) {
    ramp.forEach((color,i) => values.set('--colors-' + family + '-' + (i+1), { family, color }));
  }
  for (const [role,family] of Object.entries(mode.roles)) {
    if (!mode.contrastMode && ramps[family]) values.set('--colors-' + role + '-on-solid',
      { family, color: [ramps[family][8][0] >= .65 ? 0 : 1, 0, 0] });
  }
  function resolve(key, seen = new Set()) {
    if (values.has(key)) return values.get(key);
    if (seen.has(key)) throw Error('Circular alias ' + key);
    const css = mode.variables[key] || '';
    const ref = css.match(/^var\((--[\w-]+)\)$/);
    if (ref) return resolve(ref[1], seen.add(key));
    if (css.startsWith('oklch(')) return { color: lab(css.slice(6,-1).split(/\s+/).map(Number)) };
    return {};
  }
  const missed = [], unmeasured = [];
  for (const {fg,bg,pass,passP3,threshold,intent} of mode.contrast.pairs) {
    const ink = resolve('--colors-' + fg), fill = resolve('--colors-' + bg);
    const families = [...new Set([ink.family,fill.family].filter(Boolean))];
    if (!families.length) continue;
    if (!ink.color || !fill.color) { unmeasured.push({fg,bg}); continue; }
    for (const wide of [false,true]) {
      if (!(wide ? passP3 : pass)) continue;
      const lc = apcaLc(tone(ink.color,wide),tone(fill.color,wide));
      if (lc < threshold) missed.push({fg,bg,intent,threshold,lc:round(lc), gamut:wide?'display-p3':'srgb',families});
    }
  }
  return {missed,unmeasured};
}

export function fitSeeds(system, overrides = {}) {
  for (const [family,seed] of Object.entries(overrides)) {
    if (!system.families.accents.includes(family) || !Array.isArray(seed) || seed.length !== 3 ||
        !seed.every(Number.isFinite) || seed[0] < 0 || seed[0] > 1 || seed[1] < 0) throw Error('Invalid OKLCH seed for ' + family);
  }
  // Extra modes must never influence the shared fit.
  const all = samples(system);
  const rows = all.filter(row => schemes.includes(row.mode));
  const table = Array.from({length:12}, (_,i) => fit(rows,i));
  const examples = [{step:3,share:.25,neutral:1},{step:8,share:.6,neutral:6}].map(e => ({
    example: fit(rows,e.step-1,e), fitted: table[e.step-1],
    reason: 'Minimize RMS OKLab distance over all accents and both schemes. Moving the neutral changes lightness without needing as much seed chroma.'
  }));
  const modes = {};
  for (const [id,mode] of Object.entries(system.modes)) {
    const group = all.filter(row => row.mode === id);
    const ramps = {}, families = {};
    for (const {family,neutral,target} of group) {
      // Some CSS seeds have fewer decimal places than the source ramp.
      const solid = system.modes.light.ramps[family][8];
      const base = mode.contrastMode ? solid.css.slice(6,-1).split(/\s+/).map(Number) : solid.oklch;
      const source = overrides[family] ?? base;
      const chosen = lab(source);
      // The CSS uses these same per-step offsets from the original light seed.
      const offsets = mode.contrastMode && target.map(color => minus(color,lab(base)).map(round));
      const ramp = offsets ? offsets.map(delta => chosen.map((x,i) =>
        i ? x + delta[i] : Math.max(0,Math.min(1,x + delta[i])))) : table.map(row => mix(chosen,neutral[row.neutral-1],row.share));
      ramps[family] = ramp;
      const distances = ramp.map((x,i) => distance(x,target[i])).sort((a,b) => a-b);
      const outOfOrder = [], reasons = [];
      for (let i=1; i<12; i++) {
        if ((ramp[i][0]-ramp[i-1][0]) * (mode.scheme === 'light' ? -1 : 1) <= 0) outOfOrder.push(i+1);
      }
      if (chroma(chosen) < .025) reasons.push('near-gray seed has little accent chroma');
      if (chosen[0] > .9) reasons.push('very light seed leaves little room for light tints');
      if (chosen[0] < .2) reasons.push('very dark seed leaves little room for dark shades');
      if (outOfOrder.length) reasons.push('lightness reverses or repeats');
      if (distances[11] > .1) reasons.push('largest OKLab distance exceeds 0.1');
      families[family] = {seed:source,...(offsets ? {offsets} : {}),largest:round(distances[11]),median:round((distances[5]+distances[6])/2),
        outOfOrder, reasons, chroma:ramp.slice(0,8).map((x,i) => ({generated:round(chroma(target[i])),mixed:round(chroma(x))}))};
    }
    const {missed,unmeasured} = losses(system.modes[id],ramps);
    for (const [family,stats] of Object.entries(families)) {
      stats.missed = missed.filter(pair => pair.families.includes(family));
      if (stats.missed.length) stats.reasons.push('lost contrast');
    }
    // Count a pair once per display even when it touches two families.
    const lost = { srgb:0, 'display-p3':0 };
    for (const pair of missed) lost[pair.gamut]++;
    modes[id] = {families,unmeasured,lost};
    if (mode.contrastMode) {
      const errors = group.flatMap(({family,target}) => target.map((x,i) => distance(x,ramps[family][i]))).sort((a,b) => a-b);
      const mid = errors.length/2;
      Object.assign(modes[id], {method:'OKLab offsets from light step 9, with generated solid labels',
        largest:round(errors.at(-1)), median:round((errors[mid-1]+errors[mid])/2)});
    }
  }
  return { metric:'OKLab Euclidean distance (0–1 lightness)',table,examples,modes };
}

export function isMain(url) {
  try { return realpathSync(process.argv[1]) === fileURLToPath(url); }
  catch { return false; } // imports from stdin or an inline Node program
}

if (isMain(import.meta.url)) {
  if (process.argv.length < 3 || process.argv.length > 4) {
    console.error('usage: node fit-seeds.mjs system.json [seeds.json]');
    process.exit(2);
  }
  const read = path => JSON.parse(readFileSync(path,'utf8'));
  console.log(JSON.stringify(fitSeeds(read(process.argv[2]), process.argv[3] ? read(process.argv[3]) : {}),null,2));
}
