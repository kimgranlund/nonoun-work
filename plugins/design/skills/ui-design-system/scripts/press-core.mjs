// The part of press.mjs that needs no browser: which keys, what counts as a reaction, the verdict, the report.

const KEYS = {
  a: ['Enter'],
  link: ['Enter'],
  checkbox: ['Space'],
  switch: ['Space'],
  radio: ['Space', 'ArrowDown'],
  range: ['ArrowRight', 'ArrowLeft'],
  slider: ['ArrowRight', 'ArrowLeft'],
  spinbutton: ['ArrowUp', 'ArrowDown'],
  combobox: ['ArrowDown', 'Enter', 'Space'],
  picker: ['ArrowDown'],
  text: ['1', 'Delete'],
};
/** What is tried on a control, one after the other, until something happens. */
export function attempts({ kind }, how) {
  if (how === 'keyboard') return KEYS[kind] ?? ['Enter', 'Space'];
  // A click in the middle of a slider that stands in the middle changes nothing.
  return kind === 'range' || kind === 'slider' ? ['drag right', 'drag left'] : ['click'];
}

/** The places that differ between two readings, without those that change by themselves. */
export function moved(before, after, noise = []) {
  return [...new Set([...Object.keys(before), ...Object.keys(after)])].filter(
    (place) => before[place] !== after[place] && !noise.includes(place),
  );
}

/** The element at a place, also one that came or went. */
export const elementAt = (before, after, place) => (after.places[place] ?? before.places[place]).split('\n')[0].slice(0, 90);

/** The accessibility tree without names and texts: what is left to compare on a page where a text changes by itself. */
export const shape = (tree) => tree.replace(/ ".*"|: .*$/gm, '');

/** What happened between two readings, or undefined. `noise` is what the page does without a press. */
export function reaction(before, after, noise, attempt) {
  const [place] = moved(before.places, after.places, noise.places);
  if (place) return `the page changed at ${elementAt(before, after, place)}`;
  if (after.url !== before.url) return `the address changed to ${after.url}`;
  // A press puts the focus on the control itself, or takes it from where it was. That is no answer.
  if (after.focus !== before.focus && !after.near) return `the focus moved to ${after.focused}`;
  if (after.tree !== before.tree && !noise.tree) return 'the accessibility tree changed';
  if (shape(after.tree) !== shape(before.tree) && !noise.shape) return 'the accessibility tree changed';
  // Space and the arrow keys scroll any page, and so does a link to "#".
  if (['click', 'Enter'].includes(attempt) && !after.bare && moved(before.scrolled, after.scrolled).length) return 'the page scrolled';
}

/** The class of one control under one input, with the reason. */
export function verdict(control, { failed, reacted, why, looksSame }) {
  if (reacted) return ['reacted', reacted + (control.marked ? '; it is marked as an illustration' : '')];
  if (failed) return ['not tried', failed];
  if (control.marked) return ['illustration only', 'marked in the page'];
  if (control.says)
    return looksSame
      ? ['refuses', `${control.says}, and it looks the same without that`]
      : ['no verdict', `${control.says}, and it shows`];
  if (control.chosen) return ['no verdict', `${control.chosen}: it is chosen already`];
  if (why === 'out of sight') return ['no verdict', 'out of sight until it has the focus'];
  return ['nothing changed', why];
}

const FAULTS = ['nothing changed', 'refuses', 'not tried'];
export const exitCode = (pages) => (pages.some((page) => page.results.some((r) => FAULTS.includes(r.class))) ? 1 : 0);

const LABELS = ['nothing changed', 'refuses', 'not tried', 'no verdict', 'illustration only', 'reacted'];
/** The report as lines of text. A page is { address, results, hidden, frames, noise, tree }. */
export function report(pages, { width }) {
  const lines = [];
  for (const page of pages) {
    lines.push(page.address);
    for (const label of LABELS) {
      const same = new Map();
      for (const { control, how, why } of page.results.filter((r) => r.class === label)) {
        const text = `${control}, ${how ? '%' : 'every input'}${why ? `: ${why}` : ''}`;
        same.set(text, [...(same.get(text) ?? []), how]);
      }
      for (const [text, hows] of same) lines.push(`  ${label.padEnd(17)} ${text.replace('%', () => hows.join(' and '))}`);
    }
  }
  const count = (label) => pages.flatMap((p) => p.results).filter((r) => r.class === label).length;
  const sum = (key) => pages.reduce((total, page) => total + (page[key] ?? 0), 0);
  lines.push(
    '',
    `By control and input: ${LABELS.map((label) => `${count(label)} ${label}`).join(', ')}`,
    'A reaction is no proof of the right reaction. Look at what each control did.',
    `Not looked at: ${sum('hidden')} hidden controls, ${sum('frames')} frames, what appears only after a press, other themes and any width but ${width} px,`,
    '  other keys, touch, and controls without a native element, a role, an onclick or a hand cursor',
    'Ways to a server that were looked at: page changes, downloads, web requests, WebSockets and WebRTC. Any other way out was not looked at.',
  );
  for (const { address, noise, tree } of pages) {
    if (noise?.length) lines.push(`  ${address}: ${noise.length} things that change without a press, such as ${noise[0]}`);
    if (tree) lines.push(`  ${address}: ${tree}`);
  }
  return lines;
}
