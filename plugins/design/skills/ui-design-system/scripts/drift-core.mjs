// The part of drift.mjs that needs no browser: the project's list, the comparison, accepted differences, the report.
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { differences } from './probe.mjs';

/** A wrong argument or list: nothing was looked at. The command exits 2. */
export class Refused extends Error {}
const refuse = (why) => {
  throw new Refused(why);
};

export const DEFAULTS = {
  states: ['rest', 'hover', 'focus', 'pressed'],
  themes: ['light', 'dark'],
  viewports: [1280],
};
const PLACE = ['control', 'state', 'theme', 'viewport'];
const FOUND = [...PLACE, 'property', 'guide', 'product'];

// A project's own list, read through a template of one control: "{path}" is replaced by that value of the item.
const pick = (item, path) => path.split('.').reduce((value, key) => value?.[key], item);
export function fill(template, item) {
  if (Array.isArray(template)) return template.map((value) => fill(value, item));
  if (template && typeof template === 'object')
    return Object.fromEntries(Object.entries(template).map(([key, value]) => [key, fill(value, item)]));
  if (typeof template !== 'string') return template;
  const whole = template.match(/^\{([^}]+)\}$/);
  if (whole) return pick(item, whole[1]);
  let missing = false;
  const text = template.replace(/\{([^}]+)\}/g, (_, path) => pick(item, path) ?? (missing = true));
  return missing ? undefined : text;
}

async function fromProject({ file, items, control }, folder) {
  const path = resolve(folder, String(file));
  if (!existsSync(path)) refuse(`from: no file ${path}`);
  const data = path.endsWith('.json')
    ? JSON.parse(readFileSync(path))
    : await import(pathToFileURL(path).href);
  const found = items ? pick(data, items) : data;
  if (!found || typeof found !== 'object') refuse(`from: ${file} has no list at "${items}"`);
  return Object.entries(found).map(([key, value]) => fill(control, { key, ...value }));
}

const PAIR = /(\S+)\s+(.+?)\s+=>\s+(\S+)\s+(.+)/;
/** The list made of --pair arguments. */
export function fromPairs(pairs, axes) {
  if (pairs.length > 5) refuse(`${pairs.length} pairs: five at most, write a list for more`);
  const controls = pairs.map((pair, i) => {
    const [, guideAt, guide, productAt, product] = pair.match(PAIR) ?? refuse(`--pair "${pair}": write '<guide address> <selector> => <product address> <selector>'`);
    return { name: `pair ${i + 1} (${guide})`, guide: { at: guideAt, selector: guide }, product: { at: productAt, selector: product } };
  });
  return { ...axes, controls };
}

// How one side opens a state or a theme. An error here is a reason for "not opened".
export function wayTo(side, state) {
  const way = side.states[state] ?? state;
  if (DEFAULTS.states.includes(way)) return { act: way };
  if (!way.selector && !way.do) throw Error(`no way to open "${state}": say it under "states"`);
  if (way.do && !way.shows) throw Error(`"${state}" has steps and no "shows", so nothing proves that it opened`);
  return way;
}
export function themeOf(side, name) {
  const theme = side.themes[name] ?? (DEFAULTS.themes.includes(name) ? {} : undefined);
  if (!theme) throw Error(`no way to set the theme "${name}": say it under "themes"`);
  return { colorScheme: theme.colorScheme ?? (name === 'dark' ? 'dark' : 'light'), set: theme.set ?? {}, ...(theme.rendered && { rendered: theme.rendered }) };
}

