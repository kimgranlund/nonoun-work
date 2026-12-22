---
id: T-1292
issue: 665
title: "design: ui-content split by job, with checks for wording"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1289]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: claude:6fe23eb7 2026-12-22
branch: lane/T-1292-ui-content
worktree: ../nonoun-work.wt/T-1292-ui-content
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`ui-content` loads only what one job needs: printing a value, writing a label or writing instructions. Its checks catch the wording faults it warns about.

## Context
From #657, which holds the measurements: four of five planted wording faults pass today, the case rule contradicts the examples, Boundaries is out of date since #655, `parseDraft` takes one symmetric limit, and `formatSigned(50)` prints a plus sign for a plain quantity. The review of #655 added two: the `ui-content` row of `plugins/design/AGENTS.md` does not list `task-language.md` among the differences to keep on the next sync, and a heading in `task-language.md` holds an em dash.

The voice manifest that point 7 of #657 reads does not exist yet; T-1293 defines it. Here, state the order of precedence and that the skill's defaults hold without a manifest.

## Acceptance criteria
- [ ] 1. `SKILL.md` is a short router to `values.md`, `labels.md` and `instructions.md`; every rule of today's `SKILL.md` and `task-language.md` has one home, and the report lists any rule dropped with its reason.
- [ ] 2. Sentence case holds in every rule and example, and Boundaries says what the skill now covers.
- [ ] 3. The checks cover links in every file, `formatTime`, vague labels, "Please", "Click", a trailing full stop on a label, and plain words in instructions. Each has a negative control, and the five faults planted in #657 are all caught.
- [ ] 4. The number helpers take `min`, `max` and `step`, and a plain quantity and a signed change are separate. A 0 to 100 field refuses -5. Existing callers and examples still pass.
- [ ] 5. Empty and loading states, plurals, compact numbers and text that grows in translation each have a rule and an example.
- [ ] 6. A quick edit takes three questions; the five-row rubric stays for a full review.
- [ ] 7. The skill has no link into a peer, its line is gone from the list of known failures, and its check gives the same result alone.

## Constraints
- Files: `plugins/design/skills/ui-content/**`
- Shared: `scripts/skill-independence.json`, `plugins/design/AGENTS.md`, `plugins/design/changelog.d/**`

base: 38b943014a97bc0d02c2afa1b5e004c2255ecc8f

## Outcome

2026-12-22 · lane: full L2 · verdict: closed by reason (built in another session on lane/T-1292-ui-content; its independent verifier (L2, Sonnet) passed at 9120f27 after one failed round; the factory reviewed the last commit and reran the skill check, the independence check, packaging and the design gate on the merged code) · verifier: none · base: none
- Changed: see commits
- Commits: none
