---
id: T-1012
issue: 128
title: "Root AGENTS.md passes onboard check: managed block and 60-line target"
type: chore           # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Acceptance criteria
- `python3 plugins/sdlc/scripts/onboard.py check` exits 0.
- Every heading and rule removed from the root `AGENTS.md` appears in the file its new line links to; the report lists each move as `<section> -> <path>`.
- Every link into the root `AGENTS.md` from the repository resolves (`python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors), and `python3 scripts/check-packaging.py` passes.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0.
