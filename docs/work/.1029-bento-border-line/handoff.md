---
id: T-1029
issue: 156
title: "ui-showcase-bento still forbids border against the bevel-on-border rule"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-14
claimed_by: nonoun-author 2026-12-14
branch: lane/T-1029-t1029
worktree: ../nonoun-work.worktrees/T-1029-t1029
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
ui-showcase-bento no longer tells authors to draw lines "never `border`", against ui-materials' bevel-on-border rule (T-1023).

## Context
- Scope: `plugins/design/skills/ui-showcase-bento/`, `plugins/design/AGENTS.md`.
- `plugins/design/skills/ui-showcase-bento/references/authoring.md:20` says "Draw lines as inset rings or shadows, never `border`, because the checker compares every box across modes and materials". T-1023 (issue #135) made ui-materials draw a lit bevel on the border of a part that carries a border width. Found by T-1023's verifier.
- Keep the bento's own invariant (no paint may change a box): a border whose width is the same in every mode and material does not move a box.
- The skill is synced from the MacBook copy: add this change to its 'differs from source' text in its `plugins/design/AGENTS.md` row.

## Acceptance criteria
- `authoring.md` states the box invariant without forbidding `border`: a border of constant width across modes and materials is allowed, and a part's bevel follows ui-materials' rule.
- `grep -n "never \`border\`" plugins/design/skills/ui-showcase-bento/references/authoring.md` prints nothing.
- `cd plugins/design/skills/ui-showcase-bento && node --test` exits 0 and `python3 scripts/check-packaging.py` passes.

## Outcome

2026-12-14 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 59dfd6b897f8
- Changed: see commits
- Commits: 95810f9 T-1029: ui-showcase-bento states the box invariant without forbidding border; 2a2a111 T-1029: record lane T-1029-t1029
- Check: 1 authoring.md states the box invariant without forbidding border; constant-width border allowed; b...: pass
- Check: 2 grep for "never `border`" prints nothing: pass
- Check: 3 node --test exits 0 and check-packaging.py passes: pass
