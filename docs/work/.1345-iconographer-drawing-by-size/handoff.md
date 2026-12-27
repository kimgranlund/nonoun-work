---
id: T-1345
issue: 724
title: "design: ui-iconographer picks a drawing by size and tests both sides of each limit"
type: feature        # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: [T-1344]          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
source_issues: [720]    # plain GitHub issues this ticket solves, e.g. [612, 613]
created: 2026-12-26
claimed_by: nonoun-author 2026-12-27
branch: lane/T-1345-t1345
worktree: ../nonoun-work.wt/T-1345-t1345
---

## Goal
One meaning can have several drawings with size limits in the catalogue of `ui-iconographer`, and the proof takes the right one.

## Intent
- Do: size limits in the general catalogue format, their use in `scripts/proof.mjs`, one small example and the test.
- Non-goals: a recommended limit; code that chooses drawings inside a product; the seven drawings of #720.
- Done when: the criteria below hold.

## Context
Plan: `docs/planning/design/ui-iconographer.md`, accepted on 2026-12-26, row 3 of "Tickets". Source: #720 part 3. Today only a NOISE Markings file can hold a second drawing, for one exact size (`scripts/markings.mjs`, tests from "32 px selects a distinct master"). `references/grid-and-size.md`, "Decide where a master changes", asks for limits that say which end is included.

## Acceptance criteria
- [ ] 1. A catalogue entry can name several drawings under one ID, each for exact sizes or for a range. The format says which end of a range is included. Gaps, overlaps and a missing drawing stop the build with a message that names the ID and the sizes; a fallback for other sizes can be named.
- [ ] 2. `--size` takes the drawing for that size, and the proof names which one it took and its limits.
- [ ] 3. The test takes the size just below, at and just above each limit and compares the path, the line weight and a filled detail. It is red when the limit moves by one, when the included end changes, and when the filled detail of the other drawing is used.
- [ ] 4. A small example drawn for this skill has two drawings that differ in a filled detail. `proof.md` and `grid-and-size.md` link it and say that its limit is an example.
- [ ] 5. A catalogue without limits gives the same HTML as before, byte for byte. The Markings tests pass unchanged.

## Constraints
- In Bash calls use full literal paths, for your own files and in what you report.
- Files: `plugins/design/skills/ui-iconographer/scripts/proof.mjs`, `plugins/design/skills/ui-iconographer/evals/proof.test.mjs`, `plugins/design/skills/ui-iconographer/references/proof.md`, `plugins/design/skills/ui-iconographer/references/grid-and-size.md`, `plugins/design/skills/ui-iconographer/references/examples/**`
- Shared: `changelog.d/**`, `plugins/design/AGENTS.md`

## Outcome

2026-12-27 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L2 (sonnet) · base: 743bdba4122b
- Changed: see commits
- Commits: e679411 T-1345: ui-iconographer picks a drawing by size; 9a39858 T-1345: record lane T-1345-t1345
- Check: 1 A catalogue entry can name several drawings under one ID, with exact sizes or a range, a stated i...: pass
- Check: 2 `--size` takes the drawing for that size and the proof names it and its limits: pass
- Check: 3 The test checks below, at and above each limit on path, line weight and filled detail, and is red...: pass
- Check: 4 A small example with two drawings differing in a filled detail, linked from `proof.md` and `grid-...: pass
- Check: 5 A catalogue without limits gives the same HTML byte for byte, and the Markings tests pass unchanged: pass
- Follow-up: note: plugins/design/skills/ui-iconographer/scripts/proof.mjs:168 the... -> notes.md
- Follow-up: decide: plugins/design/skills/ui-iconographer/scripts/type-specimen.mjs:85... -> notes.md
- Follow-up: note: plugins/design/skills/ui-iconographer/scripts/proof.mjs:62 an entry... -> notes.md
