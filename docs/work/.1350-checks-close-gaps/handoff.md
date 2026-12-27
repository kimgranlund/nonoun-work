---
id: T-1350
issue: 729
title: "checks: start the 45 forgotten tests, check catalogs in the changed tier, search the tree for conflict markers"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-27
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1350-t1350
worktree: ../nonoun-work.wt/T-1350-t1350
---

## Goal
A broken script, catalog or merge in any of the seven plugins turns a check red.

## Intent
- Do: start the test commands that no gate starts; let the changed tier run packaging for catalogs, manifests and routing prompts; search the tracked files for conflict markers.
- Non-goals: new tests; a linter; repairing what the forgotten tests may find beyond a small fix; changing which checks a landing runs (T-1351).
- Done when: the criteria below hold.

## Context
From a review of this repository made with the skill `testing-review` on 2026-12-26, at commit `725f13125`. The maintainer chose this entry the same day. Numbers below are single measurements from that review.
45 test commands in `context`, `dev-tools`, `brand-design`, `rsi` and `code-projects` are started by nothing: not by `check.sh`, the design gate, the release CI or a landing. All were green that day and took 193 s one after the other. `check.sh --changed` answers "nothing to check" for a changed probe file, catalog or manifest. The conflict guard reads only the change of a lane, so a commit made directly on main has none.

## Acceptance criteria
- [ ] 1. Every test command in the five plugins is started by the fast tier. A list in one place names each command with the files it tests. The four Node tests of `agent-contracts` that need an install and the browser checks of `chrome-extension` and `figma-plugin` stay out, each named there with its reason.
- [ ] 2. A test script that is neither started nor on the list with a reason turns a check red. A planted new test file shows it. The rule for what counts as a test script is written beside the list.
- [ ] 3. For each command, a mistake planted in the script it tests turns its job red, and a harmless comment in the same script leaves it green. The report lists both runs for all of them.
- [ ] 4. `check.sh --changed` starts the job of a command when its script or test changes, and starts nothing for an unrelated file. Tests show both.
- [ ] 5. A changed catalog, manifest or `scripts/context_review_probes.json` starts packaging in the changed tier. A planted wrong plugin name and a removed probe are red there; a sentence in `README.md` starts nothing.
- [ ] 6. A conflict marker at the start of a line in any tracked text file is red in packaging, with file and line. Quoted markers inside scripts stay green, and the present tree has no hit.
- [ ] 7. The added time is reported for the fast tier: work and waiting time, before and after, with the machine load.
- [ ] 8. A skill can name its own test commands in one file in its folder, and the gate finds that file. So a new skill or a new test needs no change to `check.sh`, `check_select.py` or anything under `scripts/`. A planted skill shows it: its job starts, its fault is red, and a broken or empty file of this kind is red too.
- [ ] 9. The jobs also pass with a Python that writes `__pycache__` beside the scripts, as on Linux, and on Node 22.

## Constraints
- A command that fails today for a real reason is reported and not hidden.
- An installed sdlc plugin has no other plugin beside it, so its own check must not fail for that.
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/check.sh`, `plugins/sdlc/scripts/check_select.py`, `scripts/check-packaging.py`, `scripts/plugin-tests.*`, `docs/references/sdlc-internals.md`, `docs/references/maintainer-guide.md`
- Shared: `changelog.d/**`

## Outcome

2026-12-27 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: f1ac0762dd98
- Changed: see commits
- Commits: 6e4694b T-1350: the fast tier starts the 48 forgotten tests, the changed tier checks catalogs, packaging finds conflict markers; bf803ee T-1350: record lane T-1350-t1350
- Check: 1 Every test command in the five plugins is started by the fast tier, with one list and the named e...: pass
- Check: 2 A test script neither started nor listed with a reason turns a check red; the rule is written bes...: pass
- Check: 3 A mistake in the tested script turns its job red and a harmless comment leaves it green, listed f...: pass
- Check: 4 `check.sh --changed` starts a command's job when its script or test changes, and nothing for an u...: pass
- Check: 5 A changed catalog, manifest or probe file starts packaging in the changed tier; wrong name and re...: pass
- Check: 6 A conflict marker at the start of a line in a tracked text file is red in packaging with file and...: pass
- Check: 7 The added fast-tier time is reported, work and waiting, before and after, with load: pass
- Check: 8 A skill names its own test commands in one file in its folder; planted skill starts, fault red, b...: pass
- Check: 9 The jobs pass with a Python that writes `__pycache__` beside the scripts, and on Node 22: pass
- Follow-up: decide: .github/workflows/release-check.yml:33 the fast tier now includes... -> notes.md
- Follow-up: note: scripts/check-packaging.py:107 a marker in a doc or a plugin script... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check_select.py:263 check.sh --changed prints... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.sh:83 a failing plugin-tests.py queue is... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/1350-checks-close-gaps/1350-solo-L2.md:26 names... -> notes.md
- Follow-up: note: docs/work/1350-checks-close-gaps/handoff.md:3 the title says 45... -> notes.md
- Follow-up: note: scripts/plugin-tests.json:1 main has moved since the base; with the... -> notes.md
