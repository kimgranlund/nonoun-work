---
id: T-1486
issue: 970
title: "repository: one command reads a pushed release back from GitHub"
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
After the tag is pushed, one command says whether GitHub shows the release that the report describes.

## Intent
- Do: a script that reads and compares, and prints the text for the last rows of the report.
- Non-goals: a push, a tag, an upload, a change of the report, waiting for a run that has not ended.
- Done when: the criteria below hold.

## Context
Steps 16 to 18 of `docs/references/release.md` are done by hand with a private helper: the 14 plugin manifests and both catalogs at the tag are read from GitHub and compared with the versions in the report, the result and the duration of the release check are looked up, and the attached worksheet builder is compared. #968 (T-1483) changes the guide: build on its branch.

## Acceptance criteria
- [ ] 1. `python3 scripts/read-release-back.py v1.0.N` reads both manifests of every plugin and both catalogs from the tag on GitHub, not from the checkout, and compares them with the versions named in the report of that release. The number of plugins comes from the tag.
- [ ] 2. It prints the two rows of the Verification table, `Published versions and catalogs read back` and `Release CI on the tag`, ready to paste. The second holds the link and the seconds of the run.
- [ ] 3. A manifest that differs, a missing plugin in a catalog, a report that does not name a version, no run for the tag, a run still going and a red run are each named, with an exit code other than 0. A run of another tag or of a branch is never taken for this one.
- [ ] 4. It only reads. A stand-in for `gh` records each call, and a case fails on a call that writes.
- [ ] 5. The output for v1.0.97 is in the report of this ticket. Expected: 14 manifests match, both catalogs name seven plugins, run 52681298681 passed in 644 s or a few seconds more.
- [ ] 6. The guide names the command, and one line in `plugins/sdlc/scripts/check.sh` starts the tests in the fast tier.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `scripts/read-release-back.py`, `scripts/test_read_release_back.py`, `docs/references/release.md`, `plugins/sdlc/scripts/check.sh`
- Shared: `changelog.d/**`

## Outcome

2026-12-29 · lane: full L2 · verdict: closed by reason (Built by codex in PR #974, checked by nonoun-author at beea8cdd2, merged with c70ee9019. Read in full, the risky parts tried. I ran it on two real releases. It read 1.0.97 as passed and 1.0.96 as failed, which is right.) · verifier: none · base: none
- Changed: see commits
- Commits: none
