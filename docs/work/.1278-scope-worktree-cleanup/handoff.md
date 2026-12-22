---
id: T-1278
issue: 647
title: "bug: sdlc: Protect foreign and detached worktrees during cleanup"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1278-t1278
worktree: ../nonoun-work.wt/T-1278-t1278
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 60
---

## Goal

Limit cleanup to idle, owned checkouts in the current repository. Preserve the actual checked-out work even if the lane record points at a merged branch.

## Context

Follow-up to #595 (T-1254) and #618. Reproduced on v1.0.84, reviewed against ed3a48b. In `plugins/sdlc/scripts/`, `lanes.py` sweep calls `wtroot.py` sweep across repository keys. Lane retirement can use the recorded branch after the checkout changes. A path claim is separate from a ticket claim. This ticket covers eligibility and ownership. The companion merge-evidence ticket #650 (T-1281) covers proof of integration.

## Repro

1. In a private temporary sandbox set HOME, TMPDIR and Python's `tempfile.tempdir` to the sandbox, isolate Git config and stub `gh` to print `[]`. Create two `lanes.Fixture` repositories A and B. Assert `d = wtroot.scratch_root(b.top) / 'expired'` is inside the sandbox. Run `wtroot.mark(d, 2147483646, now=1)` with a confirmed dead PID. In B run `git worktree add --detach --lock "$d/w" HEAD` and edit its README. Run `a.lanes('sweep','--apply')`.
2. In a fresh fixture run `leaf, tree, branch = t.open('picker', None, '--agent', 'codex')`, `t.work(tree)`, `t.merge(branch)`. Detach HEAD in tree, commit a unique file, record its SHA and call `t.lanes('close', leaf)`. Inspect `git for-each-ref --contains <sha>`. Repeat with a detached HEAD at the merged SHA and sweep.
3. In another merged fixture call `lanes.claim_paths(leaf, ['README'], cwd=str(t.top))` and sweep while the claim is fresh.

## Expected

Keep and explain every foreign, detached, mismatched or active checkout. Revalidate at mutation time. Permit ordinary retirement of a verified idle merged lane.

## Actual

A removed B's dirty locked tree and left its Git registration. Close removed the detached tree, leaving no ref containing its new commit. Sweep also removed a same-tip detached tree and released a fresh path claim.

## Acceptance criteria

Run from the repo root. Each regression must fail with its corresponding guard removed.

- [ ] `python3 plugins/sdlc/scripts/wtroot.py owner-selftest` exercises A and B through cleanup. B's registration, lock and edited bytes survive. An expired owned empty scratch fixture can still be collected. Include a protected checkout under the current repo key.
- [ ] `python3 plugins/sdlc/scripts/lanes.py selftest --shard 3/4` covers both detached cases, a switched branch and an identity change after inspection. Preview and apply keep unsafe work, its refs and records. A detach immediately before removal must stop it.
- [ ] The same lane checks preserve an active path claim during unattended sweep and retain existing locked, dirty, ignored-file and live-owner protections. Verify that a clean, idle, merged lane closes once, keeps its branch by default and a repeat sweep is a no-op.

## Implementation plan

1. **L2 · Scope scratch collection.** In `wtroot.py` sweep and its `lanes.py` caller, derive the repository key from the current common Git directory. Require positive ownership and inactivity. Never recursively remove a container that could hold a registered or uncertain checkout. Use normal Git removal for eligible trees.
2. **L3 · Check live checkout identity.** Share one keep decision across preview, sweep, close and finish. Compare registration, physical path, repository, owner, symbolic HEAD and exact tip with the intended lane. Recheck safety and claims under the existing lifecycle lock just before mutation. Only release authorized claims after successful retirement.
3. **L2 · Prove both outcomes.** Add the fixtures above to the existing ownership and close/claims cases. Assert disk, Git and claim state as well as exit status. Document keep reasons and explicit close versus automatic claim handling in the worktree reference.

Use only disposable local repositories, isolated scratch storage and stubbed services. Never run the destructive reproductions against a real project.

## Outcome

2026-12-22 · lane: full L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: d5ac4b2104ab
- Changed: see commits
- Commits: e952ccd T-1278: one skip record, lane solo; 4743c0d T-1278: cleanup keeps foreign, detached, mismatched and claimed worktrees; 22d5177 T-1278: record lane T-1278-t1278
- Check: 1 `python3 plugins/sdlc/scripts/wtroot.py owner-selftest` exercises A and B through cleanup; B's re...: pass
- Check: 2 `python3 plugins/sdlc/scripts/lanes.py selftest --shard 3/4` covers both detached cases, a switch...: pass
- Check: 3 The same lane checks preserve an active path claim during unattended sweep and retain the locked,...: pass
- Follow-up: fix-now: plugins/sdlc/scripts/wtroot.py:59 the module docstring still says... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:1509 by reading lines 1509 to 1518... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/dispatch.py:1636 sweep_tmp drops the new kept... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/dispatch.py:1667 remove_tmp and... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/wtroot.py:304 the locked and edited reasons... -> notes.md
- Follow-up: decide: ../../../.claude/plugins/cache/nonoun-work/sdlc/1.12.1/hooks/block-... -> notes.md
- Follow-up: note: not run here: check.sh --changed the builder reports 1297 s, over... -> notes.md
