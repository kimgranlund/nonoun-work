---
id: T-1351
issue: 730
title: "checks: a landing runs only the jobs its change can affect"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1350]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1351-t1351
worktree: ../nonoun-work.wt/T-1351-t1351
---

## Goal
A landing waits only for checks that its change can turn red.

## Intent
- Do: use the changed tier for the landing gate of this repository, after proving that the selection covers every kind of file.
- Non-goals: changing the full check before a release or the release CI; other repositories' gates; faster tests.
- Done when: the criteria below hold.

## Context
From a review of this repository made with the skill `testing-review` on 2026-12-26, at commit `725f13125`. The maintainer chose this entry the same day. Numbers below are single measurements from that review.
101 of 187 merges since 2026-12-19 touch no file of `plugins/sdlc`, and each started 76 fast jobs. The setting is the line `land_gate:` in the root `AGENTS.md`. The selection is `plugins/sdlc/scripts/check_select.py`. This loosens the landing check, so a person approves the landing. The ticket before this one closed the gaps for catalogs, manifests and the tests of five plugins; without it a landing would test less than it seems.

## Acceptance criteria
- [ ] 1. A table in the report lists every kind of tracked file (by folder and ending), the jobs the selection starts for it, and for "nothing" the reason why no job can see it. No kind is missing.
- [ ] 2. A file that the selection does not know starts the whole fast tier, and so does an error while selecting. Tests show both.
- [ ] 3. Replay: for the last 50 landings on main the jobs that would have run are listed beside the jobs that did, with the job time saved. The method stands in the report.
- [ ] 4. For each group of files, one planted mistake is red with the new gate. For a change in `docs/` and one in a design skill only the fitting jobs run, and the report gives the waiting time.
- [ ] 5. The gate compares with the main that the lane is merged into, so a change that came in from main is not taken for the lane's own, and a mistake that shows only in both together is still red when one of the two files selects its job.
- [ ] 6. The text that describes the landing gate says what is left to the release: jobs that the selection did not start. The release steps still run everything.

## Constraints
- When a kind of file cannot be proven, it starts the whole fast tier.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `AGENTS.md`, `plugins/sdlc/scripts/check_select.py`, `plugins/sdlc/scripts/check.sh`, `docs/references/maintainer-guide.md`, `docs/references/release.md`
- Shared: `changelog.d/**`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-27 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 4593e7ada8e2
- Changed: see commits
- Commits: b2438cf T-1351: checks: a landing runs only the jobs its change can affect; fcf3c22 T-1351: a new file starts every fast check, except in the folders where that is proven unnecessary; 8bbdd80 T-1351: a landing runs only the jobs its change can affect, and every fast job when in doubt; 51614b2 T-1351: record lane T-1351-t1351
- Check: 1 table of kinds, jobs started and reasons, no kind missing: pass
- Check: 2 an unknown file and an error while selecting start the whole fast tier, with tests: pass
- Check: 3 replay of the last 50 landings: pass
- Check: 4 one planted mistake per group is red, fitting jobs only for docs and a design skill, waiting time...: pass
- Check: 5 compares with the main the lane is merged into: pass
- Check: 6 the text says what is left to the release and the release still runs everything: pass
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: both loosened lines are what T-1351 was filed to do, after kim chose "Faster landings". Land gate: verifier 6 of 6 at fcf3c2268; a path the selection does not know, a new path outside four traced folders, any plugins/sdlc file, a deletion and a selection error each start every fast job; one planted mistake per file group was red; release.md steps 10 and 11 still run everything. check.sh: a failed selection now runs every fast job and says so, which criterion 2 asks for.: AGENTS.md: the `land_gate:` line no longer runs every fast job at each landing, only the jobs the selection starts; the rest waits for a release.
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: both loosened lines are what T-1351 was filed to do, after kim chose "Faster landings". Land gate: verifier 6 of 6 at fcf3c2268; a path the selection does not know, a new path outside four traced folders, any plugins/sdlc file, a deletion and a selection error each start every fast job; one planted mistake per file group was red; release.md steps 10 and 11 still run everything. check.sh: a failed selection now runs every fast job and says so, which criterion 2 asks for.: plugins/sdlc/scripts/check.sh: a failed selection in `--changed` (unknown base, crash) no longer stops the run red; it runs the fast tier, which can end green and has no full jobs.
- Deviation: loosened check approved: kim: "Advisor decides"; advisor review: both loosened lines are what T-1351 was filed to do, after kim chose "Faster landings". Land gate: verifier 6 of 6 at fcf3c2268; a path the selection does not know, a new path outside four traced folders, any plugins/sdlc file, a deletion and a selection error each start every fast job; one planted mistake per file group was red; release.md steps 10 and 11 still run everything. check.sh: a failed selection now runs every fast job and says so, which criterion 2 asks for.: AGENTS.md: land_gate: bash plugins/sdlc/scripts/check.sh --fast && bash scripts/check-design.sh --changed main is now bash plugins/sdlc/scripts/check.sh --fast --changed main && bash scripts/check-design.sh --changed main
- Follow-up: note: rule proofs, two removed alone in scratch copies: elif landing and... -> notes.md
- Follow-up: note: the four exempt folders rest on the builder's trace of 2026-12-27 -> notes.md
- Follow-up: note: the builder's whole --changed run had 1 of 147 jobs red dispatch-3... -> notes.md
- Follow-up: note: the builder reports the lane holds no claim on AGENTS.md... -> notes.md
- Follow-up: note: scripts/check-packaging.py reads tracked files only, so an... -> notes.md
- Follow-up: note: plugins/design/skills/ui-geometry/scripts/peer-copies.mjs:112 fails... -> notes.md
- Follow-up: note: .github/workflows/release-check.yml:2 still calls the full check.sh... -> notes.md
