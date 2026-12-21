---
id: T-1222
issue: 557
title: "dev-tools: D6 Verify dev-tools targets before cleanup and require complete local checks"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1222-t1222
worktree: ../nonoun-work.worktrees/T-1222-t1222
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Keep cleanup limited to approved, verified targets and base verification results on the files and workers actually checked.

## Context
Sources: #484, #485, #486, #487

The sweep and branch guide can authorize cleanup using the wrong target. The verification ladder and isolation fixture can report success with a missing asset or missing observations. Each fix stays local to its skill.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #484 Follow #484 Steps to reproduce with fresh offline Chromium contexts. Add `docs/guide.html` with `<img src="mark.svg">` and inline `background:url(inline.svg)`, both SVGs in `docs/`.
- #485 Run the mocked Python block in #485 Steps to reproduce from `plugins/dev-tools/skills/port-zombie-sweep`. Compare both snapshots with the bulk action in section 3 of `SKILL.md`.
- #486 Run #486 Steps to reproduce from `plugins/dev-tools/skills/flaky-gates`. For the early fault, instead fail only worker 0 opening `w0/result.txt` for writing in the same isolated leg and bound the probe.
- #487 Follow #487 Steps to reproduce in a temporary repo with a local filesystem origin. After deletion recreate `feature` with `git branch --no-track feature origin/feature`, fast-forward source main to feature and compare ancestry before and after fetching.

## Expected
- #484 Resolve relative references from their effective document or stylesheet URL, then check delivery boundaries independently.
- #485 Keep discovery read-only. Revalidate only explicitly selected process identities immediately before cleanup and skip every uncertain match.
- #486 Require one completed observation per worker. Report infrastructure failure before any causal verdict when a worker errors, times out or supplies no result.
- #487 Verify the intended current integration ref before removing either worktree or branch. Explain Git’s separate upstream and HEAD checks.

## Actual
- #484 V1 resolves from the bundle root. Chromium 159 requested `styles/tile.svg` in both copies, returning 200 with the asset beside the stylesheet and ERR_FILE_NOT_FOUND with it only at root. Both guide assets loaded from `docs/`.
- #485 The list grew from `91001` to `91001 91002 91003`. Parent 1 alone meets the threshold even with root or unknown cwd. The guide pipes a new scan into cleanup. Live-parent 91004 stayed out.
- #486 The read fault printed `0 4` and diagnosed shared mutable output. The early fault left three peers waiting at the write barrier after one second. Manual barrier abort still produced exit 0. The original SamePattern tests passed.
- #487 On Git 2.56, ancestry against origin/main exited 1 both times. Normal deletion switched from 1 to 0 after tracking origin/feature. After source integration, ancestry changed from 1 to 0 on fetch while nontracking deletion still refused until HEAD advanced.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #484 Inspect `rg -n 'V1 Local|V3 Representative|tile.svg|docs/guide' plugins/dev-tools/skills/closed-loop-run/references/verification-ladder.md` against #484. V1 accepts the stylesheet sibling and nested guide assets, rejects the root-only tile and an existing file outside the delivery tree. V3 still logs relocated runtime and frame requests and fails on missing or outside reads.
- [ ] #485 Run `python3 -B plugins/dev-tools/skills/port-zombie-sweep/scripts/test_sweep.py`. Only unchanged, approved 91001 survives the second snapshot. Exclude 91002–91004, a new eligible but unselected listener and any vanished, replaced, unrelated or unverifiable selection. Assert zero signals.
- [ ] #486 Run `python3 -B plugins/dev-tools/skills/flaky-gates/scripts/test_fixtures.py SamePattern`. Four read errors, an early write failure and a missing worker result must each terminate within the test deadline with nonzero fixture status and no causal diagnosis. Preserve the clean fixture verdicts and red quiet regression control.
- [ ] #487 Inspect `rg -n 'Remove:|fetch|merge-base|upstream|branch -d' plugins/dev-tools/skills/git-bare-repo-setup/SKILL.md` and replay #487 locally. Both unmerged cases and stale, missing or uncertain targets must stop before removal. Only after a successful refresh and `git merge-base --is-ancestor feature origin/main` exiting 0 can cleanup proceed. A refusal by Git still stops deletion.

