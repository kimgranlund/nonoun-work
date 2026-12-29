---
id: T-1433
issue: 863
title: "sdlc: run one named case of a split test"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
A builder runs the one or two cases that its change affects, with one documented command.

## Intent
- Do: an option that runs named cases of a selftest that `shards.py` splits, such as `lanes.py selftest --case case_land_wait`.
- Non-goals: choosing the cases by itself; changing which jobs `check.sh` runs; new cases.
- Done when: the criteria below hold.

## Context
A change to one landing function picks all six `lanes` jobs. In a cloud session that run took 8,733 s, while the case that mattered took 5 s. Codex called the function by hand through Python and asked for a selector in #824 on 2026-12-29. `Cases` in `plugins/sdlc/scripts/shards.py` holds the names already and knows `--list` and `--shard`.

## Acceptance criteria
- [ ] 1. `--case <name>`, given once or more, runs exactly those cases, and the last line says how many of how many ran. It works for `lanes.py` and for one more selftest that uses `shards.Cases`.
- [ ] 2. An unknown name stops with exit 2 and names the nearest known one. `--case` together with `--shard` stops too. Nothing runs in either case.
- [ ] 3. A run with `--case` can never pass for the whole selftest: it writes no receipt, and its last line says that the rest did not run.
- [ ] 4. `--list` and `--shard i/n` print the same as before, compared before and after.
- [ ] 5. The page that tells a builder which checks to run names the option.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/shards.py`, `plugins/sdlc/scripts/lanes.py`, `plugins/sdlc/scripts/lanes_tests/__init__.py`, `plugins/sdlc/scripts/fanout.py` (the selftest arguments and its last line only)
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #872, checked by nonoun-author at f486eed1d, merged with 5e95ab854. Tried with a right name, an unknown name and together with `--shard`. The lists of cases are the same as before.) · verifier: none · base: none
- Changed: see commits
- Commits: none
