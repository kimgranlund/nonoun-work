---
id: T-1215
issue: 550
title: "context: C5 Preserve capability evidence and enforce required tokens in atlas pages"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1215-t1215
worktree: ../nonoun-work.worktrees/T-1215-t1215
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Build the six-capability atlas with its evidence key and reject pages with missing, incorrect or unresolved design tokens.

## Context
Sources: #474, #475

The system-atlas assembler emits only the three fixed tables. Its checker validates selected declarations as encountered and strips variable references before inspecting colors. Pages can pass with missing evidence or unusable styling.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #474 From `plugins/context/skills/system-atlas` follow #474 Steps to reproduce with the Mermaid block and six inventory rows in `references/capability-maturity.md`. Inspect the inventory section of each successful build.
- #475 From `plugins/context/skills/system-atlas` run #475 Steps to reproduce on separate copies of the output of `python3 scripts/atlas_build.py assets/atlas.example.json page.html`.

## Expected
- #474 Keep the four-column machinery inventory and include all six capability rows, both evidence paths and one key when tags appear.
- #475 Require the `DESIGN.md` root token set and exact corner value. Identify unresolved references in page CSS.

## Actual
- #474 The diagram alone exited 0 without the key. Replacing `inventory` exited 2 with `inventory row 1 has 6 cells, must have 4`. Separate `capabilities` exited 0 with one inventory table and no `releases/2.3.0.json`.
- #475 `atlas_check.py` exited 0 for the original, deleted hue, deleted control radius, bevel corner and `--ikn` typo. Hue 222 exited 1 and named `--hue`.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #474 Run `python3 -B plugins/context/skills/system-atlas/scripts/test_atlas_renderer.py CapabilityTests`. Assert C1–C6 match the example by ID, tags, paths and kind. Check one key with tags and none on the original page. After the documented downgrade, C1 shows `[IMPL][SIM]` in table and diagram, the finding names missing release evidence, no C1 shipped tag remains and C2–C6 stay unchanged.
- [ ] #475 Run `python3 -B plugins/context/skills/system-atlas/scripts/test_atlas_renderer.py TokenTests`. Expect checker exit 1 naming `--hue`, `--r-control`, `--corner` or `--ikn` for each independent mutation, 1 for hue 222 and 0 for the original.

## Implementation plan

### Step 1: Carry capability evidence through assembly
level: L2

#### Do
For #474 document optional six-cell `capabilities` rows in `SKILL.md` step 5 and `references/capability-maturity.md`. In `scripts/atlas_build.py` validate rows separately and render escaped cells plus the seven-tag key inside inventory using `.tablewrap`. Include the key for tagged diagrams alone. In `scripts/test_atlas_renderer.py` add `CapabilityTests` building temporary JSON from the sample, worked rows, diagram and findings, then change the C1 inputs per Removed release evidence and rebuild.

#### Verification
Run `python3 -B plugins/context/skills/system-atlas/scripts/test_atlas_renderer.py CapabilityTests`. Check both builds by ID, one inventory key even with multiple tags, no key for the untagged sample and refusal of a five-cell capability row.

### Step 2: Check root declarations and references together
level: L2

#### Do
For #475 update `scripts/atlas_check.py` to collect unconditional `:root` tokens, compare with the required names in `DESIGN.md`, and enforce `--corner` as `superellipse(1.8)`. Resolve page and inline `var()` uses against declarations before scrubbing values, allowing forward references. Add `TokenTests` to `scripts/test_atlas_renderer.py` using fresh HTML copies and checker subprocesses for the mutations and controls.

#### Verification
Run `python3 -B plugins/context/skills/system-atlas/scripts/test_atlas_renderer.py`. Confirm the original and valid forward references pass, all five invalid variants name the affected token and existing renderer checks still pass.

## Constraints
Limit changes to `plugins/context/skills/system-atlas`. Preserve Python 3.9 stdlib support, existing table headers, pinned renderer and offline builds. Authors supply evidence and update claims. The builder need not inspect release artifacts.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3e4b83b43cc0
- Changed: see commits
- Commits: 87f39a4 T-1215: system-atlas keeps capability evidence and requires its page tokens; 75449dd T-1215: record lane T-1215-t1215
- Check: 1 (#474) CapabilityTests: pass
- Check: 2 (#475) TokenTests: pass
- Check: 3 (step verification) full renderer suite: pass
- Follow-up: note: .sdlc/runtime/tasks/1215-sweep-c5-system-atlas/1215-solo-L2.md says... -> notes.md
- Follow-up: note: the builder's extra rules repeated ids, tags outside the legend go... -> notes.md