/** Every control in every state, theme and viewport, with what each side needs to open it, or why it cannot. */
export async function plan(list, folder) {
  const controls = [...(list.controls ?? []), ...(list.from ? await fromProject(list.from, folder) : [])];
  if (!controls.length) refuse('the list names no control');
  const base = pathToFileURL(folder + '/').href;
  const names = new Set();
  const runs = [];
  for (const control of controls) {
    if (!control.name) refuse('a control has no "name"');
    if (names.has(control.name)) refuse(`two controls are named "${control.name}"`);
    names.add(control.name);
    const axis = (key) => {
      const values = control[key] ?? list[key] ?? DEFAULTS[key];
      return Array.isArray(values) && values.length ? values : refuse(`"${control.name}": "${key}" is no list`);
    };
    const sideOf = (host, state, theme) => {
      const [all, own] = [list[host], control[host]].map((side) => (typeof side === 'string' ? { at: side } : (side ?? {})));
      const merged = { ...all, ...own };
      for (const key of ['states', 'themes']) merged[key] = { ...all[key], ...own[key] };
      try {
        if (!own.at && !all.at) throw Error('the list gives no address');
        const way = wayTo(merged, state);
        const selector = way.selector ?? merged.selector;
        if (!selector) throw Error('the list gives no selector');
        const url = new URL(own.at ?? '', new URL(all.at, base)).href;
        return { url, selector, before: merged, way, theme: themeOf(merged, theme), ...(control.traceGap && { traceGap: true }) };
      } catch (error) {
        return { notOpened: error.message };
      }
    };
    for (const theme of axis('themes'))
      for (const viewport of axis('viewports'))
        for (const state of axis('states'))
          runs.push({
            control: control.name,
            state,
            theme,
            viewport,
            guide: sideOf('guide', state, theme),
            product: sideOf('product', state, theme),
          });
  }
  for (const entry of list.accepted ?? []) {
    const missing = [...FOUND, 'reason'].filter((key) => !String(entry[key] ?? '').trim());
    if (missing.length) refuse(`an accepted difference gives no ${missing.join(', ')}: ${JSON.stringify(entry)}`);
  }
  return runs;
}

