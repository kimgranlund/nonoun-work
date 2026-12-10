---
id: T-0958
title: "Release runbook in docs/references and a drift sweep"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-10
claimed_by: nonoun-author 2026-12-10
branch: lane/T-0958-t0958
worktree: ../nonoun-work.worktrees/T-0958-t0958
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Cutting a release follows one written runbook, and the public files carry no stale names or counts.

## Intent
- Do:
- First, confirm each finding below still holds on current main (the maintainer warns much may be stale after recent work). Drop any finding that no longer holds and say so in the report with the command that showed it; if none holds, report `already-fixed` with that evidence and change nothing.
  1. Write `docs/references/release.md`: the steps this repo uses to cut a marketplace release, taken from the last release commits (`git show --stat` of the `release 1.0.2x` commits, `docs/reports/2026-12-10-release-1-0-31.md`): bump both manifests of each changed plugin; root `CHANGELOG.md` section and `plugins/context/CHANGELOG.md` when context changes; `docs/README.md` index line; dated report from the previous one; `codex_roles.py generate` then `--check`; `scripts/check-packaging.py`; `docs_check.py`; commit; full `check.sh` and `.sdlc/runtime/check-last.json` (tier full, every job rc 0 on the release sha); fill the report and commit; `git tag -a v1.0.N`; push main and the tag, then `git push origin main:wip/main --force-with-lease`; `gh run watch` on `release-check.yml`. Say that tagging and pushing need the maintainer's request. Add a "Cut a release" row to the root `AGENTS.md` "Read for the task" table and an index line in `docs/README.md`.
  2. Drift sweep, fixing each that still holds: root `README.md` install line naming `sdlc-lite`; `plugins/context/CHANGELOG.md` has no 0.9.0 section (0.9.0 shipped in marketplace 1.0.23; see root CHANGELOG and `docs/reports/2026-12-03-release-1-0-23.md`); `plugins/brand-design/README.md` calling a script "~160-line" (now about 460 lines); `claude plugin validate .`'s advisory that `plugins/brand-design/README.md` lacks a marketplace install line.
- Non-goals: no version bump; no new release; no change to scripts.
- Done when: the criteria pass.

## Acceptance criteria
- `test -f docs/references/release.md`; `grep -q 'release.md' AGENTS.md docs/README.md` exits 0; the runbook names `codex_roles.py`, `check.sh`, `git tag -a` and `release-check.yml`.
- `grep -n 'sdlc-lite' README.md` prints nothing; `grep -n '^## \[0.9.0\]' plugins/context/CHANGELOG.md` prints one line.
- `python3 scripts/check-packaging.py` exits 0; `python3 plugins/sdlc/scripts/docs_check.py` reports 0 errors; `git diff --check` is clean.

## Constraints
- No em dashes. Do not edit `docs/reports/`.

## Outcome

2026-12-10 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 568845d333e6
- Changed: see commits
- Commits: 803fda8 T-0958: release runbook, README install path, context 0.9.0 changelog, brand-design README install and line count; 816e09e T-0958: record lane T-0958-t0958
- Check: 1 runbook exists, linked from AGENTS.md and docs/README.md, names codex_roles.py, check.sh, git tag...: pass
- Check: 2 no sdlc-lite in README.md, one 0.9.0 heading in context CHANGELOG: pass
- Check: 3 packaging, docs_check, diff check: pass
