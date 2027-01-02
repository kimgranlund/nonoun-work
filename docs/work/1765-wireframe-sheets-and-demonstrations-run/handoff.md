---
id: T-1765
issue: 1541
title: "design: wireframe-review builds its reference sheets and explains each demonstration again"
type: bug             # feature | bug | chore | spike | idea
status: ready     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2027-01-02
---

## Goal
Both commands that the guide of `wireframe-review` names for the installed style work again, and a test notices when they stop.

## Intent
- Do: Find out which side is right where the registry of specimens, the family contract and the recorded digests differ, and repair that side. Then add a small test without a browser that fails when a family, a specimen or a digest no longer matches.
- Non-goals: New components; a new look; weakening or removing a comparison so that the command passes; rewriting the builder.
- Done when: the criteria below hold.

## Context
The review of T-1749 (#1502, report in #1539) found both, and both were reproduced on a Mac on 2 January. `node scripts/build-sheets.mjs OUTPUT PLAYWRIGHT` stops with "Specimen registry must match family IDs": `contract.json` has the families evidence-comparison, interval-timeline, allocation and kbd, `specimens.json` does not. `node scripts/demonstration-context.mjs --list` works, but the same command with any id from that list stops, because the recorded digest of a source is old. The faults are older than 1.0.103. New digests may be recorded only after the demonstration was compared with the changed source. Put one short entry under "Change list entry" in the pull request when the guidance file of the plugin is outside your files. Name the exact command of a new test in the pull request when its list stands outside your files, and the maintainer adds it when joining. Files that a generator of this repository writes are in scope when your change makes them stale.

## Acceptance criteria
- [ ] 1. In a fresh output folder `build-sheets.mjs` and `check-sheets.mjs` finish, and the PR shows the result.
- [ ] 2. Every id that `--list` prints can be read, all of them in one test run.
- [ ] 3. For each changed digest the PR says what changed in the source and why the text of the demonstration still fits.
- [ ] 4. The new test needs no browser. It is red on the files of today, and red again after a removed specimen and after one changed digest.
- [ ] 5. The README in the folder of the components names the true number of demonstrations.

## Constraints
- Files: `plugins/design/skills/wireframe-review/references/style/components/**`, `plugins/design/skills/wireframe-review/references/workflows/reference-sheets.md`, `plugins/design/skills/wireframe-review/scripts/**`, `plugins/design/skills/wireframe-review/tests/**`
- Shared: `plugins/design/changelog.d/**`
