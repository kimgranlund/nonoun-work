---
id: T-1082
issue: 233
title: "sdlc:agent stops loading on ordinary coding requests"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1082-t1082
worktree: ../nonoun-work.worktrees/T-1082-t1082
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
`sdlc:agent` stops loading on an ordinary coding request. The clean-arm probe rerun after wave D found one false fire: `neg.17` "Implement binary search in TypeScript." routed to `sdlc:agent` (`.sdlc/runtime/tasks/context-review-2026-12-18/probes.jsonl`, git-ignored). The run before the trim had 0 of 30.

## Context
- T-1072 shortened the description to "Launch an SDLC agent by name (solo, scout, researcher, architect, archaeologist, ui-designer) on instructions. NOT for creating agents." The old text said what each agent does; the new one reads as "run an agent on instructions", which an implement request matches.
- Rerun result on main (2026-12-18, clean arm, 267 probes, 13.11 USD): positive 150 of 158 hit, near miss 70 of 79, negative 25 of 30 clean, 4 host skills, 1 false fire.
- Keep the sdlc listing at or under 5,000 characters (`scripts/context_review.py inventory`, today 4,840) and keep the NOT clause.

## Do
- Rewrite only the `description` of `plugins/sdlc/skills/agent/SKILL.md` so it applies only when the user names one of those agents, and add ordinary coding requests to its NOT clause.

## Acceptance criteria
- The description names the user naming an agent as its trigger and excludes ordinary coding or implementation requests: `grep -n '^description:' plugins/sdlc/skills/agent/SKILL.md` shows both.
- The inventory sum for `sdlc` skills with `model_invocable` true stays at most 5000.
- `python3 scripts/check-packaging.py` prints `PASS`, and `python3 scripts/context_review.py selftest` and `python3 plugins/sdlc/scripts/check.py` exit 0.
- outcome metric: clean-arm negative false fires, before: 1 of 30 (the factory reruns the negative set after landing).

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 59cd5fa561cc
- Changed: see commits
- Commits: 879d7f9 T-1082: sdlc:agent stops loading on ordinary coding requests; ec18578 T-1082: record lane T-1082-t1082
- Check: 1 description names the user naming an agent as trigger and excludes ordinary coding: pass
- Check: 2 sdlc model-invocable skill description sum at most 5000: pass
- Check: 3 packaging, selftest, check.py: pass
- Check: 4 outcome metric (clean-arm false fires): pass
- Follow-up: note: redck.py deviations printed no process deviation lines. -> notes.md
