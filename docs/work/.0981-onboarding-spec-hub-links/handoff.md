---
id: T-0981
title: "The repo-onboarding spec says how a hub links a child home that has a README"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0981-t0981
worktree: ../nonoun-work.worktrees/T-0981-t0981
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The repo-onboarding spec says how a hub links a child home that has a README.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - Make `docs/specs/repo-onboarding/design.md:84` match `onboard.py:810` and `docs/references/layered-context-pattern.md:55`: a home with a README is linked to that README, so its `CONTEXT.md` is reached through it. If the code should also link the CONTEXT.md, say so in the report as a follow-up instead of changing code.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0920, filed by the maintainer on 2026-12-10. The note, verbatim (paths updated from `plugins/sdlc-lite/`; line numbers may have drifted):
  > `plugins/sdlc/scripts/onboard.py:810` in a declared repo `docs/CONTEXT.md` links a home that has a `README.md` to that README (observed `- [guides/](guides/README.md)`), so `docs/guides/CONTEXT.md` has no link from the top hub. `docs/references/layered-context-pattern.md:55` now states this, but `docs/specs/repo-onboarding/design.md:84` still lists "each hub's Contents linking its children" as a way in. Raised at attempt 1; T-0921 does not cover it.
- Related closed ticket: T-0920. Read its Outcome before changing the code it touched. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The changed lines agree with the code or file they describe (quote both in the report).
- `python3 scripts/check-packaging.py` exits 0 and `python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors; `git diff --check` is clean.

## Constraints
- Docs only. No em dashes.

## Outcome

2026-12-10 · lane: full L1 · verdict: closed by reason (already fixed by T-0929 (a3009bba): a declared docs/CONTEXT.md links each home's CONTEXT.md even beside a README (onboard.py:823-826), so the spec line is accurate) · verifier: none · base: none
- Changed: see commits
- Commits: none
