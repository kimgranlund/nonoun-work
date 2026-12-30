---
id: T-1483
issue: 964
title: "repository: one command prepares a release commit from a short data file"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
claimed_by: codex 2026-12-29
---

## Goal
Steps 2 to 8 of the release guide are one command, so a release starts in a minute and no step is forgotten.

## Intent
- Do: a script that does what these steps say and stops before the commit.
- Non-goals: the commit, the tag, a push, a decision which plugin gets which version.
- Done when: the criteria below hold.

## Context
The maintainer session does steps 2 to 8 of `docs/references/release.md` today with a private helper that is in no repository: new versions in both manifests of each changed plugin, the headings and the text in the changelogs, the join of the entries, the report from the last one, the line in `docs/README.md`, and the generated agents. The maintainer asked for faster releases. #947 changes the guide: build on its branch.

## Acceptance criteria
- [ ] 1. `python3 scripts/prepare-release.py <data.json>` reads the release number, the date, the new versions, the summary, the rows of the Contents table, the upgrade notes, the untested points and the cost. `--example` prints a data file with every field, and the script refuses an unknown or a missing field by its name.
- [ ] 2. Every plugin with a pending change since the last tag must have a new version, and no other plugin may have one. The script names what does not fit and then writes nothing.
- [ ] 3. In a copy of the repository at the parent of the 1.0.97 release commit, with the data of its report, the result is the same as that release commit, or the report of this ticket names each difference with its reason.
- [ ] 4. The report holds the Verification table of the guide with `PENDING` in each result, the row for Linux before the tag included. `digest.py` reads it.
- [ ] 5. A second start for the same release changes nothing or says why it stops. A failure in the middle leaves the files as they were.
- [ ] 6. The guide names the command in place of the steps it does, and keeps the reason for each step that has one.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/prepare-release.py`, `scripts/test_prepare_release.py`, `docs/references/release.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #968, checked by nonoun-author at 3e0410c51, merged with c70ee9019. Read in full, the risky parts tried.) · verifier: none · base: none
- Changed: see commits
- Commits: none
