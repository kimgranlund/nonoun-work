---
id: T-1472
issue: 941
title: "repository: the release steps ask for a check on Linux before the tag"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
A release is tagged only after its code passed the check on GitHub, on Linux.

## Intent
- Do: add the step, its proof in the report, and what to do when it is red.
- Non-goals: a change to a workflow file; a paid run at every merge.
- Done when: the criteria below hold.

## Context
The check of 1.0.96 on GitHub was red after the tag, because two tests behaved differently on Linux (T-1442, T-1406). The maintainer asked on 2026-12-29 for faster releases, and was promised this step: one run of `gh workflow run release-check.yml --ref main` before the tag. The release commit adds only versions, changelogs, generated files and the report. The steps stand in `docs/references/release.md`. Step 16 says that a red run after the tag is a finding and no reason to move the tag; this stays.

## Acceptance criteria
- [ ] 1. The steps name the command, the commit it must cover, and the point in the order: after the last merge and before the tag. It runs beside the local check, so it adds no waiting time when both pass.
- [ ] 2. The rule says when an earlier green run still counts: only when nothing but versions, changelogs, generated agent files, reports and ticket records changed since. It gives the command that shows this.
- [ ] 3. A red run before the tag stops the release until it is repaired. The step says so, and how a test that is red once and green once is recorded.
- [ ] 4. The table of checks in the report template has a row for this run, and the script that reads the reports still reads the last ten reports. The report proves it.
- [ ] 5. The steps also say that no other heavy work starts on the machine while the release check runs.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `docs/references/release.md`, `plugins/sdlc/scripts/digest.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L1 · verdict: closed by reason (Built by codex in PR #947, checked by nonoun-author at d20af71a0, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
