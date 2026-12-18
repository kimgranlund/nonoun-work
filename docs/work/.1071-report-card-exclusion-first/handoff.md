---
id: T-1071
issue: 222
title: "skill-report-card shows its exclusion in the cut listing"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1071-t1071
worktree: ../nonoun-work.worktrees/T-1071-t1071
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Move `dev-tools:skill-report-card`'s exclusion ("not to grade a skill from its instructions alone") into the first 120 characters of its description, where the cut listing shows it. Context review finding `dev-tools` A2 (`docs/reports/2026-12-17-context-review.md`, Findings table, [V]).

## Context
- Probe `dev-tools.skill-report-card.n1` ("Read this SKILL.md and grade it") fired the skill, which its description excludes in the part the listing cuts (`listing-shown.json`).
- Rewrite only the description front matter; keep its meaning. Under 1,024 characters.
- Files: `plugins/dev-tools/skills/skill-report-card/SKILL.md`.
- outcome metric: probe `dev-tools.skill-report-card.n1` route, before: `skill-report-card` (wrong).

## Acceptance criteria
- The description's first 120 characters contain "not" and "instructions alone" or an equivalent exclusion naming grading from the text alone.
- `python3 scripts/check-packaging.py` prints `PASS`.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: c5c9855377c4
- Changed: see commits
- Commits: 524219e T-1071: skill-report-card shows its exclusion in the cut listing; b1a1d65 T-1071: record lane T-1071-t1071
- Check: 1 The description's first 120 characters contain "not" and "instructions alone" or an equivalent ex...: pass
- Check: 2 `python3 scripts/check-packaging.py` prints `PASS`: pass
