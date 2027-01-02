# Test a design system against a release

Start with one component, its composite parent and a second surface. Compare the guide, rendered product and actual distribution at named revisions. Track source reuse, fixture mode, design approval, product implementation and publication independently. A shared source file in a silent demo proves reuse only.

## Generate the matrix

Use Node 22+. Judge each target (a subject on a surface, in a variant and environment) on seven separate questions:

| Check | Evidence |
|---|---|
| declared | The requirement, decision and owner that apply |
| resolved | The actual value, path, capability or dependency selected |
| rendered | What appeared in the target host |
| behavioral | Which input changed what, and how rejection or recovery worked |
| accessible | That the intended user could perceive and operate it with the relevant adaptations |
| published | The approved implementation actually delivered to this audience |
| verified | An independent check that reproduced the claim on this artifact |

Record `pass` with an evidence locator, `fail` with evidence and a reason, `unknown` with the missing fact, or `not-applicable` with a scoped reason. An `accepted-exception` keeps the observation and adds a reason, an owner, a decision reference and a review date; review it again once that date has passed. It is not an approval. Only an approved, implemented target can pass `published`. Leave `verified` unknown while another check is pending or failing. Mark `verified` `not-applicable` only when every other check of that target is also `not-applicable`, and always then; review each target excluded this way before signing off the rest. Bind the report to the release digest and source revision, and keep it apart from the UI catalog.

The commands below need only this skill, up to the `release=` line. The last two use the optional `context:agent-contracts`, which writes the report template and checks a filled report against the release; set `AC` to an explicitly trusted local copy with its locked dependencies installed in a disposable directory. Without it, keep the report by hand with one row per target and check, all starting `unknown`, and report the paired validation as not checked.

```sh
work=$(mktemp -d)
node scripts/example.mjs > "$work/inventory.json"
node scripts/generate.mjs "$work/inventory.json" assets/example "$work/guide"
node scripts/matrix.mjs "$work/guide" assets/conformance/plan.json "$work/release"
release="$work/release/release.json"
node "$AC/scripts/conformance.mjs" "$release" --template > "$work/report.json"
node "$AC/scripts/conformance.mjs" "$release" "$work/report.json"
```

