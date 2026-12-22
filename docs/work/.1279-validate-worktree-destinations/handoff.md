---
id: T-1279
issue: 648
title: "bug: sdlc: Validate migration ownership and worktree destinations"
type: bug             # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P1         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-22
claimed_by: nonoun-author 2026-12-22
branch: lane/T-1279-t1279
worktree: ../nonoun-work.wt/T-1279-t1279
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
budget_usd: 60
---

## Goal

Move only positively identified managed trees. Resolve the same safe destination for migration, probe and open, including configured roots and explicit paths.

## Context

Follow-up to #595 (T-1254). Reproduced on v1.0.84, reviewed against ed3a48b. In `plugins/sdlc/scripts/` inspect `migrate-worktrees.sh` root selection, runner detection and move loop, `wtroot.py` root resolution and `lanes.py` locate. A folder name alone cannot establish ownership. #651 (T-1282) builds on this resolver to check task identity.

## Repro

1. In an isolated `lanes.Fixture` with a committed main, run `git worktree add -b manual ../repo.worktrees/tmp/notes-2147483646/w` without SDLC metadata. Run migration preview and `bash "$scripts/migrate-worktrees.sh" --apply` from that fixture. Repeat with a malformed ownership record containing `{}`.
2. In a new fixture open `picker --agent codex --path ../repo.worktrees/inner/picker`, commit work and merge the branch. Set `lanes_root: ../special` in `.sdlc/config`. Compare probe's root with migration's planned and applied destination.
3. Repeat with the default root and `../repo.wt/inner` a symlink to an empty sibling inside the sandbox. Separately try `open alternate --agent codex --path ../repo.wt/redirect/alternate` with `redirect` a similar symlink.

## Expected

Leave manual and uncertain trees alone. Respect project overrides. Refuse redirected destinations before making directories, writing records, creating branches or moving trees.

## Actual

Migration moved a manual runner-shaped checkout, ignored the configured root and followed an intermediate symlink. Explicit open also created a checkout through a redirected parent.

## Acceptance criteria

- [ ] `bash plugins/sdlc/scripts/migrate-worktrees.sh --selftest` keeps the manual and malformed fixtures at their original paths in preview and apply. Valid managed, idle legacy examples still move once. Removing the ownership check must make the manual fixture fail.
- [ ] `python3 plugins/sdlc/scripts/wtroot.py selftest` and the migration selftest agree on the configured root, retaining the relative suffix `inner/picker`. Bypassing the override must fail the fixture. Preserve the default and documented project layouts.
- [ ] The migration selftest and `python3 plugins/sdlc/scripts/lanes.py selftest --shard 3/4` cover redirected intermediate parents in migration and explicit probe/open, including a swap between preview and apply. The sibling stays empty and refs, registrations and lane records remain unchanged. Bypassing parent checks must fail. Run `python3 plugins/sdlc/scripts/lanes.py selftest --shard 4/4` for legitimate explicit paths.

## Implementation plan

1. **L2 · Unify destination resolution.** Route migration and creation through the project-aware resolver. Preserve supported manual overrides, legacy sources and bare layouts. Validate existing physical parent components and collisions before any write, including for explicit paths.
2. **L3 · Establish ownership before moving.** Match valid metadata or documented runner evidence to the repository and Git registration. Treat missing, malformed or inconsistent evidence as a keep. Repeat ownership, inactivity and destination checks immediately before the Git move. Report concrete keep reasons in preview and apply.
3. **L2 · Exercise the migration boundary.** Add the fixtures above to the local selftests and update the worktree reference with the effective-root precedence and safe refusal behavior. Verify repeat runs are idempotent.

Use private local Git fixtures, isolated HOME and TMPDIR and a stubbed gh. Keep all symlink targets inside the disposable fixture. No real project migration.

## Outcome

2026-12-22 · lane: full L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 4d464aa71997
- Changed: see commits
- Commits: 9ed7283 T-1279: name the move guard apart from T-1278's; cad1798 T-1279: migrate and open only owned, unredirected destinations
- Check: 1 `bash plugins/sdlc/scripts/migrate-worktrees.sh --selftest` keeps the manual and malformed fixtur...: pass
- Check: 2 `python3 plugins/sdlc/scripts/wtroot.py selftest` and the migration selftest agree on the configu...: pass
- Check: 3 The migration selftest and `python3 plugins/sdlc/scripts/lanes.py selftest --shard 3/4` cover red...: pass
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:2758 a configured lanes_root: or... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/migrate-worktrees.sh:15 an unmarked run.sh... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/migrate-worktrees.sh:500 the migration... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:8039 shard 1/4 all mutants and shard... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.sh:154 the builder's check.sh --changed... -> notes.md
- Follow-up: decide: ../../../.claude/plugins/cache/nonoun-work/sdlc/1.12.1/hooks/block-... -> notes.md
