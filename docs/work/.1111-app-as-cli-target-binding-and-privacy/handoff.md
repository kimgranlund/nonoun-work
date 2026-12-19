---
id: T-1111
issue: 302
title: "app-as-cli: transient target binding and recording privacy"
type: feature        # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1111-t1111
worktree: ../nonoun-work.worktrees/T-1111-t1111
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`app-as-cli` binds operations on transient external targets to document identity and revision, and has a recording policy so private data never reaches logs, history or exported scripts (#291, #292).

## Context
- Sources: issues #291 (P1) and #292 (P1).
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Read `plugins/dev-tools/AGENTS.md` before editing. Keep each `SKILL.md` under its size limit by moving sections to `references/`.
- Examples and fixtures are synthetic. Name no real product, person or private project.
- Targets: the stable addressing section of `plugins/dev-tools/skills/app-as-cli/SKILL.md` (or the reference that holds it) for #291, and `references/replay.md` plus the command declaration guidance for #292. Permission ownership stays apart, as #262 says.

## Do
- #291: a session-scoped handle tied to host document, target identity and revision, checked before side effects and before accepting late results; two documents sharing a URL; deletion, navigation, a new node on the same selector and a tab change while pending; an explicit stale-target outcome that leaves unrelated state and undo intact; when the user must resolve again; replay never rebinds a recorded live handle.
- #292: a recording policy beside command declarations (full, allowlisted metadata, field redaction, synthetic fixture, no persistence) applied before durable storage; sentinel values in nested args, a reason, a failed command, a URL and a binary payload; unknown sensitive inputs omitted by default; missing-input steps marked non-replayable; never substitute live clipboard or files; a control that catches a sentinel copied into diagnostic output.

## Acceptance criteria
- SKILL.md routes to both additions, and each names its negative case (a rebound stale handle; a leaked sentinel).
- `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-18 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 045100146557
- Changed: see commits
- Commits: b493f3c T-1111: app-as-cli binds outside-target handles and sets a recording policy before any sink; 7316831 T-1111: record lane T-1111-t1111
- Check: 1 SKILL.md routes to both additions, and each names its negative case: pass
- Check: 2 `python3 scripts/check-packaging.py` and `git diff --check` pass: pass
- Follow-up: note: criterion #1 is prose-structural and #2 is a command gate; the... -> notes.md
- Follow-up: note: plan gate Build 1 extend A4 and replay.md, policy beside the... -> notes.md
- Follow-up: note: plan gate Build 2 handle bound to session, document, target... -> notes.md
- Follow-up: note: plan gate Build 3 policy before any durable write; full, meta... -> notes.md
- Follow-up: note: plan gate Verify try to rebind an expired handle and see unrelated... -> notes.md
- Follow-up: note: plan gate Run python3 scripts/check-packaging.py and git diff... -> notes.md
