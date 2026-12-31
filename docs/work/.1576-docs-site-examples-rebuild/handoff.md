---
id: T-1576
issue: 1149
title: "design: the two real examples of ui-docs-site can be built again from their kits"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A person who copies the nowind or affine example can trust that the described steps still give the shown page.

## Intent
- Do: Follow the rebuild steps of `examples/README.md` for nowind and affine at the commits named there, and repair what does not work.
- Non-goals: New examples, newer versions of the kits, any change in the kits' own repositories, a check in the gate that needs the network.
- Done when: the criteria below hold.

## Context
The neutral example is rebuilt by the skill's test. The nowind and affine adapters were never run here, because they need a built checkout of a public repository. The versions and commits stand in `plugins/design/skills/ui-docs-site/examples/README.md`.

## Acceptance criteria
- [ ] 1. For each kit the report names the commit, the commands, their exit status and the versions of Node and the browser.
- [ ] 2. The adapter's output equals the committed `record.json`, or the report lists each difference with its cause. The same for the `.html` and `.md` files.
- [ ] 3. `check-page.mjs` runs on both rebuilt pages. Its result is reported, and a check that could not run in the cloud is called not run.
- [ ] 4. A step that is missing or wrong in `examples/README.md` is repaired and tried once more from a new folder.
- [ ] 5. A repaired adapter keeps the page's content. A changed fact in the page is named in the report with its source in the kit.
- [ ] 6. The kits' code runs only in a throwaway folder. Nothing from it is committed beyond the example files.

## Constraints
- Files: `plugins/design/skills/ui-docs-site/examples/**`
- Shared: `plugins/design/changelog.d/**`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1576: Both real examples were rebuilt byte for byte and the guide now gives each step; read in full. The live CDN mode was not tried here either and stays unverified. Commit 2565d529137259d8849ba28d73236e53d5fdda14 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
