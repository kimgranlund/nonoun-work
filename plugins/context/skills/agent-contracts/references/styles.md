# Look up a styling decision

Use this optional, read-only view when an agent needs to explain a property or assess a token change. Start with the producer’s existing component IDs and token authority. Use `design:ui-design-system` for UI semantics and review. Keep native formats. A flat [resource catalogue](catalog.md) can pin a reviewed projection in `evidence`. Existing catalogues need no new fields. A CSS selector never confers permission.

## Follow one fact

Trace **selector → declaration → effective binding → token → consumers**. Reverse the joins for impact analysis. Keep all candidates so a losing rule stays visible. The same selector can occur in multiple rules. The same declaration can win on one surface and lose on another.

1. Resolve the component and part through stable IDs. Record a context for one consumer, property, surface, variant, state and environment. Include the host build, theme, browser, viewport, input, media conditions and pseudo-element as applicable. Split ambiguous labels and return choices. Never silently pick the first host.
2. Preserve a declaration ID, selector, source location, property and raw value. Link token IDs exactly, including case. Record alias and fallback paths, unresolved references and literals separately in the producer. Derive reverse uses from the same edges.
3. Attach trace and delivery receipts only to the assessed revision and context. Keep paths, screenshots, URLs, decision notes and raw receipts private. Review even the projected selectors and values for sensitive data before sharing.
4. Regenerate from an independently trusted export on every change. Pin the exact input bytes and compare all rows before lookup. Recheck source inventory coverage and observed receipts separately. Rolling both snapshots back, omitting a dependency upstream or inventing a receipt can fool a structural check.

| Claim | Minimum evidence and stop |
|---|---|
| Declared | An authored declaration in the scoped inventory. It may never match. |
| Matched | The selector applies to the observed element in this state. Other declarations may also match. |
| Effective | A trace identifies the winning declaration for this property. Check origin, importance, layers, specificity, scope, order, inheritance and active transitions. |
| Computed | Record the observed value in this host, including units. A value alone cannot identify its source or prove what was painted. |
| Verified | A separate receipt checks the observation against the intended result. Scope exceptions to the winning binding with reason, evidence, owner, decision and inclusive UTC review date. Preserve deviations. |
| Shipped | Require product delivery evidence for the approved implementation. A verified guide, demo or screenshot cannot establish shipment. |

Use [conformance](conformance.md) for release-level assessments, including failures, accessibility and acceptance decisions. The example’s `verified` covers only this property. A false claim flag means no positive claim. A null match, winner or computed value means unresolved. Stop before attributing a winner when `effective` is unknown.

## Repeat the slider lookup

Use Node 20+ and `npm ci --ignore-scripts` in a disposable skill copy. The fictional [private input](../assets/styles/source.json) joins producer records and scoped observations. The [generated registry](../assets/styles/registry.json) omits receipt locators. The [adapter](../scripts/styles.mjs) validates the input, checks the digest and compares a fresh projection. Each file it reads may be up to 1 MiB.

```sh
s=assets/styles/source.json
r=assets/styles/registry.json
node scripts/styles.mjs "$s" --build > rebuilt.json
node scripts/styles.mjs "$s" "$r"
node scripts/styles.mjs "$s" "$r" '{"consumer":"slider.thumb","context":"guide.light.hover"}'
node scripts/styles.mjs "$s" "$r" '{"token":"--slider-hover-face"}'
npm test
```

Both selectors match the guide thumb. Only `.slider:hover .thumb` wins. Its background uses `--slider-hover-face`. The reverse lookup finds guide and product bindings. Only the product has a shipment receipt. Query `--slider-face` to see two overridden uses.

Combine exact filters for `selector`, `declaration`, `consumer`, `context`, `property` or `token`. Token queries list the direct uses only: a token reached through an alias is not followed, so query each alias too. Other queries spanning multiple contexts return `ambiguous`. Exit 2 means ambiguous or unknown, 1 means invalid or stale, 0 means a successful operation. A resolved row can still describe a losing declaration. The [negative controls](../tests/styles.test.mjs) exercise those distinctions.

This adapter accepts simple literals and direct `var(--name)` values. It consumes recorded observations. Use a browser and a CSS parser for extraction, complex values, shorthand expansion and cascade analysis. The checker cannot verify live CSS, authenticate receipts or establish publication.

To compare these fictional records with a live CSS fixture, follow the shared regression exercise in `design:ui-design-system` with `design:ui-frameworks`. Both companion skills are optional.
