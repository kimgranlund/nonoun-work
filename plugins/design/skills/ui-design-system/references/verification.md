# Evidence and verification

Start with a consequential mismatch a real person might encounter. Work from source → runtime → guide → published output. Record the exact revision, host, input, viewport, mode, expected result, observation and limitations at each step.

## Checks

- **Routing** — From a clean session, locate a rule and its consumers, e.g. the button rule for a public website, or the pressed state on a plugin host. Check whether aliases lead to the same record. A label collision should return choices or request context.
- **Inventory** — Compare components found in exports, code and screens with documented IDs. Compare declared and consumed tokens in each supported context, including fallbacks and local overrides. Report unknown sources, unused or missing records and invalid primitive values. Use an allowlist for intentional literals. Flag ownership and rights conflicts.
- **Examples** — Import product implementations where possible. Identify host adapters, simulations and static proofs. Compare identical source data and editing state, at the same viewport and scale, and [prove it is the same control](conformance.md#compare-the-same-control) first. A screenshot alone cannot prove keyboard or command behaviour.
- **State** — Compare live and reference computed styles and bounds for relevant combinations. Test disabled keyboard changes, stale fields, release outside, pending requests, interrupted transitions, permission loss, accessible names and status announcements. Check that actions are reachable, prerequisites hold and recovery works.
- **Surfaces** — Check representative widths and breakpoint neighbours, focus and zoom, pointer, touch and keyboard, reduced motion, forced colours, dark and light mode and long or RTL content. Prioritise combinations that stress real dependencies. Record actual browser and device coverage. Separate simulated and real assistive technology results.
- **Publication** — Validate deep links, examples, actual downloads, printed sheets, assets, licensing, version compatibility and package entry points. Compare exported and served artifacts with the intended build. Check that public claims match the public channel and that private paths, secrets and unsupported controls are absent.
- **Failure injection** — In a disposable fixture break a token ID, point an example at a missing file, duplicate a synonym, omit a prerequisite or label a simulation shipped. Verify a specific failure. Restore or discard the fixture. Run behavioural checks on the original.

Use [the conformance workflow](conformance.md) to generate a matrix, verify actual bindings and record gaps and exceptions against the specific release.

## Check the guide in a browser

The generator and `node --test` read files. They pass for an example that ignores its fragment. With a trusted Playwright installation and its browser, run this from the skill directory:

```sh
node scripts/guide-probe.mjs "$PLAYWRIGHT_ENTRY" chromium
```

[guide-probe.mjs](../scripts/guide-probe.mjs) builds the guide with the shared-label fixture, then checks search, the index with scripts off, keyboard access to both Undo buttons, result announcements, and state links through a clean load, a reload, Back, Forward and an obsolete ID. Each rule also runs on copies with one part broken and must fail there. `webkit` and `firefox` are the other engines. For a product guide, write the same rules against its own states.

## Report

For each issue list severity, scope, intended authority, observed evidence, reproduction, accountable source and smallest fix, then the regression test. Separate proven drift, allowed exceptions, proposals and unverified cases. Report how many cases were exercised out of those applicable. Give shared scale checks, matched comparisons and behaviour checks [separate lines](conformance.md#say-what-was-measured), and write "unverified" when the product could not run. Never claim release parity from an isolated pass, equal values on a shared scale, a locally merged tree or a screenshot.

## Two worked lessons

- **An instrument's controls** — A disabled slider still accepted keyboard edits. A frozen range showed a value of 48/64 with a half-filled track. Compare the rendered fraction to the value and exercise the actual control. The 28 px control size and physical finish belong to that product.
- **A capture tool's importer** — A simulated importer exposed a repair action without an eligible selection. Model the prerequisites and test both paths in context. Keep source, submitted and public capabilities separate. The project's particular corners, icon family and host palette belong to that project.
