---
id: T-1414
issue: 805
title: "repository: an install follows the release, not the newest state"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-28
---

## Goal
An install with a version number holds the files of that release.

## Intent
- Do: find out what each host allows, propose the way, and build it after the maintainer has chosen.
- Non-goals: two marketplaces to maintain by hand.
- Done when: the criteria below hold.

## Context
The maintainer chose "Ticket it" for learning 39 on the What shipped page on 2026-12-28. Two installs of design 0.19.0 were compared: 62 MB from the tag, 113 MB from main. The marketplace entry points at the repository. Cloud threads start from the default branch and need main (maintainer decision 2026-12-11).

Criteria 1 and 2 are answered by `docs/reports/2026-12-30-install-follows-release.md` (#1040). On 2026-12-30 the maintainer was asked "How should installs follow the releases?" and chose "A stable branch (Recommended)": a branch `stable` moves only when a release is published, new users point at it once and refresh as usual, folder installs need one switch, `main` stays for cloud sessions, and each release gets one more step.

## Acceptance criteria
- [x] 1. The report says for Claude Code and Codex, with the page it comes from, whether an entry can name a tag or a branch and how an update then works.
- [x] 2. Options with their cost for the person who installs, among them a branch that moves only at a release. The maintainer chooses before the build.
- [ ] 3. An install made between two releases equals the last tag, compared file by file for all seven plugins and both hosts, in a trial with a local repository. The files a host adds itself are named.
- [ ] 4. The README tells new users to add the marketplace at `stable`, for both hosts, and tells people with a folder install the one switch. `main` stays the default branch.
- [ ] 5. The release guide has the step: `stable` goes to the commit of the tag, only forward, after the release run is green. The command stands there. It refuses when `stable` is not an ancestor of the tag, one case shows it.
- [ ] 6. `scripts/read-release-back.py` checks that `stable` is the commit of the newest tag, and fails with both commits when it is not. A repository without the branch gets a note, no fault.
- [ ] 7. What happens to an install whose cache holds unreleased files under the released version is tried on both hosts. The recovery stands in the README and is ready as a line for the release report.
- [ ] 8. Nobody but the release step moves `stable`. The report gives the exact ruleset the maintainer should add on GitHub. The ticket does not create the branch or the ruleset.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `README.md`, `docs/references/release.md`, `scripts/read-release-back.py`, `scripts/test_read_release_back.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-31 · lane: full L2 · verdict: closed by reason (T-1414: The branch stable exists with both rules and stands on v1.0.99, and the read back compares it with the newest tag. It moves to v1.0.100 after that release is green. Commit 1f876df6f8ce1be8d85bc3f6aefb6322a8921bd4 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
