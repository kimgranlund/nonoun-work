---
id: T-1265
issue: 627
title: "context-system: the link check reports false stale paths after SDLC's Codex roles are installed"
type: bug             # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L2             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1265-t1265
worktree: ../nonoun-work.wt/T-1265-t1265
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal
Installing SDLC's roles in a repository does not change the result of `check_links.py` for the project's own files, and a stale path in a hand-written agent is still reported.

## Repro
From #621, with `CONTEXT` and `SDLC` as the two plugin roots, in an empty temporary folder:
```
git init -q
mkdir -p scripts .sdlc/runtime
touch scripts/example.py
git add scripts/example.py
printf '*\n' > .sdlc/runtime/.gitignore
python3 "$CONTEXT/skills/context-system/scripts/check_links.py" --root .
python3 "$SDLC/scripts/codex_roles.py" install "$PWD"
python3 "$CONTEXT/skills/context-system/scripts/check_links.py" --root .
```

## Expected
0 errors both times.

## Actual
0 errors, then 88, all from the generated and git-ignored TOML files.

## Context
`check_links.py` takes its path prefixes from the top-level folders and reads every text file under the root, ignored ones included. The installer writes a receipt (`.sdlc-managed.json`) and a `.gitignore` beside the files it makes. The Context plugin must also work without SDLC and outside Git, so a general rule is better than one that knows SDLC by name. Look at every caller: `check.py`, `check_move.py`, `validate_kos.py` and the documents that show the command.

## Acceptance criteria
1. The repro gives 0 errors before and after. The same holds for whatever SDLC installs for Claude Code in a project, if it installs files there.
2. In that repository a stale path in a hand-written agent beside the generated ones is reported, and so is one in a generated file that somebody edited, unless Git ignores that file; the report states the chosen rule and what it leaves unread.
3. No folder is skipped by its name alone, and a run says how many files it left out and why, without changing the exit code.
4. Outside a Git repository, or without Git, the check works as today.
5. Each rule has a case that fails when the rule is removed; the report lists the rule, the case and the red run.
6. `python3 -m unittest discover` over the skill's tests (or the runner the plugin's guidance names), `python3 scripts/check-packaging.py` and `git diff --check` pass; root and context `CHANGELOG.md` name the change under Unreleased.

## Constraints
- Standard library only, Python 3.9. Disposable repositories only.
- Files: `plugins/context/**`, `plugins/sdlc/**` only if the installer has to change, `CHANGELOG.md`

## Outcome

2026-12-21 · lane: solo L2 · verdict: closed by reason (delivered by the solo agent (level L2); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L2 (sonnet) · base: d71a83403bfe
- Changed: see commits
- Commits: db07068 T-1265: record lane T-1265-t1265
- Check: 1 The repro gives 0 errors before and after, and the same for what SDLC installs for Claude Code: pass
- Check: 2 Hand-written and edited generated files are reported unless Git ignores them, and the report stat...: pass
- Check: 3 No folder is skipped by its name alone, and the run counts what it left out without changing the ...: pass
- Check: 4 Outside a Git repository, or without Git, the check works as today: pass
- Check: 5 Each rule has a case that fails when the rule is removed, and the report lists it: pass
- Check: 6 Tests, packaging and `git diff --check` pass, and both changelogs name the change under Unreleased: pass
- Follow-up: decide: plugins/sdlc/scripts/onboard.py:1871 onboarding setup --init, on... -> notes.md
- Follow-up: note: plugins/context/skills/context-system/scripts/check_links.py:89 the... -> notes.md
