# Integrating a kit with host CSS

Start with the [recipe contract](../docs/specs/css-contract.md) for this kit. For another system, record its actual selectors, layer order, public tokens, owner boundaries and allowed variants. Keep the project's naming and composition conventions. Lint can check a recipe in isolation. Test the cascade again where the component runs.

1. Load the production sheets in order, including resets, utilities and route-specific styles. For this kit establish `reset, base, tokens, recipes, utilities` first. Put normal host resets in `base`. An unlayered normal declaration can beat every normal layered recipe, even at low specificity. Keep intentional utility overrides narrow. Check the affected component, a matched peer and an outside neighbour. Inspect the winning declaration and layer before changing specificity.
2. Scope a whole preset to its own region and stop at a different preset, e.g. `@scope ([data-material="lit"]) to ([data-material="flat"])`. With more than two presets, the limit is any region that names another one: `to ([data-material]:not([data-material="lit"]))`. Test both nesting orders, including a property only the outer preset supplies. The limit stops selector matching. Inherited custom properties still cross it, so rebind or reset those at the inner owner. Without the limit, a property only the outer preset sets leaks into the inner region. Where a region changes a single setting, such as lighting, or where a target browser lacks `@scope`, use inherited toggles instead. Give each setting value a custom property that is empty while that value holds and `initial` while it does not (write the empty one as `/**/` if a style system drops a value that is only a space). Prefix each entry with every toggle it needs, `var(--is-lit) var(--is-clear) <value>`, so it is valid only while all of them hold. Build the token's `var()` fallback chain so that the last pass is tried first and the last valid entry in pass order wins, and declare the tokens again on every element that carries a setting or a scheme. Test the chain by evaluating it. For the full preset tables, use `ui-materials` (Nesting presets) if it is installed.
3. Compare the same content, density, component, variant and state on each host. Compare one state with rest separately when it promises stable geometry. Name any permitted differences and verify their values. A peer on the same page moves with a rule that hits every instance, so also check at least one instance against fixed sizes from the kit. Try the narrow panel in a wide viewport and a wide neighbour. Check wrapping, reachability and clipping as well as scroll width. A viewport breakpoint alone cannot detect a narrow embedded panel.
4. Drive hover, Tab focus, both together and disabled under the pointer. Identify which property shows each state. Check a token at its real owner by changing only that token to a distinct temporary value, observing the consumer and restoring the owner. An equal literal passes a baseline colour check.

## Reproduce or adapt

From this skill, `node scripts/probe-hosts.mjs <scratch>` runs the shipped button recipe with a fixture host and deliberately broken variants. Supply an external project containing `node_modules/playwright` and installed Chromium, or set `PW` to that folder and omit the argument. Exit 2 means setup failed, 1 means the run failed. The kit still loads without a build step or Playwright.

Import [probeHost](../scripts/probe-hosts.mjs) for a trusted, self-contained reproduction. Pass a disposable light-DOM Playwright page with reduced motion and a known viewport. Each check replaces the page contents. Supply CSS text in load order, with imports resolved, and body markup. For example, with the kit's reset, tokens and button CSS in `kitCSS`:

```js
const findings = await probeHost(page, {
  css: kitCSS + 'main { --button-face: #123 }',
  html: '<main><ui-button id="save" tabindex="0">Save</ui-button></main>',
  checks: [{
    selector: '#save',
    styles: { 'background-color': 'rgb(17, 34, 51)' },
    token: { owner: 'main', name: '--button-face', value: 'rgb(9, 17, 23)', property: 'background-color' },
  }],
});
assert.deepEqual(findings, []);
```

Use one unique target per check. `state` defaults to `rest`. `hover`, `focus`, `focus-hover` and `disabled-hover` use real pointer or keyboard input. Make the focus target first in Tab order. Supply disabled markup for the last case. `styles` and the sentinel `value` use exact computed strings. `within` names the ancestor for a horizontal overflow check. `match` names a distinct peer for rendered width and height, padding, border widths, corner radii and font size. Use `allow: ['height']` with `styles: { height: '40px' }` for an explicitly taller variant.

Findings give the selector, state, property, expected and actual values and a code (`host-style`, `host-token`, `host-state`, `host-overflow` or `host-geometry`). A check's `code` can label its style mismatches. Invalid fixtures can throw. A pass covers only the sampled properties and states. This fixture uses CSS before component upgrade. Verify activation, keyboard behaviour, actual paint, accessibility modes, shadow roots and production loading in their real hosts.

For the full stylesheet graph and a shared slider exercise, follow the style audit route in `ui-design-system`. For a read-only index of the measured bindings use the style projection in `context:agent-contracts`. The host check runs independently of both.
