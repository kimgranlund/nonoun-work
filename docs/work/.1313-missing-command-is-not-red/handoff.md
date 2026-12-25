---
id: T-1313
issue: 686
title: "sdlc: a command that cannot run does not count as a test that failed first"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-24
branch: lane/T-1313-t1313
worktree: ../nonoun-work.wt/T-1313-t1313
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A `(red)` criterion counts as failing now only when its command ran.

## Context
`steps.red_first` accepts every exit code but 0, and `redck.py` writes `red` for it (`redck.py:212`), so exit 127 (command not found) or 126 (not executable) passes as proof that the test detects the change. T-1048 recorded such a run. `steps.py` already tells a missing command apart for guards (`MISSING_COMMAND_RE`, T-0727). `specgate.py red` and `verify_scope.py` read the same records.

## Acceptance criteria
- [ ] 1. `steps.red_first` refuses a `(red)` span that ends with exit 126 or 127, and the message says that the command could not run and shows its last line of output. `steps.py amend` refuses it in a new `(red)` line the same way (added 2026-12-24, after the first check).
- [ ] 2. `redck.py` records such a run with a result of its own that is not `red`, and every reader of that field (`redck.py`, `verify_scope.py`, `specgate.py`) treats it as no red run. Old records read as before.
- [ ] 3. A test program that ran and failed with another exit code still counts as red. The report says what happens to a script that itself exits 126 or 127.
- [ ] 4. Each rule has a selftest case that fails without it, and the spec file under `docs/specs/sdlc/` that defines a red run says it in one line.
- [ ] 5. `agents/solo.md` and `agents/builder.md` name this case where they say what a refusal means.

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/steps.py`, `plugins/sdlc/scripts/redck.py`, `plugins/sdlc/scripts/specgate.py`, `plugins/sdlc/scripts/verify_scope.py`, `plugins/sdlc/agents/solo*.md`, `plugins/sdlc/agents/builder*.md`, `plugins/sdlc/adapters/codex/agents/sdlc-solo-l*.toml`, `plugins/sdlc/adapters/codex/agents/sdlc-builder-l*.toml`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`, `docs/specs/sdlc/**`

## Outcome

2026-12-25 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: afb43399866c
- Changed: see commits
- Commits: 6f4806c T-1313: sdlc: a command that cannot run does not count as a test that failed first; d2c5730 T-1313: the generated Codex agent files join the claim; 8911282 T-1313: steps.py amend refuses a command that cannot run; 487b576 T-1313: steps.py amend refuses a command that cannot run too; 63afafd T-1313: a test command that cannot run is not a failing test; 7b5a2e6 T-1313: record lane T-1313-t1313
- Check: 1 `steps.red_first` refuses a `(red)` span that ends with exit 126 or 127 with its last line of out...: pass
- Check: 2 `redck.py` records such a run with a result that is not `red`, every reader treats it as no red r...: pass
- Check: 3 a program that ran and failed with another exit code still counts as red, and the report says wha...: pass
- Check: 4 each rule has a selftest case that fails without it, and the spec says it in one line: pass
- Check: 5 `agents/solo.md` and `agents/builder.md` name this case where they say what a refusal means: pass
- Deviation: loosened check approved: Kim Granlund: Approve it (Recommended), 2026-12-25: main's old steps.py cannot run the new redck and specgate tests; the land gate with the new one still decides: gate files: plugins/sdlc/scripts/steps.py: main's own checks refused the change
- Follow-up: decide: plugins/sdlc/scripts/steps.py:1400 ./no-such-command.sh; false was... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/steps.py:1400 a shell syntax error if then fi... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/steps.py:4177 red_at_base drops the refusals... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/redck.py:276 the audit labels a not-run... -> notes.md
- Follow-up: note: docs/work/1313-missing-command-is-not-red/handoff.md in the lane is... -> notes.md
- Follow-up: note: docs/work/1313-missing-command-is-not-red/skips.md is untracked in... -> notes.md
- Follow-up: note: check.sh --changed was not run by this verifier, since no criterion... -> notes.md
