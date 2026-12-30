// Generated copy of plugins/design/skills/ui-colors/scripts/seeded.mjs. Do not edit: edit the source, then run node plugins/design/skills/ui-geometry/scripts/peer-copies.mjs.
// Keep the normal selector, scope, mode and tonal rules. Only this alternate
// stylesheet substitutes live formulas for the finished accent ramps.
export function seededVariables(system, report) {
  const seeds = {};
  const modes = {};
  for (const family of system.families.accents) {
    seeds['--colors-' + family + '-seed'] = system.modes.light.ramps[family][8].css;
  }
  for (const [id, mode] of Object.entries(system.modes)) {
    const vars = { ...mode.variables };
    for (const family of system.families.accents) {
      const prefix = '--colors-' + family + '-';
      const seed = 'var(' + prefix + 'seed)';
      if (mode.contrastMode) {
        const { offsets } = report.modes[id].families[family];
        offsets.forEach((delta,i) => {
          const channels = delta.map((n,j) => 'calc(' + 'lab'[j] + (n < 0 ? ' - ' : ' + ') + Math.abs(n) + ')');
          vars[prefix + (i+1)] = 'oklab(from ' + seed + ' ' + channels.join(' ') + ')';
        });
        continue; // Keep the generated on-solid labels that the contrast solver chose.
      }
      for (const {step, share, neutral} of report.table) {
        vars[prefix + step] = step === 9 ? seed :
          'color-mix(in oklab, ' + seed + ' ' + +(share*100).toFixed(4) + '%, var(--colors-gray-' + neutral + '))';
      }
      // Opaque black or white at the same threshold the report tests.
      const label = 'oklch(from ' + seed + ' max(0, sign(0.65 - l)) 0 0)';
      for (const [role, owner] of Object.entries(mode.roles)) {
        if (owner === family && '--colors-' + role + '-on-solid' in vars) {
          vars['--colors-' + role + '-on-solid'] = label;
        }
      }
    }
    modes[id] = vars;
  }
  return { seeds, modes };
}