const notation = (colour) => colour.match(/[^(]*/)[0];
/** What differs between two readings of one control: { property, guide, product }, both as text. */
export function compare(guide, product) {
  const flat = ({ width, height, styles, content }) => ({ width, height, styles: { ...styles, ...content } });
  const text = (value) => (typeof value === 'number' ? `${Math.round(value * 100) / 100}px` : value);
  return differences(flat(guide), flat(product))
    .filter((d) => d.product !== undefined) // a ::before that one side lacks is one line
    .filter(({ property, guide: a, product: b }) => {
      const [p, q] = [guide.pixels[property], product.pixels[property]];
      return !(p && p === q && notation(a) !== notation(b)); // one color in two notations
    })
    .map((d) => ({
      property: d.property, guide: text(d.guide), product: text(d.product),
      ...(d.property === 'column-gap' && product.gapSource && { declaration: product.gapSource }),
    }));
}

const placeOf = (run) => Object.fromEntries(PLACE.map((key) => [key, run[key]]));
const same = (keys, a, b) => keys.every((key) => a[key] === b[key]);
const looks = ({ width, height, styles }) => JSON.stringify([width, height, styles]);

// Two states, or two themes, that look alike on one side. Never a failure: it can be meant.
function alike(runs) {
  const notes = new Map();
  const note = (key, host) => notes.set(key, [...(notes.get(key) ?? []), host]);
  const opened = runs.filter((run) => !run.notOpened);
  const first = (control) => runs.find((run) => run.control === control).state;
  for (const host of ['guide', 'product'])
    opened.forEach((a, i) => {
      for (const b of opened.slice(i + 1)) {
        if (looks(a[host]) !== looks(b[host])) continue;
        if (same(['control', 'theme', 'viewport'], a, b))
          note(`${a.control}, ${a.theme}, ${a.viewport} px: ${a.state} and ${b.state} look the same`, host);
        if (a.state === first(a.control) && same(['control', 'state', 'viewport'], a, b))
          note(`${a.control}, ${a.state}, ${a.viewport} px: ${a.theme} and ${b.theme} look the same; was the theme switched?`, host);
      }
    });
  return [...notes].map(([text, hosts]) => `${text} (${hosts.join(' and ')})`);
}

/** Sorts what was read. Each run holds two readings, or `notOpened`. */
export function judge(runs, accepted = []) {
  const found = runs
    .filter((run) => !run.notOpened)
    .flatMap((run) => compare(run.guide, run.product).map((d) => ({ ...placeOf(run), ...d })));
  const entryFor = (difference) => accepted.find((entry) => same(FOUND, entry, difference));
  const unused = accepted.filter((entry) => !found.some((difference) => same(FOUND, entry, difference)));
  const unseen = (entry) => runs.some((run) => run.notOpened && same(PLACE, run, entry));
  return {
    differences: found.filter((difference) => !entryFor(difference)),
    accepted: found.filter(entryFor).map((difference) => ({ ...difference, reason: entryFor(difference).reason })),
    notJudged: unused.filter(unseen),
    noLongerApplies: unused.filter((entry) => !unseen(entry)),
    notOpened: runs.filter((run) => run.notOpened).map((run) => ({ ...placeOf(run), notOpened: run.notOpened })),
    notes: alike(runs),
    inside: [...new Map(runs.filter((run) => !run.notOpened).map((run) => [run.control, run]))]
      .map(([control, run]) => ({ control, guide: run.guide.inside, product: run.product.inside }))
      .filter(({ guide, product }) => guide || product),
  };
}
export const exitCode = (result) =>
  result.differences.length || result.noLongerApplies.length || result.notOpened.length ? 1 : 0;

const place = (d) => `${d.control}, ${d.state}, ${d.theme}, ${d.viewport} px`;
const values = (d) => `${place(d)}: ${d.property}: guide ${d.guide}, product ${d.product}` + (d.declaration ? ` (${d.declaration})` : '');
/** The report as lines of text. */
export function report(runs, result, copies) {
  const lines = [];
  const each = (label, list, text) => list.forEach((item) => lines.push(`${label.padEnd(11)} ${text(item)}`));
  each('DIFFERS', result.differences, values);
  each('accepted', result.accepted, (d) => `${values(d)} (${d.reason})`);
  each('accepted', result.notJudged, (d) => `${values(d)} (${d.reason}); not judged, the state did not open`);
  each('OUTDATED', result.noLongerApplies, (d) => `${values(d)} (${d.reason}): this accepted difference no longer applies`);
  // A pair that never opened for one reason is one line, not one per state.
  for (const control of new Set(result.notOpened.map((run) => run.control))) {
    const closed = result.notOpened.filter((run) => run.control === control);
    const whole =
      closed.length === runs.filter((run) => run.control === control).length &&
      closed.every((run) => run.notOpened === closed[0].notOpened);
    each('not opened', whole ? closed.slice(0, 1) : closed, (run) =>
      `${whole ? `${control}, every state` : place(run)}: ${run.notOpened}`,
    );
  }
  each('note', result.notes, (text) => text);
  if (copies) {
    each('COPY', copies.found, (c) => `${c.kind}: ${c.text} (guide ${c.guide}, product ${c.product})`);
    each('left out', copies.leftOut, (r) => `${r.count} copies, a record: ${r.text ?? r.file} (${r.reason})`);
  }
  const all = (key) => [...new Set(runs.map((run) => run[key]))].join(', ');
  lines.push(
    '',
    `Looked at: ${all('control')}`,
    `  in ${all('state')}; ${all('theme')}; ${all('viewport')} px wide`,
    'Not looked at: controls, states, themes and widths that the list does not name; what a control does',
  );
  for (const { control, guide, product } of result.inside)
    lines.push(`  the elements inside ${control}: ${guide} in the guide, ${product} in the product`);
  lines.push(
    copies
      ? `  copies outside ${copies.files.guide} guide and ${copies.files.product} product files; ${copies.files.skipped} files of other kinds`
      : '  copies in the guide: the list names no source files under "copies"',
    '',
    `${result.differences.length} different, ${result.accepted.length + result.notJudged.length} accepted, ` +
      `${result.noLongerApplies.length} accepted but outdated, ${result.notOpened.length} not opened` +
      (copies ? `, ${copies.found.length} copies (a copy does not change the exit code)` : ''),
  );
  return lines;
}
