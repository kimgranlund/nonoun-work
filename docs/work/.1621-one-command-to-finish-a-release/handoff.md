---
id: T-1621
issue: 1246
title: "repository: one command takes a checked release from the tag to stable"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-31
---

## Goal
The last steps of a release run in the right order and stop at the first doubt.

## Intent
- Do: Build `scripts/finish-release.py` for steps 12 to 19 of the release guide, with a preview and a `--go` for each step that others can see.
- Non-goals: A decision to release; a start of a check on GitHub; a new rule for what counts as green.
- Done when: the criteria below hold.

## Context
The maintainer runs these steps from a private script that is copied and edited for each release: fill the report, commit, tag, push, merge into `main`, attach the worksheet builder, wait for CI, move `stable`, read the release back, fill the last rows. For 1.0.100 a paragraph in the wrong section stopped the read back. The single tools exist: `fill-release-report.py`, `worksheet-bundle.mjs attach`, `read-release-back.py`.

## Acceptance criteria
- [ ] 1. Without `--go` it changes nothing and prints each step with what it would do and what is already done.
- [ ] 2. It continues a release that stopped at any step, and does no step twice. A case for a stop after each step.
- [ ] 3. It refuses to tag when a row is open, the tree is not clean, the Linux commit is no ancestor, or code changed since. It refuses to move `stable` when CI of the tag is not green or a newer tag exists.
- [ ] 4. `--go` names one step, or the words that the maintainer said for this release number, which go into the report. A yes for another number is refused.
- [ ] 5. All cases run with a local remote and a stand-in for `gh`. Nothing reaches GitHub.
- [ ] 6. The release guide describes the command in place of the single steps and keeps what each step proves.

## Constraints
- Files: `scripts/finish-release.py`, `scripts/test_finish_release.py`
- Shared: `changelog.d/**`, `docs/references/release.md`, `docs/references/maintainer-guide.md`

## Outcome

2026-12-31 · lane: full L3 · verdict: closed by reason (T-1621: Read in full and tried with a main that moved before the push and while CI ran: both go on correctly, and other changes stop it by name. The long check of the joined batch is green. Its first real use is the next release. Commit bf8a2c5105ae1498008865728141418c7de2b6a4 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
