---
id: T-1401
issue: 784
title: "sdlc: onboard suggests a mode with its reason and sets Live up lightly"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1400]    # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-29
branch: lane/T-1401-t1401
worktree: .worktrees/T-1401-t1401
---

## Goal
Setup suggests the mode that fits the repository and says why, and a Live repository gets only what Live uses.

## Intent
- Do: a suggestion from facts in the repository, Live as the suggestion when there is no clear hint, and a light Live setup that grows when needed.
- Non-goals: asking a model for the suggestion; changing repositories that are already set up.
- Done when: the criteria below hold.

## Context
The maintainer chose on 2026-12-27: with no clear hint, setup recommends Live. Today it silently picks Factory. A Live repository gets the same nine files as Factory, a ticket folder included, although `agents/live.md` makes no tickets unless the person asks. Build it after T-1400, after the release 1.0.96.

T-1400 brought `onboard.py ask`, `start` and `mode`, and `onboard.sh`. There, `start` without a mode ends with exit 2 when no agent is set. Criterion 3 changes that. The question stays as T-1400 wrote it, only the order of its choices and the reason are new. In Codex there is no session agent to set: `setup --init --mode live` under `SDLC_BACKEND=codex` ends with exit 1 and writes nothing. No case holds that yet, so add one.

## Acceptance criteria
- [ ] 1. The script reads a few facts, such as existing tickets, number of recent authors, and whether there are tests and a remote, and prints the suggested mode with its reason in one sentence. The rules stand in one table.
- [ ] 2. With no clear hint the suggestion is Live. Tests cover an empty repository, one with tickets, and one with several authors.
- [ ] 3. The suggestion is the first choice of the question. With nobody to ask and no `--mode`, the script takes the suggestion and says so.
- [ ] 4. A Live setup writes the session agent, the entry files and the short guidance. It creates no ticket folder and no `docs/` files.
- [ ] 5. The first ticket in such a repository, and a switch to Hybrid or Factory, create the missing files with the same script. Nothing is lost on the way back to Live.
- [ ] 6. `onboard.py check` calls a light Live setup complete, and no other script fails in it. The report names the scripts that were tried.
- [ ] 7. A repository already set up stays as it is.