## Implementation plan

### Step 1: Bind listener review to approved identities
level: L2

#### Do
For #485 extract a shared eligibility check for grouped, individual and list output in `plugins/dev-tools/skills/port-zombie-sweep/scripts/sweep.py`. Keep ambiguous services review-only. Add a read-only recheck of selected snapshot records using PID, stable start time, owner, command, cwd and listening ports. In `plugins/dev-tools/skills/port-zombie-sweep/SKILL.md` replace bulk rescans, stale PID lists and automatic escalation with explicit selection and immediate revalidation before any action. Create `scripts/test_sweep.py` beside the script using #485’s mocked process replies plus start times, changed identities and a signal spy.

#### Verification
Run `python3 -B plugins/dev-tools/skills/port-zombie-sweep/scripts/test_sweep.py`. Unchanged 91001 passes alone. A reused PID with a different start time fails even if its port matches. No real process queries or signals.

### Step 2: Reject incomplete isolation experiments
level: L2

#### Do
For #486 update `plugins/dev-tools/skills/flaky-gates/scripts/same_pattern.py` to record one result per worker, distinguish failed assertions from worker errors, abort peer barriers on exceptions and bound waits and joins. Stop before diagnosis on errors, missing results or unfinished threads. Extend `SamePattern` in adjacent `test_fixtures.py` with timeout-bounded subprocesses injecting the two file faults and a missing result.

#### Verification
Run `python3 -B plugins/dev-tools/skills/flaky-gates/scripts/test_fixtures.py SamePattern`. Faults terminate without a shared-output verdict. The successful text and JSON controls still pass, including pressure, readiness and regression.

### Step 3: Correct the reference used by each guide
level: L2

#### Do
Under `plugins/dev-tools/skills/`, update `closed-loop-run/references/verification-ladder.md` for #484 with both tile placements and the nested guide. Use the document base for markup and inline styles and the stylesheet URL for external CSS. Check canonical containment, existence and fragments separately. In `git-bare-repo-setup/SKILL.md` for #487 gate daily removal on refreshing the named integration ref and proving ancestry. Correct pitfall 1 to describe the configured upstream and HEAD fallback. Keep worktree safety checks and stop on refusal without forcing.

#### Verification
Run `rg -n 'tile.svg|docs/guide|V3 Representative|merge-base|upstream' plugins/dev-tools/skills/{closed-loop-run/references/verification-ladder.md,git-bare-repo-setup/SKILL.md}`. Compare with the #484 and #487 fixtures above. Only the owner-relative tile succeeds and tracking a feature’s own upstream never proves integration.

## Constraints
Use disposable offline fixtures and mocked process data only. Keep the sweep read-only and retain the existing successful fixture output. Run `python3 -B scripts/check-packaging.py` and `git diff --check` locally.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 3d8f7ff53a0f
- Changed: see commits
- Commits: 90525bf T-1222: dev-tools checks targets before cleanup and requires complete local checks; 9e6bb67 T-1222: record lane T-1222-t1222
- Check: 1 (#484) rg of verification-ladder.md for V1 Local, V3 Representative, tile.svg, docs/guide: pass
- Check: 2 (#485) `python3 -B plugins/dev-tools/skills/port-zombie-sweep/scripts/test_sweep.py`: pass
- Check: 3 (#486) `python3 -B plugins/dev-tools/skills/flaky-gates/scripts/test_fixtures.py SamePattern`: pass
- Check: 4 (#487) rg of git-bare-repo-setup/SKILL.md plus a local replay: pass
- Follow-up: decide: plugins/dev-tools/skills/port-zombie-sweep/scripts/owned_servers.py... -> notes.md
- Follow-up: decide: python3 -B scripts/check-packaging.py PASS and git diff --check... -> notes.md
