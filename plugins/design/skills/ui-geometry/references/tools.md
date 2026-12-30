# Page analysis and fitting tools

Paths are relative to the skill folder.

- `references/dimensions.json`: the nine dimensions pages vary along (six named), with each archetype's mean. `node scripts/dimensions.mjs observed.json` places a page on them; `scripts/dimensions.test.mjs` checks it.
- `references/archetypes.json`: the archetypes as profiles (family, stance, bands, signature, dials) and each observable's meaning. `scripts/archetypes.mjs` scores a preset or values on them; `scripts/archetypes.test.mjs` checks them.
- `scripts/observe.js`: the in-page observer (63 of 72 observables); `scripts/observe.mjs` runs it in Playwright, adds nine and ranks the archetypes; `scripts/observe.test.mjs` checks its names.
- `scripts/conditions.mjs`: tries pages under the difficult conditions of `references/conditions.md`, reading each through `scripts/conditions.js`; `scripts/conditions.test.mjs` checks the first, `scripts/check-conditions-browser.mjs` (needs Playwright) both on real pages.
- `scripts/neighbours.mjs`: checks named pairs of parts under the same conditions, or proposes pairs, reading through `scripts/neighbours.js`; tested in `scripts/neighbours.test.mjs` and the browser check above.
- `scripts/rule.mjs`: computes sizes again from `ui-geometry.rule.json`, or proposes that file (`scripts/rule.test.mjs`).
- `scripts/kit-parity.test.mjs`: affine against `references/affine-kit.json`, and each theme preset against `references/affine-kit.<theme>.json` (`scripts/kit-fixture.mjs`), by `scripts/kit-map.mjs`.
- `scripts/fit.mjs`: the fitter (report, fitted preset, before/after page; `ROLES`, the length roles); `scripts/collect.js` collects lengths in the page; `scripts/fit.test.mjs` tests the fitter, `scripts/check-fit-browser.mjs` (needs Playwright) both on rendered controls.
