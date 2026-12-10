---
id: T-0984
title: "corpus_upgrade.py recovers from a failed removal instead of leaving a half-upgraded corpus"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
corpus_upgrade.py recovers from a failed removal instead of leaving a half-upgraded corpus.

## Intent
- Do:
  - First confirm the note below still holds on current main; if it does not, report `already-fixed` with the command that showed it.
  - Catch an `os.remove` failure in the removal phase: report which originals were removed and which remain, leave the corpus in a state a re-run can finish (the re-run completes the removal and the manifest update instead of refusing on files it wrote itself), and exit non-zero. A selftest case injects the failure through the module's `_remove` seam.
- Non-goals: no other behaviour change; no changelog; no version bump.
- Done when: the criteria pass.

## Context
- From `docs/work/NOTES.md` under T-0937, filed by the maintainer on 2026-12-10. The note, verbatim:
  > plugins/brand-design/scripts/corpus_upgrade.py:228 an `os.remove` failure in the removal phase is not caught. The run ends in a traceback with some originals removed and the manifest still on the old layout, and a re-run refuses (`the upgrade would write 09-review/audit-q2.md, which already exists or is planned twice`), so recovery is by hand. No bytes are lost, and no shipped step moves files yet.
- Code: `plugins/brand-design/scripts/corpus_upgrade.py`. Related closed ticket: T-0937; read its Outcome first. Plugin rules and checks: the owning plugin's `AGENTS.md`.

## Acceptance criteria
- The brand-design selftest that covers `corpus_upgrade.py` passes (name the command from `plugins/brand-design/AGENTS.md`), and the new case fails on the unchanged code (show the run).
- `python3 scripts/check-packaging.py` exits 0; `git diff --check` is clean.

## Constraints
- The failing test lands with the fix. No em dashes.

## Outcome

2026-12-10 · lane: full L1 · verdict: closed by reason (already fixed by T-0940 (734b3ae7): corpus_upgrade.py catches a failed removal, keeps the old manifest layout, and a rerun resumes; selftest covers it with a negative control) · verifier: none · base: none
- Changed: see commits
- Commits: none
