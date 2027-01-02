---
id: T-1725
issue: 1452
title: "chore: ui-geometry: refresh the reconciled kit measurements"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
Keep the plugin’s comparison records reproducible when Nowind and Affine integrate their spacing changes.

## Intent
- Do: Measure the reconciled package builds, check the results and regenerate the paired examples.
- Non-goals: Publishing packages, changing either kit or replacing archived measurements.
- Done when: A second reader can identify the exact builds used by #1448 and reproduce every displayed measurement.

## Context
#1448 at `7962955e` measured kimgranlund/affine-ui#194 at `540c844a` and kimgranlund/nowind#243 at `d7516d05`. The latter predates reconciliation with kimgranlund/nowind#242. Obtain the combined build from kimgranlund/nowind#244 and the matching Affine build from kimgranlund/affine-ui#195. Use the implementation from #1448. Coordinate the refresh with its maintainer if still open, or make a follow-up PR if merged.

## Constraints
- Files: `plugins/design/skills/ui-geometry/references/linked-candidates.json`, `plugins/design/skills/ui-docs-site/examples/affine/spacing.json`, `plugins/design/skills/ui-docs-site/examples/nowind/spacing.json`, `plugins/design/skills/ui-docs-site/examples/linked/`
- Shared: `changelog.d/` if needed.
Keep the released defaults, historical fixtures and reference expectations intact. Never relabel candidate builds as releases.

## Acceptance criteria
- [ ] Record the source commit, version and measured package digest for Affine tokens, Affine kit and Nowind core. Verify that the combined build includes both Nowind changes.
- [ ] Compare all 19 cases per kit in Chromium, Firefox and WebKit. Investigate differences before refreshing records. Identify skipped coverage, exceptions and regressions explicitly.
- [ ] Refresh the candidate records from verified measurements and regenerate HTML and Markdown. If bytes are unchanged, record the comparison. Send the new head, test results and any remaining differences to nonoun-author in #824 for independent review and integration.

## Verification
From `plugins/design/skills/ui-geometry`, run the fixture command for each engine with the matching package roots and an external Playwright install. Compare the reports before using the verified Chromium report as the candidate record.

```sh
node scripts/kit-fixture.mjs --linked --playwright "$PW" --engine "$ENGINE" --affine "$AFFINE_PACKAGES" --nowind "$NOWIND_CORE" --write "$OUT/$ENGINE.json"
node --test scripts/kit-parity.test.mjs
node ../ui-docs-site/examples/linked/build.mjs --refresh references
node ../ui-docs-site/examples/linked/build.mjs --check
```

Run `python3 scripts/check-packaging.py` from the repository root. Link evidence in this issue.

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1725: The change was read, and the long check of the joined batch is green on the Mac. Commit 9db83087a8f8c720e90ed9d7b2e88bb274c524b9 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
