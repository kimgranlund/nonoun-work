---
id: T-1477
issue: 950
title: "sdlc: a ticket commit takes only the files of the ticket"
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
Opening, landing or closing a ticket never commits a file that somebody else just made in the main checkout.

## Intent
- Do: limit `commit_new` in `plugins/sdlc/scripts/lane_shared.py` to files that the step itself writes.
- Non-goals: a change to what is merged from a lane; a new setting.
- Done when: the criteria below hold.

## Context
`commit_new` commits every path whose line in `git status --porcelain` is new since the step began. Seen on 2026-12-29 in a scratch repository: a file `users-draft.txt` at the top, made while the step ran, went into the commit `close T-1` beside `docs/work/a.md`. A second fault is in the same function: git prints a name with an accent, such as `docs/work/é.md`, in quotes and with codes, the function only strips the quotes, and the commit fails (it returns None). Callers are in `lane_landing.py`, `lane_opening.py` and `lane_closing.py`. Leave `lane_landing.py` as it is: a ticket of the maintainer session changes it.

## Acceptance criteria
- [ ] 1. A new or changed file outside the ticket folders, the generated files and the other paths that the step writes stays uncommitted, in a repository with `work_root: docs/work` and in one with `.sdlc`. The output names it once as left alone.
- [ ] 2. A file that the user changes inside another ticket folder while the step runs is not taken either, or the report says why the step cannot tell the difference.
- [ ] 3. What the steps commit today for their own ticket stays the same: the moved folder, the roadmap, the notes and the messages. The present lane tests pass unchanged.
- [ ] 4. Names with an accent, a space, a quote and an arrow (`a -> b`) are committed correctly. Read the paths with `-z`.
- [ ] 5. Each rule has a case that is red without it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_shared.py`, `plugins/sdlc/scripts/lane_opening.py`, `plugins/sdlc/scripts/lane_closing.py`, `plugins/sdlc/scripts/lanes_tests/**`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #958, checked by nonoun-author at b82d38039, merged with c70ee9019. Read in full, the risky parts tried. I tried it with foreign staged, untracked and accented files in a scratch repository, and they stayed untouched.) · verifier: none · base: none
- Changed: see commits
- Commits: none
