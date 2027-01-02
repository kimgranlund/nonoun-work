---
id: T-1727
issue: 1454
title: "chore: ui-docs-site: update the interactive Sizing in steps guide"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1726]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-01
---

## Goal
Give designers and front-end engineers one shareable “Sizing in steps” page showing how the shipped Affine and Nowind controls behave.

## Intent
- Do: Update the interactive guide and its printable reference using the verified measurements from #1453.
- Non-goals: Changing kit defaults, inventing new tokens or treating an unreleased profile as generally available.
- Done when: A designer can predict the effect of changing height or spacing and an engineer can reproduce the example in either kit.

## Context
Start with the linked example from #1448 and the records refreshed in #1452. The original standalone design is called `sizing-in-steps.html`. The checked-in example and measurements should be sufficient to rebuild the page without a private file. Cite each kit version and distinguish published defaults, opt-in settings, and any design-only proposals.

## Constraints
- Files: `plugins/design/skills/ui-docs-site/examples/linked/` and the relevant guide links.
- Shared: `changelog.d/` if needed.
Generate examples from the verified records. Keep the plain-language view useful without showing CSS.

## Acceptance criteria
- [ ] Show Affine and Nowind defaults beside linked controls at the same text size. Explain what changes with type, control height, and layout density. At 16px text one text step is 4px. One control unit is height divided by eight. Raising height from 32px to 40px takes default side padding and part gap from 8px to 10px while the standard control gap stays 8px.
- [ ] Include a 14px label with 1.25 line height (17.5px), 14/17.5/21px icons and a 28px control including its 1px border. Identify the exact measurement edges and preserve fractional values.
- [ ] Show text alone, leading and trailing icons, both icons, a square icon action, and a field with multiple parts. Use neutral start, main and end regions. Hide a part without leaving an extra gap. In adaptive mode apply thirds only at exposed text ends, using (height + clamped radius) / 3. A 32px square gives 10.67px and a pill gives 16px.
- [ ] Let readers vary padding, part gap and control gap separately, change height, try a scoped Jig override, then reset. Show actual CSS names and copyable examples on demand. Mark kit-specific behavior and any exceptions reported in #1453.
- [ ] Link the interactive HTML, companion Markdown and printable output. Regenerate any distributed PDF. Check working links, keyboard and focus, accessible icon names, chart and text contrast in light and dark themes, and no clipping at 320px and 960px.

## Verification
From `plugins/design/skills/ui-docs-site`, run `node examples/linked/build.mjs --check` and `node examples/linked/browser.mjs` with PLAYWRIGHT_FROM pointing to a project with Playwright installed. Compare the rendered and printed measurements with #1453. Attach the guide link, versions and test results here.

## Outcome

2027-01-02 · lane: full L3 · verdict: closed by reason (T-1727: All six points of the review are met. Commit e82e1d68e1c1ed47375d001a46f76a7ca5fc2cd2 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
