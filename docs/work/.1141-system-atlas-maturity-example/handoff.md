---
id: T-1141
issue: 341
title: "system-atlas: capability-maturity example follows its diagram rules"
type: chore           # feature | bug | chore | spike | idea
status: done       # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-19
claimed_by: nonoun-author 2026-12-19
branch: lane/T-1141-t1141
worktree: ../nonoun-work.worktrees/T-1141-t1141
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
The capability-maturity example in `system-atlas` follows the skill's own diagram rules and cites only evidence its inventory lists.

## Context
- From the T-1104 verifier (`docs/work/NOTES.md`, follow-ups on `plugins/context/skills/system-atlas/references/capability-maturity.md`).
- Lines 79-87: the example mermaid diagram breaks `references/mermaid-rules.md`. Rule 5 says a dashed edge means dispatch, but dashed edges carry maturity (C4, C5, C6). Rule 2 wants a verb on every edge, but `U --> C1`, `U --> C3` and `U -.-> C4` are unlabeled and `"removed in 2.0"` is not an action. The tags already carry the state.
- Lines 99-105: the removed-evidence "after" row cites `test/save.test.js`, which the inventory above never lists.
- outcome metric: rule 2 and rule 5 violations in the example, before: 4 unlabeled or non-verb edges and 3 dashed maturity edges.

## Acceptance criteria
- Every edge in the example diagram is solid unless it is a dispatch, and carries a verb label (for example `"saves"`, `"exports"`, `"tries"`); maturity stays in the node tags.
- The "after" row cites only evidence listed in the example's inventory, or the inventory lists `test/save.test.js` as the new evidence.
- The skill's renderer or diagram checks, if any exist under `plugins/context/skills/system-atlas/`, pass; `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Outcome

2026-12-19 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 74ed3a0211d1
- Changed: see commits
- Commits: 9e2391f T-1141: capability-maturity example follows its diagram rules; 11185ff T-1141: record lane T-1141-t1141
- Check: 1 Every edge in the example diagram is solid unless dispatch, with a verb label; maturity stays in ...: pass
- Check: 2 The "after" row cites only evidence the inventory lists: pass
- Check: 3 Skill renderer checks, check-packaging.py and git diff --check pass: pass
- Follow-up: note: capability-maturity.md:79-87 the diagram half of this ticket was... -> notes.md
