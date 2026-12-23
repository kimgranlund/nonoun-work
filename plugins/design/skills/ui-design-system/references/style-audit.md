# Audit who controls a style

Start with a question such as “Why is the level thumb square in the guide and round in the app?” Record the host build, component, part, fixture, variant, state, expected property and environment. Use the project's conventions. A layer count, selector prefix, control size or specificity limit from another system is only an example.

Before grading findings, [classify the guidance](principles.md#classify-the-guidance). For the intended boundaries see [CSS architecture](css-architecture.md) and the [selector taxonomy](selector-taxonomy.md).

## Map the cascade

1. Capture each entry in load order for the app, guide, embedded artifacts, print and standalone exports. Include route chunks, resets, CSS injected at runtime, inline declarations, libraries and shadow boundaries. Compare source imports with the actual built CSS, including order after bundling. Mark inaccessible sheets unknown. Check both cold load and navigation.
2. Identify the authority for each property. A typical split is foundations for tokens, primitives for faces and internal geometry, patterns for relationships, views for placement and guide layout for demo spacing. Keep state simulations and deliberate overrides named and narrow. Record the owner of a composed control separately from the owner of each part. Decide whether the host may change a public token or needs a declared variant.
3. Inventory selectors by intent. Separate component roots, parts, state, context, structural layout, utilities, simulation hooks and emergency overrides. Review IDs, broad descendants, accidental global resets, private part access, escalating specificity and important declarations. Zero specificity can be a good local policy. A suffix outside `:where()` still counts. A rule with an ID inside `:where()` can violate an ID policy even at zero specificity.
4. For a disputed property, retain the matched candidates, skipped conditions, winning rule and source location. Inspect origin, importance, layers, specificity, scope proximity and source order. Normal unlayered author styles beat normal layered rules. Important declarations reverse layer priority. Check animation, transition, inheritance, shorthand resets and invalid computed values before blaming a selector.
5. Probe the same part with [matched controls and token perturbation](conformance.md#compare-the-same-control). Include neighbours outside the host. Change the token at the actual owner to a distinct sentinel and restore it. Confirm the winner in a cascade trace. Matching values alone can hide a disconnected token.

## Run a source inventory

Use a disposable copy with Node 20+ and `npm ci --ignore-scripts`. Run from this skill. Inventory first, then introduce a reviewed project policy.

```sh
node scripts/style-audit.mjs assets/styles entry.css assets/styles/policy.json
node scripts/style-audit.mjs "$PROJECT" ui/entry.css > source.json
node scripts/style-audit.mjs "$BUILD" app.css > built.json
node scripts/style-fixture.mjs
```

The [scanner](../scripts/style-audit.mjs) follows local CSS imports under one trusted root, preserving repeated imports and conditions. It expands standard nesting, skips keyframes, splits selector lists and reports rule and declaration locations, specificity, token reads and contexts. Keep each import occurrence when aligning source and built output. Layer names are in first encounter order, including conditional branches. Confirm active ordering in the browser. Exit 0 means no configured finding, 1 means findings, 2 means incomplete inventory. An inventory without a policy is descriptive only.

The optional [sample policy](../assets/styles/policy.json) illustrates these independent checks.

| Key | Interpretation |
|---|---|
| `order`, `layered` | Exact sequence of first layer mentions, including sublayers, and whether rules may sit outside layers |
| `owners` | Map root-relative rule files to an owner and allowed layer names. An unmapped rule fails when the map is supplied. The empty string denotes unlayered CSS. |
| `max`, `noIds`, `noImportant` | Lexicographic ceiling for ID, class and type specificity, plus separate bans on IDs and important declarations |
| `scope` | Require an enclosing scope. Inspect its boundaries separately. |
| `contexts` | Attribute names whose descendant or child selectors need nested-host testing. This is a heuristic for review. Complex functional selectors can hide a relationship or cause false positives. |

Use trusted, duplicate-free policy JSON. The scanner expects ordinary CSS files and local relative paths. Supply compiled output for preprocessor aliases, external imports, unusual escapes or unsupported nesting. Compare embedded style fragments separately. Declarations written directly in `@scope` are listed under `:where(:scope)`, the root they style. IDs in a scope's own prelude are not checked by `noIds`. The parser is lenient, so an invalid selector that a browser drops can still be listed. The scanner does not simulate live media conditions, cascade winners, shadow DOM or script behaviour.

## Reproduce the host

| Vary independently | Inspect |
|---|---|
| Theme, material and density | Nest contrasting panels in both orders. A bounded scope stops selectors. Reset inherited variables at the inner boundary too. |
| Viewport, container and content | Pair a narrow panel with a wide neighbour in a single wide viewport. Repeat at each threshold and one pixel on either side. Check wrapping, focus clipping, reachability and overflow. |
| Rest, hover, focus, press, selection and disabled | Use real pointer and keyboard input in isolation and together. Check focus against hover, persistent selection after blur, disabled behaviour, forced colours and reduced motion. |
| App, guide, exports and print | Compare matched identities first. Record size, type, padding, radius, border, fill, outline, motion and actual behaviour independently. Inspect transient states and settled values. |

Classify each difference as shared behaviour, approved variant, host layout, guide simulation, defect or unverified. For exceptions require an owner, property, scoped context, rationale, evidence, decision and review date. Bind the [release matrix](conformance.md) to the assessed revision. Keep private traces separate. Index declarations, effective bindings, token consumers and receipts by stable ID, one row per consumer, property and context, and keep the losing declarations. Say declared, matched, effective, computed, verified or shipped only with evidence for that claim. `context:agent-contracts` has a style projection that does this lookup if it is installed; without it, keep the rows in your report and mark the lookup as not checked. Keep shipped status separate from guide verification.

For migration, freeze a baseline per host. Compare by stable owner, component, part, context and rule ID with locations as evidence. Block new violations, report remaining debt and remove exceptions after verification. Fix the earliest shared source, rebuild and repeat across consumers. Follow the [lint strategy](lint.md) for rollout.

## Shared regression exercise

This exercise is optional: it needs `design:ui-frameworks` and `context:agent-contracts` beside this skill. Without them, run `node --test` here, repeat the host cases above by hand on the product, and report the shared exercise as not run. With them, use trusted copies of the three skills. Install the pinned dependencies in this skill and in `agent-contracts` with `npm ci --ignore-scripts`. Set the three variables below to absolute skill or project directories. The Playwright project needs Chromium installed.

```sh
node "$FRAMEWORKS/scripts/probe-hosts.mjs" "$PW"
node scripts/style-proof.mjs "$CONTRACTS" "$FRAMEWORKS" "$PW"
```

The first command exercises the shipped button recipe. The [second](../scripts/style-proof.mjs) joins the [slider fixture](../assets/styles/entry.css) to the fictional style registry in `agent-contracts` and uses the host probe from `ui-frameworks`. The sample pins the start lines of slider rules and theme declarations. Update the sample records and regenerate the projection if these move. The fictional receipts are separate from the browser version printed by this run.

Require the clean sample to pass and each mutation to fail for the intended reason. The [static suite](../scripts/style-fixture.mjs) covers indentation, selector suffixes, layer order and file ownership. The shared exercise catches a guide override, nested material leak, equal literal, viewport substitution, hover hiding focus, geometry mismatch, stale registry and false shipment. The hosts simulate one slider state. Repeat on the actual release before claiming parity.
