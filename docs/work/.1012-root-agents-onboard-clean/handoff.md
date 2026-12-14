---
id: T-1012
issue: 128
title: "Root AGENTS.md passes onboard check: managed block and 60-line target"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-13
claimed_by: nonoun-author 2026-12-13
branch: lane/T-1012-t1012
worktree: ../nonoun-work.worktrees/T-1012-t1012
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`python3 plugins/sdlc/scripts/onboard.py check` exits 0 on this repository: the root `AGENTS.md` carries the managed block onboard expects and is at or under its 60-line target, with no rule lost.

## Context
- 2026-12-14: `onboard.py check` exits 1 here with `size AGENTS.md: 116 lines, over the 60-line target; not trimmed` and `unmanaged AGENTS.md`.
- The root `AGENTS.md` holds the repository guidance, the `## Folder routes` block (`sdlc:routes`, generated) and tables that may have an authoritative home elsewhere (`docs/references/`, plugin `AGENTS.md` files). The repo rule is one home per fact: move a section to its owning file and link it, never drop it.
- `CLAUDE.md` imports `AGENTS.md`; plugin guidance and `.claude/agents/nonoun-author.md` link into it by section anchor (for example `AGENTS.md#lanes` in `plugins/sdlc/AGENTS.md` is a different file; check every `AGENTS.md#` link that targets the root).
- Maintainer decision 2026-12-14: file and run this ticket.
- Maintainer decision 2026-12-14 (the one replan, after the first build moved every rule out of the auto-loaded root): the `## Shared invariants` section and the authorization rules stay in the root `AGENTS.md`, which hosts load automatically; the other sections may move. `onboard.py` counts the generated `sdlc:routes` block outside the root size target, so the root stays at or under 60 lines of authored text.

- Scope: `AGENTS.md` (the root entry), `docs/references/maintainer-guide.md`, the files that link into moved sections, and `plugins/sdlc/scripts/onboard.py`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/onboard.py check` exits 0.
- The root `AGENTS.md` still holds the `## Shared invariants` section, including "Publishing and external writes follow the user's authorization".
- An `onboard.py selftest` case: a root entry whose authored text is under the target but whose total with the `sdlc:routes` block is over it gets no `size` finding; a mutated copy that counts the block fails the case (red).
- Every heading and rule removed from the root `AGENTS.md` appears in the file its new line links to; the report lists each move as `<section> -> <path>`.
- Every link into the root `AGENTS.md` from the repository resolves (`python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors), and `python3 scripts/check-packaging.py` passes.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.

## Outcome

2026-12-13 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 5d7acb8c54c8
- Changed: see commits
- Commits: 00abffa T-1012: name the root AGENTS.md in the handoff scope; 45dab2b T-1012: handoff scope names the root AGENTS.md; d602ae7 T-1012: root AGENTS.md passes onboard check; invariants stay loaded; 1ac9194 T-1012: replan per maintainer decision (keep invariants loaded; routes block outside the size target); d396d35 T-1012: record lane T-1012-t1012
- Check: 1 `onboard.py check` exits 0: pass
- Check: 2 Root AGENTS.md still holds `## Shared invariants` with the authorization rule: pass
- Check: 3 `onboard.py selftest` size case (block not counted; mutant red): pass
- Check: 4 Every removed heading and rule appears in the file its new line links to: pass
- Check: 5 Links into root AGENTS.md resolve; docs_check 0 errors; packaging passes: pass
- Check: 6 `check.sh --changed $SDLC_BASE_SHA` exits 0: pass
- Follow-up: note: No builder-.md report exists in the artifacts dir, so the "report... -> notes.md
- Follow-up: note: redck.py deviations printed no process deviation: lines; the... -> notes.md
- Follow-up: note: docs/references/councils.md now says it and the maintainer guide... -> notes.md
