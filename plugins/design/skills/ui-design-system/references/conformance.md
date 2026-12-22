# Test a design system against a release

Start with one component, its composite parent and a second surface. Compare the guide, rendered product and actual distribution at named revisions. Track source reuse, fixture mode, design approval, product implementation and publication independently. A shared source file in a silent demo proves reuse only.

## Generate the matrix

Use Node 20+. Set `AC` to an explicitly trusted local copy of `agent-contracts` with its locked dependencies installed in a disposable directory. Read its `references/conformance.md` for the shared checks and exception rules. Its `assets/conformance.schema.json` owns the exchange. Keep the UI catalogue and evidence separate.

```sh
work=$(mktemp -d)
node scripts/example.mjs > "$work/inventory.json"
node scripts/generate.mjs "$work/inventory.json" assets/example "$work/guide"
node scripts/matrix.mjs "$work/guide" assets/conformance/plan.json "$work/release"
release="$work/release/release.json"
node "$AC/scripts/conformance.mjs" "$release" --template > "$work/report.json"
node "$AC/scripts/conformance.mjs" "$release" "$work/report.json"
```

The [plan](../assets/conformance/plan.json) produces ten targets and seventy unknown checks. The last command returns 2 until reviewed. Preserve the output as an internal record. Never convert missing observations into a pass. Run `node scripts/exercise-contracts.mjs "$AC"` for the paired regression, including a freshly hashed incompatible dependency and stale observations. Also run the [catalogue checks](contracts.md#check-a-release).

1. Start from a freshly generated trusted guide. Use a reviewed, duplicate-free plan. Enumerate all host and environment pairs, then the variants for each subject. An omitted variant list means one regular variant. Compare both lists with independent product entry points. Declare browser, mode, scheme, viewport and input where needed. The [adapter](../scripts/matrix.mjs) expands their product, rejects unknown observations and leaves unrecorded targets unknown. Partition large runs before the 1 MiB exchange limit.
2. List the examples reviewers can actually locate. A sheet **illustrates** a subject directly or indirectly. A parent **composes** children from its declared inventory. Each composite needs a demonstration of its own orchestration, including focus order, interruption and recovery. Review `needsExample` and `needsOrchestration` even with full child coverage. Explicitly map any different native IDs to canonical IDs. Keep separate, typed links to tokens, symbols and their consumers. Count unmatched IDs in both directions. Never infer containment from an anchor.
3. Record adoption for each observed cell. A removable tag might ship while a disabled tag appears only in the guide. A channel that publishes a demo cannot establish adoption in the product. Pin native sources, registry inputs, staging and deployment separately. Rerun the matrix against the current guide and compare index bytes before reusing a report. The exchange pins the snapshot it was given. It cannot detect later edits to external inputs by itself.
4. Fill the template from receipts. Check applicability dimension by dimension. Record test output, artifact locator, environment and producer. Keep an accepted exception on the affected check with reason, evidence, owner, decision and review date. Reassess after a release or expiry. Report totals by status and list unobserved cases. Keep private paths and source artwork out of public handoffs.

## Probe the actual control

Run the [offline example](../assets/conformance/probe.html) using an existing trusted Playwright installation and matching browsers. Pass its absolute ESM entry path. Use the same exports from [probe.mjs](../scripts/probe.mjs) in the product harness.

```sh
node scripts/probe.mjs "$PLAYWRIGHT_ENTRY" chromium
```

- **Computed bindings.** On a disposable, stable page with transitions disabled, use `binding` with the actual token owner selector, a property, expected computed string, a distinct sentinel, its expected computed result and the effective fallback. It perturbs the property source and restores inline styles. A second existing token may start with exactly the same value. Require that the wrong binding fails. Check theme overrides, inherited aliases, registered defaults, unsupported syntax and fallback branches separately. For example, prove which radius drives a smooth corner and separately test its circular fallback.
- **State.** Use `distinctAtRest` on a stable locator. Supply a real activation and a function that moves the pointer away, blurs and waits for settling. Keep other content fixed. Check semantic value and compare the visible region in both states. For sliders also assert the thumb position at both endpoints and midpoint. Measure focus, disabled behaviour, and contrast independently. A pixel change can be incidental. Keep both images for human review. Verify forced colours on a native host before claiming platform support.
- **Type and geometry.** Use `compareType` on corresponding text locators and `measure` on the actual control. Compare font family after loading, size, weight, tracking, line height, padding, corner shape, bounds and overflow across the guide, app, secondary screens and exports. Scope intentional wordmark and label exceptions. For a shared colour role, check every consumer in each scheme.
- **Content and motion.** Test the real renderer with supported blocks, literal markup, links, list depths, long code and localised text. Use each limit minus one, the limit and one beyond. Check truncation, escaping, fallback, error recovery and keyboard focus. Test animation trigger, interruption, final state and reduced motion separately from decorative motion.

The sample compares a switch at two widths with and without forced colours. It deliberately substitutes an equal-valued token, a wrong fallback, a tracking mismatch and a lost state cue. It exercises plain-text choices below, at and above a sample limit, then recovers. Keep fixture dimensions and limits local to the example. Run on a disposable copy. Never load a script or executable named by an untrusted release.
