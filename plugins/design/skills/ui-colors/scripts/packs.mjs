import { SCALE_ROLES } from './system/roles.js';

// Build all packs before the first write. A missing dark value must never fall
// through to an inherited default, even when all light values are present.
export function palettePacks(options, families, gamuts, inGamut) {
  if (options.packs === undefined) {
    if (options.layer !== undefined) throw Error('--layer requires --packs');
    return [];
  }
  const slots = options.packs.split(',').map(s => s.trim());
  const allowed = [...new Set([...SCALE_ROLES, 'danger', 'gray', ...families.neutrals])];
  for (const slot of slots) {
    if (!allowed.includes(slot)) throw Error('Unknown slot "' + slot + '". Slots: ' + allowed.join(', '));
  }
  if (new Set(slots).size !== slots.length) throw Error('Duplicate slot in --packs');
  const { layer } = options;
  if (layer !== undefined && layer.split('.').some(part =>
    !/^[a-z_][\w-]*$/i.test(part) || /^(initial|inherit|unset|revert|revert-layer|default)$/i.test(part))) {
    throw Error('Invalid CSS layer name');
  }
  const steps = Array.from({ length: 12 }, (_, i) => String(i + 1));
  const keys = [...steps, ...steps.map(step => 'a' + step), 'on-solid'];
  const packs = [];
  for (const [gamut, dir, src] of gamuts) {
    for (const family of families.all) {
      const selector = '.palette-' + family;
      const lines = [selector + ' {'];
      for (const key of keys) {
        const pair = [options.light, options.dark].map(id => {
          const mode = src.modes[id];
          const raw = key === 'on-solid'
            ? src.labelColors?.[mode.solidLabels?.[family]?.label]?.css
            : mode.variables['--colors-' + family + '-' + key];
          if (!raw) throw Error(family + ' (' + id + ') missing --colors-' + slots[0] + '-' + key);
          return inGamut(raw, gamut);
        });
        const value = pair[0] === pair[1] ? pair[0] : 'light-dark(' + pair.join(', ') + ')';
        for (const slot of slots) lines.push('  --colors-' + slot + '-' + key + ': ' + value + ';');
      }
      lines.push('}', '');
      const rule = lines.join('\n');
      const css = layer ? '@layer ' + layer + ' {\n' + rule + '}\n' : rule;
      const names = new Set([...css.matchAll(/^  (--[\w-]+): .+;$/gm)].map(m => m[1]));
      for (const slot of slots) for (const key of keys) {
        const name = '--colors-' + slot + '-' + key;
        if (!names.has(name)) throw Error(selector + ' missing ' + name);
      }
      packs.push({ path: dir + '/packs/' + family + '.css', class: selector, slots, layer, css });
    }
  }
  return packs;
}
