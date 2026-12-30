---
id: T-1539
issue: 1059
title: "sdlc: lanes.py list says when an area line cannot be used"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: []    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-30
---

## Goal
A mistake in the settings is seen before the first lane is refused.

## Intent
- Do: show the message of the reader in `list` too.
- Non-goals: a new check of the settings; a change of `open`.
- Done when: the criteria below hold.

## Context
Found by codex in the review of the old notes on 2026-12-30 (#1039, `docs/reports/2026-12-30-note-verdicts.md`, line 2228 there). The commands are in the report. With `write_areas: on` and the line `area: src alone`, `list` ends with exit 0 and no output, and `open` refuses the same line because it names no path.

## Acceptance criteria
- [ ] 1. `list` prints the message that `open` gives, also when no lane is open. The exit stays 0.
- [ ] 2. With valid lines, and with `write_areas:` off, the output is the same as before, byte for byte. The output for machines keeps its form.
- [ ] 3. Each rule has a case that is red without it.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/sdlc/scripts/lane_view.py`, `plugins/sdlc/scripts/lanes_tests/claims.py`
- Shared: `changelog.d/**`

## Outcome

2026-12-30 · lane: full L1 · verdict: closed by reason (T-1539: Read in full. In batch 3 the long check (46 jobs) and the design check passed on the joined commit. Commit 5ab285b24e8d24a4a122a66f44c8d2f6632eb775 is in main.) · verifier: none · base: none
- Changed: see commits
- Commits: none
