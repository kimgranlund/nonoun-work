---
id: T-1726
issue: 1453
title: "chore: design: verify linked spacing after deployment"
type: chore           # feature | bug | chore | spike | idea
status: proposed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1725]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
Verify the linked spacing system against what designers and engineers can actually use after deployment.

## Intent
- Do: Compare the live examples and exact delivered kit builds with the measurements reviewed in #1452.
- Non-goals: Releasing packages, changing the reference values to fit a regression, or repeating implementation work from #1448.
- Done when: A report on this issue links the tested versions and live pages, shows the results for each engine and identifies all exceptions.

## Context
Follow #1452 and the delivery records in kimgranlund/nowind#244 and kimgranlund/affine-ui#195. Start after the applicable deployments. If a package is only available as a candidate, mark the release check pending and name the missing artifact. A deployed Docs site and a published package can have different versions.

## Constraints
- Files: No repository edits expected. Record results in this issue.
- Shared: None.
Keep current defaults, linked opt-in and historical examples distinguishable. Do not publish private build paths, credentials or local logs.

## Acceptance criteria
- [ ] Record the live URLs, deployment commits, versions, package digests and browsers. Compare each with the approved candidate. Explain any version or digest difference.
- [ ] Test the 13 reference cases across 20 roles and all 19 rendered cases per kit in Chromium, Firefox and WebKit. Report missing mappings, known differences, new failures and skips separately. Verify that the intentional doubled-gap test still fails as expected.
- [ ] On the deployed pages compare unlinked, linked and taller linked controls. At 16px text with standard layout and default linked padding, a change from 32px to 40px takes inner padding and part gap from 8px to 10px while the control gap stays 8px. Verify layout-only changes, thirds at exposed text ends, both icon directions, square icon actions, direct and wrapped labels, local overrides and reset in LTR and RTL.
- [ ] Post a result matrix and link any regression to its owning repository. Recheck fixes before marking a failing case passed. Pass verified values and exceptions to #1454.

## Verification
Run `node --test scripts/linked.test.mjs scripts/kit-parity.test.mjs` from `plugins/design/skills/ui-geometry`. Repeat the three browser commands in #1452 with the delivered packages. Use the linked profile for the linked matrix and measure unlinked defaults separately. Compare live controls at widths 375, 768 and 1280px and record actual versus expected CSS pixels.
