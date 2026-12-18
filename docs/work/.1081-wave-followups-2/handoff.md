---
id: T-1081
issue: 232
title: "Resolve the wave D and E decide follow-ups"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1081-t1081
worktree: ../nonoun-work.worktrees/T-1081-t1081
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Resolve the six `- decide:` follow-ups that T-1062, T-1069 and T-1073 added to `docs/work/NOTES.md`, so the roadmap lists no open follow-ups from this wave.

## Context
- The lines: NOTES.md `make-brand-stack` backticks (T-1069), `onboard.py` remove selftest fixture claim and a doubled blank line (T-1062), and three from T-1073: `plugins/brand-design/AGENTS.md` "Differs from source" misses the user-only change, visible maker skills cite skills that are now hidden, and a measured-baseline note.
- The two brand-design lines are real: the AGENTS.md Rules say to record every local change under "Differs from source", and a hidden skill cannot be loaded by the model's Skill tool (Claude Code docs), only by `/name` or a file read. A visible skill that tells the model to use a hidden one must point to its file path instead.
- brand-design and rsi never name each other. Do not change any skill description front matter: wave D trimmed them to budget.
- Append `-> T-1081 (fixed: <file:line>)`, `-> T-1081 (decided: <reason>)` or `-> T-1081 (kept: <reason>)` to each of the six lines.
- outcome metric: open follow-ups from this wave on the roadmap, before: 6.

## Acceptance criteria
- `grep -c -- '-> T-1081' docs/work/NOTES.md` prints 6.
- `plugins/brand-design/AGENTS.md` "Differs from source" names the T-1073 user-only change: `grep -n 'T-1073' plugins/brand-design/AGENTS.md` prints a line.
- No visible brand-design skill body tells the model to invoke a hidden brand-design skill through the Skill tool; each such reference gives the hidden skill's file path. The report lists every reference checked.
- `python3 scripts/check-packaging.py` prints `PASS`, the brand-design selftests named in `plugins/brand-design/AGENTS.md` exit 0, `python3 plugins/sdlc/scripts/onboard.py selftest` exits 0 if `onboard.py` changed, and `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors after `tickets.py --root .sdlc roadmap`.

## Outcome

2026-12-17 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 6db713d495af
- Changed: see commits
- Commits: 9ffd44e T-1081: resolve the wave D and E decide follow-ups; 44bce42 T-1081: record lane T-1081-t1081
- Check: 1 NOTES.md has six `-> T-1081` lines: pass
- Check: 2 brand-design AGENTS.md "Differs from source" names the T-1073 change: pass
- Check: 3 No visible brand-design skill body sends the model through the Skill tool to a hidden skill: pass
- Check: 4 Gates: pass
- Follow-up: note: red-checkpoint deviation check printed no process deviation: lines... -> notes.md
- Follow-up: note: docs/work/NOTES.md is 688 lines D-11 soft-limit warning, which... -> notes.md
