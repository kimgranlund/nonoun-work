// Keep the normal selector, scope, mode and tonal rules. Only this alternate
// stylesheet substitutes live formulas for the finished accent ramps.
export function seededVariables(system, table) {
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
      for (const {step, share, neutral} of table) {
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