## Constraints
- `onboard.py` stays the only writer of these files.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/skills/onboard/**`, `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/scripts/onboard.sh`, `plugins/sdlc/scripts/tickets.py`, `plugins/sdlc/scripts/settings_check.py`, `plugins/sdlc/scripts/roots.py`, `docs/specs/repo-onboarding/design.md`, `README.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-29 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 8b95e4a69146
- Changed: see commits
- Commits: 63fedc6 T-1401: merge main; 450142f T-1401: a case for --replace-agent in the command after no answer; 8ffda3f T-1401: second round: stopped light setups, the text without an answer; 879a731 T-1401: onboard suggests a mode with its reason, and Live starts with a light setup
- Check: 1 facts are read, mode and one-sentence reason printed, rules in one table: pass
- Check: 2 Live with no clear hint, tests for empty, tickets, several authors: pass
- Check: 3 suggestion is first choice; no mode and nobody to ask takes it and says so: pass
- Check: 4 Live setup writes session agent, entry files, short guidance; no ticket folder, no docs/: pass
- Check: 5 first ticket and a switch create the missing files; nothing lost back to Live: pass
- Check: 6 `check` calls a light setup complete, no other script fails, report names the scripts: pass
- Check: 7 a repository already set up stays as it is: pass
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: (1) three loosened lines, all bound to the light setup of T-1401: start without a mode takes the suggestion as criterion 3 asks, a wrong or empty mode still exits 2 and a foreign agent is kept; tickets.py check skips the router check only while roots.light holds and no ticket exists; move-state and migrate-context exit 0 only in a light setup. (2) gate files: the checks of main failed 6 of 135 jobs (steps, codex-selftest, onboard, proposals, settings_check, migrate-worktrees) from one cause: the new tickets.py calls onboard.no_ticket_yet, which the onboard.py of main lacks. With the three gate files of main plus 8 lines of stubs that return what the new code returns outside a light setup, all six pass, so the old checks cannot judge the pairing and refuse no behaviour. The design gate was not reached in that pass. roots.py and settings_check.py only add cases; in onboard.py one refusal case is replaced by two, the ask case expects one line more, and one fixture step names factory instead of live. Third check passed 7 of 7 on 63fedc6cd; loosened.py printed no sign.: plugins/sdlc/scripts/onboard.py: `start` with no mode and no session agent no longer refuses with exit 2; it takes the suggestion, and the selftest case for that refusal is gone (criterion 3 asks for it).
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: (1) three loosened lines, all bound to the light setup of T-1401: start without a mode takes the suggestion as criterion 3 asks, a wrong or empty mode still exits 2 and a foreign agent is kept; tickets.py check skips the router check only while roots.light holds and no ticket exists; move-state and migrate-context exit 0 only in a light setup. (2) gate files: the checks of main failed 6 of 135 jobs (steps, codex-selftest, onboard, proposals, settings_check, migrate-worktrees) from one cause: the new tickets.py calls onboard.no_ticket_yet, which the onboard.py of main lacks. With the three gate files of main plus 8 lines of stubs that return what the new code returns outside a light setup, all six pass, so the old checks cannot judge the pairing and refuse no behaviour. The design gate was not reached in that pass. roots.py and settings_check.py only add cases; in onboard.py one refusal case is replaced by two, the ask case expects one line more, and one fixture step names factory instead of live. Third check passed 7 of 7 on 63fedc6cd; loosened.py printed no sign.: plugins/sdlc/scripts/tickets.py: `check` no longer runs `router_problems` in a light setup with no ticket.
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: (1) three loosened lines, all bound to the light setup of T-1401: start without a mode takes the suggestion as criterion 3 asks, a wrong or empty mode still exits 2 and a foreign agent is kept; tickets.py check skips the router check only while roots.light holds and no ticket exists; move-state and migrate-context exit 0 only in a light setup. (2) gate files: the checks of main failed 6 of 135 jobs (steps, codex-selftest, onboard, proposals, settings_check, migrate-worktrees) from one cause: the new tickets.py calls onboard.no_ticket_yet, which the onboard.py of main lacks. With the three gate files of main plus 8 lines of stubs that return what the new code returns outside a light setup, all six pass, so the old checks cannot judge the pairing and refuse no behaviour. The design gate was not reached in that pass. roots.py and settings_check.py only add cases; in onboard.py one refusal case is replaced by two, the ask case expects one line more, and one fixture step names factory instead of live. Third check passed 7 of 7 on 63fedc6cd; loosened.py printed no sign.: plugins/sdlc/scripts/onboard.py: `move-state` and `migrate-context` in a light setup now exit 0 with `there is nothing to move` before their own checks.
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: (1) three loosened lines, all bound to the light setup of T-1401: start without a mode takes the suggestion as criterion 3 asks, a wrong or empty mode still exits 2 and a foreign agent is kept; tickets.py check skips the router check only while roots.light holds and no ticket exists; move-state and migrate-context exit 0 only in a light setup. (2) gate files: the checks of main failed 6 of 135 jobs (steps, codex-selftest, onboard, proposals, settings_check, migrate-worktrees) from one cause: the new tickets.py calls onboard.no_ticket_yet, which the onboard.py of main lacks. With the three gate files of main plus 8 lines of stubs that return what the new code returns outside a light setup, all six pass, so the old checks cannot judge the pairing and refuse no behaviour. The design gate was not reached in that pass. roots.py and settings_check.py only add cases; in onboard.py one refusal case is replaced by two, the ask case expects one line more, and one fixture step names factory instead of live. Third check passed 7 of 7 on 63fedc6cd; loosened.py printed no sign.: gate files: plugins/sdlc/scripts/onboard.py, plugins/sdlc/scripts/roots.py, plugins/sdlc/scripts/settings_check.py: main's own checks refused the change
- Follow-up: decide: plugins/sdlc/scripts/onboard.sh:16: with no answer the terminal... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/onboard.py, _setup_todo: setup --init without... -> notes.md
- Follow-up: decide: the builder reports that a light setup without a session agent... -> notes.md
