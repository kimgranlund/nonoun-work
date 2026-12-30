---
id: T-1543
issue: 1087
title: "sdlc: a rule that is only missing in the report is a note, not a failed check"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A checker no longer fails a change that is right and tested, only because the report leaves out one of its rules.

## Intent
- Do: change one sentence of the rule for rule proofs, for the checker, and what repeats it.
- Non-goals: a rule without a case, which still fails; fewer proofs from the builder; another limit.
- Done when: the criteria below hold.

## Context
Decided by the maintainer on 2026-12-30: "Yes, a note (Recommended)". Measured in `docs/reports/2026-12-30-checks-per-ticket.md`: this was the only fault in 5 of 38 failed first checks since 1.0.84. Today `plugins/sdlc/agents/verifier.md` says: "A missing rule, or one whose case stays green, is a `fail` that names it."

## Acceptance criteria
- [ ] 1. The checker passes when a rule is missing in the list and it has itself removed the rule and seen a case fail. It writes the missing line, with the case and its red output, under `## Notes`.
- [ ] 2. A rule without a case that fails, a case that stays green, and a rule that the checker did not try itself are still a `fail`.
- [ ] 3. Every other text that states the old rule says the same: the agents, the guides and the internals. The report lists where you looked.
- [ ] 4. Two short example reports in the pull request, one for each side of the line, each read by a fresh agent with only the new text. Both come to the right verdict.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/agents/verifier*.md`, the guides under `plugins/sdlc/skills/**` and `plugins/sdlc/references/**` that repeat the rule, `docs/references/sdlc-internals.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1543: Read in full. In batch 3 the long check (46 jobs) and the design check passed on the joined commit. It loosens one check, with the maintainer's own yes: kim: "Yes, a note (Recommended)". Commit 6b6fe6c4e577d9ec6e195dfa2143899399c60a48 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
