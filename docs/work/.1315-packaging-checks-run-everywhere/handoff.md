---
id: T-1315
issue: 688
title: "sdlc: the packaging selftest and the agent list check run in the gates that need them"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-24
claimed_by: nonoun-author 2026-12-25
branch: lane/T-1315-t1315
worktree: ../nonoun-work.wt/T-1315-t1315
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A mistake in an agent file or in the packaging check is caught before it lands, not at the release.

## Context
`check-packaging.py --selftest` (15 cases, T-1294) is run by no gate. `check.sh --changed` keeps the packaging job for a changed skill or skill independence file only (`check.sh`, the T-1289 block), so a new agent that is missing from `scripts/agent-access.json` passes it; `--fast` and the full run catch it (T-1299).

## Acceptance criteria
- [ ] 1. `check.sh` has a fast job that runs `check-packaging.py --selftest`, in this repository only, like the packaging job.
- [ ] 2. `check.sh --changed` keeps the packaging job when a file in `plugins/*/agents/`, `scripts/check_agent_access.py` or `scripts/agent-access.json` changed. A changed `scripts/check-packaging.py` selects both jobs.
- [ ] 3. A path that matches none of these selects what it did before.
- [ ] 4. Shown on a throwaway worktree: an agent file added without its entry fails `check.sh --changed`, and passes it on the base.
- [ ] 5. `shards.py check` fails for a job whose selftest registers no case at all. Today it prints `0 cases` and passes, so a selftest that lost all its cases would stay green (found while moving the `lanes.py` tests, T-1304). A selftest case covers it and fails without the rule.
- [ ] 6. A case function in `lanes_tests/*.py` that `lanes.py selftest --list` does not reach fails a check. Today the list shrinks from 21 cases to 3 without a complaint when the loop that registers them is gone (T-1304).
- [ ] 7. `check.sh --changed` picks the job `migrate-worktrees` for a change to `lanes.py` or a `lane_*.py` file. That shell script imports `lanes` from embedded Python, and `check_select.py` reads imports only from `.py` files, so today only the fast tier runs it (T-1305).

## Constraints
- Starts after release 1.0.88 (maintainer decision 2026-12-24).
- No GitHub writes, no CI, no paid calls, no installs.
- Files: `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/scripts/shards.py`, `plugins/sdlc/scripts/lanes_tests/__init__.py`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-25 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L2 (opus) · base: 5c5ebaaf3405
- Changed: see commits
- Commits: 1eae15d T-1315: the packaging selftest and the agent list check run in the gates that need them; 3de7198 T-1315: record lane T-1315-t1315
- Check: 1 `check.sh` has a fast job that runs `check-packaging.py --selftest`, in this repository only: pass
- Check: 2 `--changed` keeps packaging for an agent file, `check_agent_access.py` or `agent-access.json`; `c...: pass
- Check: 3 A path that matches none of these selects what it did before: pass
- Check: 4 An agent file added without its entry fails `check.sh --changed`, and passes it on the base: pass
- Check: 5 `shards.py check` fails for a job whose selftest registers no case, with a selftest case that fai...: pass
- Check: 6 A case function in `lanes_tests/*.py` that `lanes.py selftest --list` does not reach fails a check: pass
- Check: 7 `--changed` picks `migrate-worktrees` for `lanes.py` or a `lane_*.py` file: pass
- Deviation: loosened check approved: Kim Granlund: "build Issues and merge while I sleep. use advisor for review and approvals", 2026-12-25: advisor review: main's old check.sh has no packaging-selftest job and no agents rule, so it cannot run the seven new check_select cases; the lane's versions pass, 93 jobs ok with the six lanes jobs: gate files: plugins/sdlc/scripts/check.sh, plugins/sdlc/scripts/shards.py: main's own checks refused the change
- Follow-up: decide: plugins/sdlc/scripts/check.sh:172 the packaging rule is in the... -> notes.md
