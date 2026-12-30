---
id: T-1401
issue: 784
title: "sdlc: onboard suggests a mode with its reason and sets Live up lightly"
type: feature        # feature | bug | chore | spike | idea
status: claimed        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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
