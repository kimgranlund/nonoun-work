---
id: T-1272
issue: 636
title: "sdlc: one changelog file per change, joined at the release"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1272-t1272
worktree: ../nonoun-work.wt/T-1272-t1272
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Two changes no longer wait for each other because both edit `CHANGELOG.md`: each adds a file of its own, and the release joins them.

## Context
Maintainer decision 2026-12-21. This repository has a root `CHANGELOG.md` and one in some plugins (`plugins/design`, `plugins/context`), each with an Unreleased section and Added, Changed, Fixed and Removed groups. Entries already under Unreleased stay valid. `lanes.py` warns when two lanes claim the same changelog. The release steps are in `docs/references/`; find every place that tells an author to edit `CHANGELOG.md` or that reads it.

## Acceptance criteria
1. A change adds `changelog.d/<ticket or slug>.md` beside the changelog it belongs to, with the group and the text. One command writes it, one checks it, and one joins all of them.
2. Join puts each entry under its group in the version's section in a stable order, keeps entries that already stand under Unreleased, removes the files it joined, and changes nothing when it runs twice. It refuses an unknown group, an empty text, a changelog without an Unreleased section, and leaves everything as it was after a refusal.
3. Two branches that each add an entry merge in either order without a conflict, shown in a disposable repository.
4. Opt-in for other repositories by one line in `.sdlc/config`; without it nothing changes. This repository opts in, its author guidance and release steps say so, and its checks accept an entry in either place.
5. A pending entry is visible: the release step prints what it joined, and a leftover file after a release fails the check.
6. Each new rule has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
7. `python3 plugins/sdlc/scripts/check.py`, `python3 scripts/check-packaging.py` and `git diff --check` pass, and so does the selftest of every script the change touches; generated agent copies are regenerated; `CHANGELOG.md` names the change under Unreleased.

## Constraints
- Standard library only, Python 3.9. Disposable repositories and state folders only; never the live gate queue.
- Changed role text stays as short as it is now: replace a sentence before adding one.
- Files: `plugins/sdlc/**`, `.sdlc/config`, `scripts/**`, `docs/references/**`, `AGENTS.md`, `plugins/*/AGENTS.md`, `CHANGELOG.md`, `plugins/*/CHANGELOG.md`

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: 11a70f156a0a
- Changed: see commits
- Commits: 96f7a58 T-1272: a case for every rule of the changelog script; f2f7599 T-1272: record lane T-1272-t1272
- Check: 1 One entry file per change beside its changelog, with one command each to write, check and join: pass
- Check: 2 Join order, groups, kept Unreleased entries, removal, idempotence and refusals that leave the tre...: pass
- Check: 3 Two branches that each add an entry merge in either order without a conflict: pass
- Check: 4 Opt-in by one config line, with this repository opted in and guidance, release steps and checks t...: pass
- Check: 5 The release step prints what it joined, and a leftover file fails the check: pass
- Check: 6 Each new rule has a case that fails when the rule is removed: pass
- Check: 7 `check.py`, `check-packaging.py`, `git diff --check`, selftests of touched scripts, regenerated c...: pass
- Follow-up: fix-now: plugins/sdlc/scripts/changelog.py:82 has no case -> notes.md
- Follow-up: note: plugins/sdlc/scripts/changelog.py:320 has no case for the path... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/changelog.py:81 temp file removal, :113 and... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/changelog.py:343 add T-3 when... -> notes.md
- Follow-up: note: 1272-solo-L2.md lists the cases added after try 2 by name only... -> notes.md
