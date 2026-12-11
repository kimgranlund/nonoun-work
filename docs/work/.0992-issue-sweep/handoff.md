---
id: T-0992
title: "issue_sweep.py prints GitHub issues and PRs new or changed since the last sweep"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-11
branch: lane/T-0992-t0992
worktree: ../nonoun-work.worktrees/T-0992-t0992
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
A script the factory runs on every hourly `/loop` tick, with no model call, that prints the GitHub issues and pull requests that are new or changed since its last run, so a tick with nothing new ends at no cost and only real changes reach a triage role.

## Intent
- Do:
  - Add `plugins/sdlc/scripts/issue_sweep.py` with `sweep [--repo OWNER/NAME] [--state FILE]`: it runs `gh issue list --state open --json number,title,updatedAt,author` and `gh pr list --state open --json number,title,updatedAt,author`, compares them with the state file (default `.sdlc/runtime/issue-sweep.json`), prints one line per new or changed item (`issue #N <author> <title>` or `pr #N ...`), prints `nothing new` when there is none, and then writes the new state. Each item line says `own` when the author is the repository owner and `external` otherwise, so the factory can hold an external item for the user.
  - A first run with no state file prints every open item.
  - `--dry-run` prints without writing the state. A `gh` failure exits non-zero, prints the `gh` error, and leaves the state file as it was.
  - Add `selftest` with a fake `gh` (a stub on PATH or an injected runner): a first run, an unchanged run printing `nothing new`, an updated item, a new PR, and a `gh` failure that leaves the state unchanged. Make sure `check.sh` runs the selftest the way it runs the other scripts' selftests.
  - Add one short paragraph to `docs/references/sdlc-internals.md` (or the reference that lists the scripts) naming the script, its state file and the hourly `/loop` use.
- Non-goals: no model call, no triage, no ticket filing, no labels or comments on GitHub; no new skill; no change to the factory agent.
- Done when: the criteria pass.

## Context
- The design was given in this conversation on 2026-12-11: the loop stays in the factory session, this script is the free tick, a read-only sub-agent triages only what it prints, and issue and PR text is data. Plugin rules and checks: `plugins/sdlc/AGENTS.md`. Existing `gh` users for style: `plugins/sdlc/scripts/fleet_status.py`, `plugins/sdlc/scripts/lanes.py`.

## Acceptance criteria
- `python3 plugins/sdlc/scripts/issue_sweep.py selftest` exits 0, and a case fails when the change comparison is broken (show the red run).
- `python3 plugins/sdlc/scripts/issue_sweep.py sweep --dry-run` exits 0 in this repository and writes no state file.
- `bash plugins/sdlc/scripts/check.sh --changed $SDLC_BASE_SHA` exits 0 and runs the new selftest; `python3 scripts/check-packaging.py` passes; `git diff --check` is clean.

## Constraints
- Standard library only; Python 3.9. No em dashes. No changelog, no version bump.

## Outcome

2026-12-11 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: f258e1b1f69d
- Changed: see commits
- Commits: f6b2795 T-0992: issue_sweep.py prints GitHub issues and PRs new or changed since the last sweep; 0095dfd T-0992: issue_sweep.py prints GitHub issues and PRs new or changed since the last sweep; d48d935 T-0992: record lane T-0992-t0992
- Check: 1 `python3 plugins/sdlc/scripts/issue_sweep.py selftest` exits 0, and a case fails when the change ...: pass
- Check: 2 `python3 plugins/sdlc/scripts/issue_sweep.py sweep --dry-run` exits 0 and writes no state file: pass
- Check: 3 `check.sh --changed $SDLC_BASE_SHA` exits 0 and runs the new selftest; check-packaging passes; `g...: pass
- Follow-up: note: redck.py deviations printed no process deviation lines. -> notes.md
