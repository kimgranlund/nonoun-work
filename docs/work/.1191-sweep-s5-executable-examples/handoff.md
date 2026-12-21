---
id: T-1191
issue: 526
title: "sdlc: S5 Check anchor examples and verify release fixtures against installed behavior"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1191-t1191
worktree: ../nonoun-work.worktrees/T-1191-t1191
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Make the anchor examples pass the published word minimum and demonstrate that the release fixture rejects ambiguous ZIPs and renders its build marker.

## Context
Sources: #516, #518, #519

The anchor table checks glyph coverage only. The release walkthrough checks extracted files and reads a script as text, so it loses duplicate names and misses runtime errors.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #516 From `plugins/sdlc`, run the Python snippet in #516 under Steps to reproduce. It scores each Example line cell for R-6.
- #518 Run #518 Steps to reproduce from `plugins/sdlc` with a fresh temporary directory and local offline Chromium. Compare the installed page with a copy containing `<body>` before `<script>`.
- #519 Run #519 Steps to reproduce from `plugins/sdlc`. In the generated project also duplicate the original `ui.js` and `manifest.json` separately and reverse the stale and current copies.

## Expected
- #516 Every example meets the minimum of four words after the glyph, or two for 👉.
- #518 The installed web page loads without exceptions and both markers equal the documented build ID.
- #519 Check raw ZIP names and multiplicity before extraction. Require every expected file and exactly one manifest, then independently verify content, entry and version.

## Actual
- #516 Rows 12, 15–18, 24 and 25 failed. `🟢 done` scored 1 and `🟢 T-0452 merged and closed` scored 0.
- #518 Check, pack, verify and install passed. Chromium raised `Cannot read properties of null (reading 'dataset')`. Only the global held `1.2.0+3d177b16`. The body-first control set both markers without errors.
- #519 Old-first, identical and duplicate-manifest archives verified as two files. Old-last failed only on bytes. The clean ZIP passed and a single stale file failed on bytes.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #516 Run `python3 plugins/sdlc/scripts/reply_lint.py selftest`. Require all 20 examples to match their anchors and score zero for R-6. `🟢 done` must still trigger R-6.
- [ ] #518 Run `python3 plugins/sdlc/scripts/release-fixture-selftest.py browser` with local Playwright and Chromium. Require no page errors and both markers equal to `1.2.0+3d177b16`. The original head script ordering must fail the same check.
- [ ] #519 Run `python3 plugins/sdlc/scripts/release-fixture-selftest.py archive`. Clean CLI and web pass. Reordered, identical and manifest duplicates, missing files or manifest and extras fail membership before extraction. Single stale bytes and wrong version fail their own checks.

## Implementation plan

### Step 1: Score every published anchor example
level: L1

#### Do
For #516 expand the seven short examples in `plugins/sdlc/references/visual-anchors.md` with a meaningful item and reason. Extend `plugins/sdlc/scripts/reply_lint.py` selftest to find the table by header, compare normalized rows to the closed set exactly once each, and score each final cell independently.

#### Verification
Run `python3 plugins/sdlc/scripts/reply_lint.py selftest`. Expect 20 passing rows and the existing R-6 negative case to stay red.

### Step 2: Check ZIP membership and exercise the installed web page
level: L2

#### Do
In `plugins/sdlc/skills/handoff-format/references/release-fixture.py`, compare `Counter` of raw ZIP names with release paths plus `manifest.json` before `extractall` (#519). Add `<body>` before the script (#518). Update section 2 and duplicate cases in `plugins/sdlc/skills/checking-rules/references/release-artifact.md`. Add `plugins/sdlc/scripts/release-fixture-selftest.py` with temporary `init`, `check-generated`, pack, verify and install. Mutate ZIPs with `zipfile` and spy on extraction for membership failures. Use offline Playwright on installed file URLs and on an old-order copy, collecting page errors before navigation. Regenerate the revision and hashes in `multi-target-release.md` beside the fixture after both edits.

#### Verification
Run `python3 plugins/sdlc/scripts/release-fixture-selftest.py archive && python3 plugins/sdlc/scripts/release-fixture-selftest.py browser`. Match fresh clean outputs to the walkthrough. Require rejection of every invalid archive by its named check and the broken page by the browser check.

## Constraints
Keep the anchor vocabulary and thresholds unchanged. Keep the release tool standard library only. Scope Playwright to the explicit local browser test. Distinguish simulated installs from observed Chromium behavior and leave untested hosts unverified.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: e3d4be154749
- Changed: see commits
- Commits: a80769e T-1191: score anchor examples and check release fixtures against installed behavior; 4bd25b4 T-1191: record lane T-1191-t1191
- Check: 1 #516 `python3 plugins/sdlc/scripts/reply_lint.py selftest`: pass
- Check: 2 #518 `python3 plugins/sdlc/scripts/release-fixture-selftest.py browser`: pass
- Check: 3 #519 `python3 plugins/sdlc/scripts/release-fixture-selftest.py archive`: pass
- Check: 4 Factory note: check.py and talk block: pass
- Follow-up: note: release-fixture-selftest.py is not a check.sh job builder... -> notes.md
- Follow-up: note: browser found Playwright through the npx offline cache; hosts... -> notes.md
