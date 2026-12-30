---
id: T-1432
issue: 862
title: "sdlc: a landing does not stop for test prompts that a new skill only adds"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-29
---

## Goal
A new skill's own test prompts land without a second round of checks and an approval.

## Intent
- Do: a project setting that names files where a landing may accept added entries, and the rule that recognizes them.
- Non-goals: accepting a changed or removed entry; any other gate file; a file name of this repository inside the plugin.
- Done when: the criteria below hold.

## Context
`gate_files:` covers `scripts/*`, so a change to `scripts/context_review_probes.json` first runs main's own checks with main's copy. For a new skill that starts by itself these must fail: main's list has no prompts for it. `T-1358` and `T-1366` each stopped there, with only 27 added lines, and each needed a review and a second landing. On 2026-12-29 the maintainer was asked "May a new skill's own test prompts land without a stop?" and answered "Yes, file a ticket (Recommended)". The answer covers added prompts for a skill that is new in the same change.

## Acceptance criteria
- [ ] 1. With the setting, a lane that adds a new skill and only its own prompts lands without a stop. The output names the file and says why it did not stop.
- [ ] 2. The landing still stops, one case each, when the lane also changes a prompt, removes one, moves one, adds one for a skill that main already has, or changes a second gate file. Each case is red without its rule.
- [ ] 3. A file that cannot be read as the setting expects, on either side, stops the landing as today.
- [ ] 4. Without the setting nothing changes: the existing cases of `main_checks` pass as they are.
- [ ] 5. The report shows the setting tried on the lanes of `T-1358` and `T-1366` in a copy: both would have landed in one round.

## Constraints
- This loosens a check. The landing needs the maintainer or the advisor, as for any loosened check.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/roots.py`, `plugins/sdlc/scripts/lane_shared.py`, `plugins/sdlc/scripts/lane_landing.py`, `plugins/sdlc/scripts/settings_check.py`, `plugins/sdlc/scripts/lanes_tests/landing.py`, `AGENTS.md`
- Shared: `changelog.d/**`, `plugins/sdlc/AGENTS.md`, `docs/references/sdlc-internals.md`

## Outcome

2026-12-30 · lane: full L2 · verdict: closed by reason (T-1432: A landing no longer stops for the test prompts of a new skill. This loosens one check, with a yes: kim: "Advisor decides"; advisor review: gate_prompts skips only the main's-copy rerun, when the listed probe file is the sole changed gate file and gains entries only for skills new in the merge; old entries, order and other fields compared exactly; normal land gate still runs. The joined batch of 21 passed 172 selected checks and 89 checks of the design gate on the Mac. Commit b2778879f4d90495ffdd8e3b3d81e4653fb2e7bf is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
