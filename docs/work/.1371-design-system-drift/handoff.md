---
id: T-1371
issue: 751
title: "design: ui-design-system compares what the guide and the product show"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1371-t1371
worktree: .worktrees/T-1371-t1371
---

## Goal
Ui-design-system compares what the guide and the product show.

## Intent
- Do: one command that compares named controls in a guide and in a running product, state by state, and lists copies in the guide.
- Non-goals: pressing controls (the next ticket); a list of parts from outside; changing the guide or the product.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/skill-improvements.md`, accepted on 2026-12-27. Source: #738. `scripts/probe.mjs` already has `matched`, `measure` and `compareType` as functions that an agent calls, and `references/conformance.md` says how. What is missing is a command that a project can run from its own list. Projects reported faults such as: the guide says accent blue and the product paints the text colour; hover and pressed look the same in dark mode; a parent changes and squeezes the control only near a breakpoint.

## Acceptance criteria
- [ ] 1. A project file names controls: the address and selector in the guide, the same in the product, the states and the themes. With no file, the command starts from a list of up to five pairs given on the command line. It reads an existing list of the project through a small mapping, not by asking for a new one.
- [ ] 2. For each pair and state it compares the rendered values (paint, type, size, content) and prints one line per difference with both values. Equal names with a different result are a difference.
- [ ] 3. A state or pair that could not be opened is printed as "not opened" and the command does not exit 0.
- [ ] 4. An accepted difference needs a reason and covers one property in one state. It stays visible in the output, does not hide another state, and is reported when it no longer applies.
- [ ] 5. A second part lists texts, values and formulas that stand both in the guide and in the product and could be loaded. A copy marked as a record of an older state is left out with its reason.
- [ ] 6. Offline fixture with a guide and a product. Tests plant each of the three faults from Context, one wrong exception and one unopened state, and each is red alone. The unchanged fixture is green.
- [ ] 7. The page of the skill that a project reads first says when to use the command and what it cannot see.

## Constraints
- The skill works beside what a project already has: it reads the project's own list or check where there is one, and it says what it did not look at.
- No new dependency: Playwright comes from the project, as in `probe.mjs`.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-design-system/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`, `scripts/check-design-browser.sh`, `scripts/test-design-browser.sh` (added by the maintainer session: the browser suite runs `drift-probe.mjs` in three engines)

## Outcome

2026-12-28 · lane: solo L3 · verdict: pass · verifier: verifier-L2 (sonnet) · base: 2cbcb61a95f1
- Changed: see commits
- Commits: c7ca448 T-1371: the browser suite is named where its checks are listed; d75a2f0 T-1371: ui-design-system compares a guide with a running product
- Check: 1 A project file names controls; with no file, up to five pairs; an existing list is read through a...: pass
- Check: 2 Rendered values are compared per pair and state, one line per difference with both values: pass
- Check: 3 A state or pair that did not open is printed as "not opened" and the exit is not 0: pass
- Check: 4 An accepted difference needs a reason, covers one property in one state, stays visible, and is re...: pass
- Check: 5 Copies are listed; a record of an older state is left out with its reason: pass
- Check: 6 Offline fixture; each planted fault, one wrong exception and one unopened state is red alone; unc...: pass
- Check: 7 The page a project reads first says when to use the command and what it cannot see: pass
- Follow-up: note: plugins/design/skills/ui-design-system/references/drift.md:95... -> notes.md
- Follow-up: note: docs/work/1371-design-system-drift/skips.md:10 records an approved... -> notes.md
