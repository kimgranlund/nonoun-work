---
id: T-1172
issue: 372
title: "design: ship-digest skill renders the digest page"
type: feature        # feature | bug | chore | spike | idea
status: claimed       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1169, T-1170]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1172-t1172
worktree: ../nonoun-work.worktrees/T-1172-t1172
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A design skill, `ship-digest`, renders the version 1 digest page with a per-learning form from the digest JSON, using the shared page kit.

## Context
Wave 2 of the ship digest plan (`docs/planning/ship-digest.md`, "Decisions" for the section order and rules; "The shared page kit" for the form). Input is the committed 2026-12-19 sample JSON; the skill never reads `.sdlc/`. The per-learning form records "Ticket it" or "Not needed" plus a note and copies JSON; filing stays with `fleet-retro` and `review-traces`. The design study's hand-built page (releases 1.0.59 to 1.0.64) is the visual reference.

## Acceptance criteria
- [ ] `ship-digest` builds a self-contained page from the sample JSON with the seven sections in the version 1 order.
- [ ] Its check passes on the sample: no script errors in light and dark, no sideways overflow at 390 px, every link on the page present in the JSON, and every state readable without colour.
- [ ] `references/digest.schema.json` in the skill is the schema home and the sample validates against it; a generated copy sits at `plugins/sdlc/scripts/fixtures/digest.schema.json`, and a check fails when the copy differs, with a negative control. (Replan 2026-12-19: `digest.py selftest` reading the copy moved to T-1173, since this ticket could not edit `digest.py` while T-1171 did.)
- [ ] The per-learning form round-trips through the page kit's draft store and copy, shown by the check.
- [ ] A page with no learnings and a page with one release render with the plan's collapsed-section defaults.
