---
id: T-1447
issue: 893
title: "sdlc: a removed area or gate file counts as a loosened check"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
`loosened.py` names a change of the project settings that takes a file out of protection.

## Intent
- Do: add the settings `area:` and `gate_files:` to sign `e config`.
- Non-goals: judging whether a wider pattern is good; a change to what the other signs count.
- Done when: the criteria below hold.

## Context
`loosened.py signs` tells `lanes.py finish` when a lane loosens a check, so that a person approves it. In the settings it reads `write_areas`, `land_gate`, `max_writers` and `shared_paths` (`config()` and `setting_signs()`). It does not read two others that protect files:

- `gate_files:` lists the files that need an approval. A removed pattern lets those files land without one, and no sign appears.
- `area:` lines say who may write where. A removed line, a removed word `alone` or a removed pattern lets two writers into the same files, and no sign appears.

## Acceptance criteria
- [ ] 1. A pattern gone from `gate_files:` gives a sign that names it. So does the whole line gone. An added pattern gives none.
- [ ] 2. An `area:` line gone, its word `alone` gone, and a pattern gone from it each give a sign that names the area and what is gone. A new area, an added `alone` and another order of lines or patterns give none.
- [ ] 3. The settings are read from both places, the block in the root `AGENTS.md` and `.sdlc/config`. Moving them from one to the other gives no sign.
- [ ] 4. Each new rule has a case in the selftest that goes red when the rule is taken out.
- [ ] 5. The report shows `loosened.py replay` before and after, with every merge that newly stops and whether that is right.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Use the parser that `lanes.py` uses for these lines where that is possible, so that both read them alike.
- Files: `plugins/sdlc/scripts/loosened.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #898, checked by nonoun-author at 829ce1b69, merged with 8f6bb7cf8. Read in full, 251 cases and 120 rules pass here.) · verifier: none · base: none
- Changed: see commits
- Commits: none
