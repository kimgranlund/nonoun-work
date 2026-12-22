---
id: T-1281
issue: 650
title: "bug: sdlc: Require exact tip evidence before retiring a lane"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: [T-1278]    # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1281-t1281
worktree: ../nonoun-work.wt/T-1281-t1281
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 60
---

## Goal

Keep the checkout and branch unless the exact current tip is proven integrated into the intended target.

## Context

Follow-up to #595 (T-1254). Depends on #647 (T-1278) because both change retirement eligibility and the final checks before mutation. Reuse its checkout identity checks. In `plugins/sdlc/scripts/lanes.py`, trace `landed`, content comparisons, `evaluate` and `retire_branch`. The existing `case_retire_evidence` treats an unverified local squash as sufficient. Reproduced on v1.0.84, reviewed against ed3a48b.

## Repro

1. Use two independent disposable `lanes.Fixture` repos with old fixture commits, a private TMPDIR and `gh` stubbed to return `[]`. In each run `leaf, tree, branch = t.open('picker', None, '--agent', 'codex')`.
2. In A add a file containing `data` on the lane using `git add --chmod=+x file` and commit. Independently commit the same bytes on main without executable mode. Verify modes 100755 and 100644 via `git ls-tree`.
3. In B run `t.work(tree)`, `t.merge(branch, squash=True)` and `t.commit('after squash', cwd=tree)` to add an empty commit. In both cases verify the lane tip is not an ancestor of main. Preview, then run `t.lanes('sweep','--apply','--delete-branches')` and check the tree and local branch explicitly.

## Expected

Keep both lanes with a precise reason. Content similarity may inform diagnostics. Destructive retirement requires ancestry or trusted merge evidence for this exact repository, source tip and target.

## Actual

Sweep removed both trees and local branches. Archive refs remained. Matching blob bytes missed the mode difference and matching trees missed the new commit.

## Acceptance criteria

Use `python3 plugins/sdlc/scripts/lanes.py selftest --shard 3/4` for each case, checking both preview and resulting Git and disk state.

- [ ] Both reproductions keep the tree, lane record and original branch SHA with deletion requested. A same-tree local squash without independent evidence also stays. Restoring content-only eligibility fails the tests.
- [ ] An ancestor and a verified squash or rebase with matching repository, exact head and target qualify if all other safeguards pass. Missing evidence, an unavailable lookup, another repository, a different target and a later empty commit each keep the lane when ancestry fails. Disable the exact-head check to prove the stale case turns red.
- [ ] Changing the source or target after evaluation prevents stale retirement. Keep branches by default. Only explicitly requested, eligible local branches can be deleted. Verify remote refs are unchanged and normal close and finish retain their protections.

## Implementation plan

1. **L2 · Specify the evidence table.** Extend `case_retire_evidence`, apply and race fixtures. Split the former equal-squash positive into a verified positive and an unsupported keep. Assert reason and state, including file mode and SHA.
2. **L3 · Gate retirement on evidence.** Separate diagnostic equality from authorization. Accept ancestry or a trusted integration record tied to the current repo, source ref and SHA, and intended target. Resolve again before tree removal and local branch deletion within the safeguards from #647. On uncertainty preserve work and report why.
3. **L2 · Align callers and guidance.** Check sweep, close, finish and any shared migration callers. Update `worktrees.md`, test expectations and mutation checks. Run the lifecycle shard and `python3 plugins/sdlc/scripts/lanes.py selftest --shard 1/4` for the negative controls.

Use local fixtures and canned PR data only. No real cleanup, network requests, CI or remote branch operations.

## Outcome

2026-12-22 · lane: full L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 83991bd85096
- Changed: see commits
- Commits: f5f496a T-1281: with several repositories and no upstream, no pull request counts; 56a76cd T-1281: retire a lane only on exact evidence of its tip
- Check: 1 Both reproductions keep the tree, lane record and original branch SHA with deletion requested; a ...: pass
- Check: 2 An ancestor and a verified squash or rebase with matching repository, exact head and target quali...: pass
- Check: 3 Changing the source or target after evaluation prevents stale retirement; branches are kept by de...: pass
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:789 a local target that tracks no... -> notes.md
- Follow-up: note: docs/specs/sdlc/lane-lifecycle.md:128 the row 10 line still reads... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:1306 the # APPLY-RECHECK marker has... -> notes.md
- Follow-up: note: the full mutants shard selftest --shard 1/4 and check.sh --changed... -> notes.md
