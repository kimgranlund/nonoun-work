---
id: T-1285
issue: 654
title: "brand-design: say when the Codex Chair logged a warning, apart from the verified result"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P3         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1285-t1285
worktree: ../nonoun-work.wt/T-1285-t1285
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A Codex council run whose Chair wrote to stderr says so in one line, apart from the verified result, so an intermittent warning is seen when it happens again.

## Context
From #646: one real run on macOS (codex-cli 0.164.0) printed `WARN codex_sandboxing::violation: recorded sandbox violation: resource=filesystem backend=seatbelt reason=operation_not_permitted path=unknown` while all 19 Chair commands and all 27 replies were good. `run` in `plugins/brand-design/scripts/council_codex.py` already writes the Chair's stderr to `<attempt>.err` in the private results folder, but nothing mentions that file, so a person has to know to open it. The cause is unknown, and finding it needs a paid run, which is not part of this ticket.

## Repro
1. With the stand-in Codex program of the plugin's own test, let the Chair print that line to stderr and finish well.
2. The output is the same as for a run with no stderr.

## Expected
`Verified slots ...` stays as it is. Then one line gives the number of stderr lines and the file, for example `Chair stderr: 1 line (1 sandbox violation), see <attempt>.err; it does not change the result`.

## Acceptance criteria
- [ ] 1. A good run with Chair stderr exits 0, prints the same verified line, and prints one more line with the count of lines, how many are sandbox violations, and the file's name. It never prints the stderr text itself, a prompt or a path outside the results folder. Removing the new code fails the case.
- [ ] 2. A good run with empty stderr prints no such line. A failed Chair run also names the file when it has text, and still fails with its own reason.
- [ ] 3. The sandbox flags the runner passes to Codex are unchanged. The Codex guidance that describes the results folder says what the line means and what to do when it recurs: keep the restrictions, reproduce with a synthetic packet, upload no prompts, paths or logs.
- [ ] 4. The council's own selftest, `python3 scripts/check-packaging.py` and `git diff --check` pass.

## Constraints
- The stand-in program only: no live or paid Codex run, and no change to `~/.codex`.
- Files: `plugins/brand-design/**`

## Outcome

2026-12-22 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 5f09128a7164
- Changed: see commits
- Commits: 27fe02c T-1285: name the Chair's stderr apart from the verified result; 49f8554 T-1285: record lane T-1285-t1285
- Check: 1 good run with Chair stderr adds one line and never the text: pass
- Check: 2 empty stderr is silent, a failed run names the file and keeps its reason: pass
- Check: 3 sandbox flags unchanged, guidance explains the line: pass
- Check: 4 selftest, packaging and whitespace checks: pass
- Follow-up: note: plugins/brand-design/scripts/council_codex.py:514 the violation... -> notes.md
- Follow-up: note: the block-stray-worktree hook refused the throwaway worktree prefix... -> notes.md
