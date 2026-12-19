---
id: T-1120
issue: 318
title: "ui-kit-inspector: token documentation inventory check"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1119]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-18
claimed_by: nonoun-author 2026-12-18
branch: lane/T-1120-t1120
worktree: ../nonoun-work.worktrees/T-1120-t1120
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
`ui-kit-inspector` has a reusable inventory check that compares rendered token documentation with declarations and component usage, catching a missing or duplicated token even when counts match (#311).

## Context
- Source: issue #311 (P1). Runs after T-1119, which edits the same skill.
- The source issue is a spec the maintainer wrote: read it in full with `gh issue view <n>`. Its acceptance checks state the intent; the criteria below are what this ticket must show.
- Examples and fixtures are synthetic. Name no real product, person or private project. A skill in another plugin is named, never linked.
- Read `plugins/design/AGENTS.md` (Checks). A local change to a synced skill is named in its row there ("keep it on the next sync").
- Link the guidance from `ui-geometry` and `ui-colors` where it fits.

## Do
- Define the inventory scope (palette steps, aliases, mode overrides, explicit exclusions). Compare unique declared names with rendered canonical entries keeping duplicate rows; resolve values in the mounted theme; check a copy action returns the advertised CSS variable; flag a component that bypasses a required semantic token.
- Fixtures: a missing token and a duplicate with an unchanged total, a removed token, a token in the wrong group, a wrong derived value, and a valid neighbouring example with a legitimate theme override that must pass.

## Acceptance criteria
- Each defect fixture fails and the valid neighbour passes, from a command in the result.
- SKILL.md links the check, and `ui-geometry` or `ui-colors` links it.
- `bash scripts/check-design.sh --changed $SDLC_BASE_SHA` passes.
- `python3 scripts/check-packaging.py` and `git diff --check` pass.
