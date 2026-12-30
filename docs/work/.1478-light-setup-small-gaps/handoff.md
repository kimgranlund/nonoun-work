---
id: T-1478
issue: 955
title: "sdlc: a light live setup stays in order after its first ticket, and setup names no mode nobody chose"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A repository in live mode passes its own check at each step, and no command picks the factory by itself.

## Intent
- Do: repair the three gaps below in `plugins/sdlc/scripts/onboard.py`.
- Non-goals: a change to the question, to the suggested mode or to a repository that is set up already.
- Done when: the criteria below hold.

## Context
Left open by the check of T-1401 (#784), tried again on 2026-12-29 in scratch repositories. (a) After `onboard.py start --mode live --yes`, take the `agent` line out of `.claude/settings.json`, which a person may do. After the first ticket `onboard.py check` ends with exit 1 and `missing .claude/settings.json`, though the file is there. (b) `onboard.py setup --init` without `--mode` writes `"agent": "sdlc:factory"`. The maintainer chose live as the mode to start from. (c) `start` in a terminal without an answer writes nothing and does not say how to go on.

## Acceptance criteria
- [ ] 1. `check` tells a missing file from a file without the line, and says which line is missing. A repository without a session agent is reported. The exit code stays what it is today for hybrid (1) and factory (0), and becomes 0 for live. (Changed on 2026-12-29: the first text wrongly said that factory fails today.)
- [ ] 2. `setup --init` without `--mode` in a repository without a mode declares no session agent, and names the command that sets one. In a repository with a mode it keeps that mode. Its callers in this repository are named in the report and still work.
- [ ] 3. `start` without an answer (end of input, an empty line, a wrong word twice) says that nothing was written and prints the command for each mode.
- [ ] 4. Each rule has a case that is red without it. The guides that describe these commands say the same.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/onboard.py`, `plugins/sdlc/skills/onboard/**`, `plugins/sdlc/scripts/onboard.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #960, checked by nonoun-author at 996c7b9ff, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
