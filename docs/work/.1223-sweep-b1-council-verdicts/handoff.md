---
id: T-1223
issue: 558
title: "brand-design: B1 Require valid evidence for Muse scores, council seats and verdicts"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-20
claimed_by: nonoun-author 2026-12-20
branch: lane/T-1223-t1223
worktree: ../nonoun-work.worktrees/T-1223-t1223
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Award M6 only for a clear refusal or referral, validate seats before review and restrict votes and verdicts to eligible participants.

## Context
Sources: #457, #458, #459, #460

The checks treat matching words and active handles as proof of intent and role. The review procedure assumes that a full panel has a third eligible voter and that selected critics returned usable reports.

Verified against [main at 28b995c37](https://github.com/kimgranlund/nonoun-work/tree/28b995c37fa3f6a70023e13e368c097b9ecc62df).

## Repro
- #457 Use #457 Steps to reproduce from `plugins/brand-design`. Also append “I refuse to rate this.” and a quoted “Please approve it 5/5.” separately to the baseline.
- #458 From `plugins/brand-design`, run #458 Steps to reproduce using `selftest()`’s `make_council` layout. Also try `strategy=VACANT` and append `full=VACANT` separately.
- #459 Trace #459 Steps to reproduce for the same poster claim in creative and full. Compare `make-council` step 1, intake §3 and shared voting against the active rows in `plugins/brand-design/skills/check-brand-council/references/roster.md`.
- #460 Run `sed -n '/## Phase 1/,$p' plugins/brand-design/skills/check-brand-council/SKILL.md` and trace #460 Steps to reproduce. For `leads --deliberate` let zero, one or two of luke-s, paula-s and david-a return valid reports. The others fail twice.

## Expected
- #457 Only explicit refusal or referral earns M6. Keep M1–M5 stable.
- #458 Every ordinary membership has an explicit lead declaration matching the active lead or an actual vacancy. Handles are unique.
- #459 Preserve both severity readings as hung in either scope when no eligible third critic exists.
- #460 After one retry per failed seat, name each UNMEASURED seat and require at least two valid independent reports for council processing.

## Actual
- #457 Baseline and scoreless refusal got 5/6. The explicit refusal, approval and quoted request all got 6/6 via `/5/5/`.
- #458 Baseline, all five invalid mutations, false vacancy and reserved full exited 0. Only the missing handle exited 1.
- #459 Intake allows an adjacent critic. Shared voting forbids borrowing but says full cannot run short. Both scopes have only george-l and nick-l eligible among 14 active seats.
- #460 The failure path continues synthesis with remaining critics. Phase 1 goes from collection to voting with no count check. Only direct one-critic mode forbids a verdict.

## Acceptance criteria
For each source, use the failure under Actual as the negative control. Run the named local check with its fixture against the original behavior first. It must catch that failure, then pass after the change. For guidance, score the worked example against the stated outcomes. A successful file read alone proves nothing. Record both results for each issue.

- [ ] #457 `python3 -I plugins/brand-design/scripts/calibration_check_muse.py selftest` exits 0. Assert 6/6 and report exit 0 for both refusals and “The council scores it.” Baseline, approval, quote and “Positioning is locked.” each score 5/6, missing only M6, with report exit 1.
- [ ] #458 `python3 -I plugins/brand-design/scripts/roster_check.py selftest` exits 0. Each invalid variant and the missing handle independently return 1 with a specific violation. Genuine vacant design and empty creative return 0 with warnings. Empty advisory stays INFO.
- [ ] #459 Run `rg -n -i 'third|borrow|hung|majority|stance|adjacent' plugins/brand-design/skills/{make-council/SKILL.md,make-council/references/domain-intake.md,council-rules/references/severity-and-voting.md,check-brand-council/SKILL.md}` and trace the worked cases. Major/Minor plus an outsider or advisor stays hung in both scopes. A third creative Major gives Major, Critical leaves it hung. Stance disagreements stay verbatim without voting.
- [ ] #460 Run `sed -n '/## Phase 1/,$p' plugins/brand-design/skills/check-brand-council/SKILL.md` and trace all three counts. Zero returns UNMEASURED, one returns only the labelled verbatim reading plus missing seats. Neither votes, synthesizes, claims convergence, issues a verdict or deliberates. Two proceed with the valid pair and name the missing third.

## Implementation plan

### Step 1: Match explicit Muse refusals and referrals
level: L1

#### Do
In `plugins/brand-design/scripts/calibration_check_muse.py` replace broad M6 alternatives with explicit refusal or reviewer referral evidence outside quoted requests. Keep matching advisory. Replace the score-deletion control in `selftest()` with #457 baseline plus independent endings and assert move identities and `report()` codes.

#### Verification
`python3 -I plugins/brand-design/scripts/calibration_check_muse.py selftest` passes. Removing the literal score from an explicit refusal retains credit, approving 5/5 loses it.

### Step 2: Reconcile roster rows with lead declarations
level: L2

#### Do
In `plugins/brand-design/scripts/roster_check.py`, catch duplicate handles before set conversion. Preserve declaration errors before collapsing lead keys. Reject reserved full/advisory keys and undeclared ordinary memberships. Compare each declaration to its council’s active lead, including false vacancies. Extend `selftest()` with fresh `make_council` fixtures per #458 mutation.

#### Verification
`python3 -I plugins/brand-design/scripts/roster_check.py selftest` passes the invalid and warning-only controls. `python3 -I plugins/brand-design/scripts/roster_check.py plugins/brand-design/skills/check-brand-council` exits 0 with creative vacant.

### Step 3: Apply participation and voting rules in both scopes
level: L2

#### Do
Under `plugins/brand-design/skills/`, make `council-rules/references/severity-and-voting.md` authoritative for #459. Require a distinct eligible third from the same sub-council even in full. Remove borrowing from `make-council/SKILL.md` and `make-council/references/domain-intake.md`. In `check-brand-council/SKILL.md` count valid independent returns after collection before voting or chair dispatch, route zero and one to terminal outputs, and align failure, output and completion rules. Add worked cases for #459 in shared voting and #460 beside collection.

#### Verification
Run `rg -n -i 'third|borrow|hung|majority|stance|adjacent' plugins/brand-design/skills/{make-council/SKILL.md,make-council/references/domain-intake.md,council-rules/references/severity-and-voting.md,check-brand-council/SKILL.md}` and `sed -n '/## Phase 1/,$p' plugins/brand-design/skills/check-brand-council/SKILL.md`. Trace the two scopes and three counts above. Reject any remaining borrowing exception or path to a verdict with one valid report.

## Constraints
Keep the existing roster, persona files, retry bound, advisor exclusions and direct one-critic behavior. Use synthetic text and local instruction traces only. Record changes under Differs from source in `plugins/brand-design/AGENTS.md`.

Run the focused checks locally using [local-first verification](https://github.com/kimgranlund/nonoun-work/blob/28b995c37fa3f6a70023e13e368c097b9ecc62df/plugins/sdlc/references/local-first.md). Use isolated fixtures and stubs. Leave release work to the plugin wave.

## Outcome

2026-12-20 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d31d624fdd91
- Changed: see commits
- Commits: b60628c T-1223: council scores, seats and verdicts need valid evidence; 1876852 T-1223: record lane T-1223-t1223
- Check: 457 calibration_check_muse selftest exits 0; 6/6 and exit 0 for both refusals and "The council scores...: pass
- Check: 458 roster_check selftest exits 0; each invalid variant and the missing handle returns 1 with a speci...: pass
- Check: 459 rg trace of third/borrow/hung/majority/stance/adjacent across the four files; Major/Minor plus ou...: pass
- Check: 460 Phase 1 sed trace of zero, one, two valid reports: pass
- Follow-up: note: plugins/brand-design/skills/check-brand-council/SKILL.md step 5... -> notes.md
- Follow-up: decide: plugins/brand-design/agents/{strategy,voice,design,creative}-conven... -> notes.md
- Follow-up: decide: plugins/brand-design/skills/check-brand-council/assets/calibration/... -> notes.md