The [plan](../assets/conformance/plan.json) produces ten targets and seventy unknown checks. The last command, when you have it, returns 2 until reviewed. Preserve the output as an internal record. Never convert missing observations into a pass. With the companion, run `node scripts/exercise-contracts.mjs "$AC"` for the paired regression, including a freshly hashed incompatible dependency and stale observations. Also run the [catalog checks](contracts.md#check-a-release).

1. Start from a freshly generated trusted guide. Use a reviewed, duplicate-free plan. Enumerate all host and environment pairs, then the variants for each subject. An omitted variant list means one regular variant. Compare both lists with independent product entry points. Declare browser, mode, scheme, viewport and input where needed. The [adapter](../scripts/matrix.mjs) expands their product, rejects unknown observations and leaves unrecorded targets unknown. Partition large runs before the 1 MiB exchange limit.
2. List the examples reviewers can actually locate. A sheet **illustrates** a subject directly or indirectly. A parent **composes** children from its declared inventory. Each composite needs a demonstration of its own orchestration, including focus order, interruption and recovery. Review `needsExample` and `needsOrchestration` even with full child coverage. Explicitly map any different native IDs to canonical IDs. Keep separate, typed links to tokens, symbols and their consumers. Count unmatched IDs in both directions. Never infer containment from an anchor.
3. Record adoption for each observed cell. A removable tag might ship while a disabled tag appears only in the guide. A channel that publishes a demo cannot establish adoption in the product. Pin native sources, registry inputs, staging and deployment separately. Rerun the matrix against the current guide and compare index bytes before reusing a report. The exchange pins the snapshot it was given. It cannot detect later edits to external inputs by itself.
4. Fill the template, or your own table, from receipts. Check applicability dimension by dimension. Record test output, artifact locator, environment and producer. Keep an accepted exception on the affected check with reason, evidence, owner, decision and review date. Reassess after a release or expiry. Report totals by status and list unobserved cases. Keep private paths and source artwork out of public handoffs.

## Probe the actual control

Run the [offline example](../assets/conformance/probe.html) using an existing trusted Playwright installation (1.49 or later) and matching browsers. Pass its absolute ESM entry path. Use the same exports from [probe.mjs](../scripts/probe.mjs) in the product harness.

```sh
node scripts/probe.mjs "$PLAYWRIGHT_ENTRY" chromium
```

- **Matched controls.** Use `matched` before you call a guide control and a product control the same. See [below](#compare-the-same-control). To compare many controls in every state from a list, use [the command](drift.md).
- **Computed bindings.** On a disposable, stable page with transitions disabled, use `binding` with the actual token owner selector, a property, expected computed string, a distinct sentinel, its expected computed result and the effective fallback. It perturbs the property source and restores inline styles. A second existing token may start with exactly the same value. Require that the wrong binding fails. Check theme overrides, inherited aliases, registered defaults, unsupported syntax and fallback branches separately. For example, prove which radius drives a smooth corner and separately test its circular fallback.
- **State.** Use `distinctAtRest` on a stable locator. Supply a real activation and a function that moves the pointer away, blurs and waits for settling. Keep other content fixed. Check semantic value and compare the visible region in both states. For sliders also assert the thumb position at both endpoints and midpoint. Measure focus, disabled behavior, and contrast independently. A pixel change can be incidental. Keep both images for human review. Verify forced colors on a native host before claiming platform support.
- **Type and geometry.** Use `compareType` and `measure` on the parts that `sameControl` returns. Compare font family after loading, size, weight, tracking, line height, padding, corner shape, bounds and overflow across the guide, app, secondary screens and exports. Scope intentional wordmark and label exceptions. For a shared color role, check every consumer in each scheme.
- **Content and motion.** Test the real renderer with supported blocks, literal markup, links, list depths, long code and localized text. Use each limit minus one, the limit and one beyond. Check truncation, escaping, fallback, error recovery and keyboard focus. Test animation trigger, interruption, final state and reduced motion separately from decorative motion.

The sample checks a switch and one matched action at two widths with and without forced colors. It deliberately substitutes an equal-valued token, a wrong fallback, a tracking mismatch, a lost state cue, another action of equal height and a changed part padding. It exercises plain-text choices below, at and above a sample limit, then recovers. Keep fixture dimensions and limits local to the example. Run on a disposable copy. Never load a script or executable named by an untrusted release.

## Compare the same control

Two buttons of equal height are not a matching pair. Prove which control and part each side shows, then measure.

Describe each side for `matched(guide, product, properties)`:

- **Same on both sides:** `component`, `part`, `fixture` (the data), `variant`, `state`, `role` and `name`. Take the ids from the component's own manifest.
- **Own to each side:** `host`, `page`, `context` (`selector`, `role`, `name`), `control` (a selector inside the context), `partSelector` (inside the control; required for every `part`, except the part named `control`, which is the control itself) and `proof`.
- **`proof`:** a selector for each of `component`, `fixture`, `variant` and `state` that is true in that host's native markup. The fixture's selector may match an ancestor. For a control at rest use `:enabled:not(:hover, :focus-within, :active)`, and add the persistent value, such as `[aria-checked=false]`. A selector that matches anything proves nothing.

The check finds each control by its place, then requires the browser's accessible role and name, one part, every proof and the same viewport, scale, color scheme, forced colors and motion setting. Only then does it read the part's size and the listed properties. An identity failure names both sides; a difference names the property and both values. Sizes may differ by one layout step (0.02 px), styles not at all. If the two hosts need different names for one action, record that as a finding first. `actionSides` in [probe.mjs](../scripts/probe.mjs) is a worked pair with different native markup.

### Trace one part

1. Run `matched` with the property in question, such as `padding-inline-start` on the label.
2. Run `binding` on that part in the guide and again in the product, with the same token, its owner in each host and a distinct sentinel. The token that moves the value is the effective one. An equal literal passes step 1 and fails here.
3. Find the declaration that reads the token in the product's own source, and confirm it is in the built stylesheet. That file is the product consumer.
4. Record component, part, property, token, owner, value, consumer file and revision. For the sample: `action`, `label`, `padding-inline-start`, `--action-indent`, `html`, `8px`, the `.app-label` rule.

### Say what was measured

| Check | It shows | Write |
|---|---|---|
| Shared scale: `sharedScale` on any two controls | One property has one value on both | "Both are 32px high. Whether they are the same control was not checked." |
| Matched comparison: `matched` | The same control and part, in the same data, state and environment, has the same size and listed properties | "Save draft, part label: size and inline padding match in the guide and the product." |
| Behavior: real input on each host | What a key, pointer or command did there | "Space saves the draft in the product. Not tried in the guide." |

Report the three on separate lines. One never stands in for another. Never report a shared scale result as parity. A matched comparison covers its listed properties, one state and one environment, so name them.

If the product cannot run, pass `{ host, unavailable: 'why' }` as its side: `matched` returns `result: 'unverified'`, not a pass. Write "unverified", the reason and what would let it run. Leave its checks `unknown` in the report. A guide-only measurement, a source reading or a simulation of the product does not replace the missing side.

## Linked controls

Use the [spacing comparison](drift.md#check-a-spacing-relationship) on both the main control and its row. Include the selected profile, render signal, affected part, expected and observed values, winning declaration or missing evidence, and the reason for any scoped exception. Keep a frozen-gap fault as a negative control.
