---
id: T-1119
issue: 317
title: "ui-kit-inspector: inspection controls leave exports unchanged"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1119-t1119
worktree: ../nonoun-work.worktrees/T-1119-t1119
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`ui-kit-inspector` has an executable check that inspection controls never change exported edits (#310).

## Context
- Source: issue #310 (P1). `scripts/check-jig.mjs` covers a changed value, refused input and a round trip, but not a view-only change leaking into an export.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Examples and fixtures are synthetic. Name no real product, person or private project. A skill in another plugin is named, never linked.
- Read `plugins/design/AGENTS.md` (Checks). A local change to a synced skill is named in its row there ("keep it on the next sync").

## Do
- Add the example: a real edit, a baseline export, then view changes (proof background, zoom, pan, bounds, active tab, window size where supported) and a second export compared on the semantic payload, allowing documented volatile metadata. Confirm the controls changed the view. Rename an item or exclude a part and check the change survives export and import.
- Show the check failing when a proof background becomes a document fill and when a view change discards an edit. Keep host export conventions; require no new import feature.

## Acceptance criteria
- Both negative cases fail and the clean case passes, from a command in the result (`check-jig.mjs` or a new check listed in `scripts/check-design-browser.sh` or `check-design.sh`).
- SKILL.md's maintaining section links the example.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
