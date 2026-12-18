---
id: T-1067
issue: 218
title: "Root README says how plugins reach cloud sessions and Project threads"
type: chore           # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L1     # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2     # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-17
claimed_by: nonoun-author 2026-12-17
branch: lane/T-1067-t1067
worktree: ../nonoun-work.worktrees/T-1067-t1067
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Say once, in the root `README.md` Install section, how the marketplace's plugins reach a Claude Code cloud session and a Claude Project thread, and link it from each plugin README. Context review finding C-G1: no plugin passes (`docs/reports/2026-12-17-context-review.md`, Findings table, [V]).

## Context
- Facts (Claude Code docs, recorded in `plugins/dev-tools/skills/claude-code-projects/references/official-docs.md` and `gotchas.md`; read both): a plugin installed locally does not reach a cloud session; enable it at claude.ai (customize, plugins) for cloud sessions; user-level `~/.claude` skills, memory and settings are not on the cloud machine. Quote only what those files support and cite them; mark anything else [U].
- One home: the root `README.md` Install section. `plugins/brand-design/README.md`, `plugins/rsi/README.md` and `plugins/code-projects/README.md` each get one line linking to it. Do not create READMEs for the four plugins that have none.
- `brand-design`'s README already names run modes for Cowork and a Claude Project (`README.md:372`, `:374`): link, do not repeat.
- Files: `README.md`, the three plugin READMEs.
- outcome metric: plugins whose install docs name the cloud path, before: 0 of 7.

## Acceptance criteria
- `grep -n 'cloud' README.md` shows a line inside the `## Install` section that names where to enable plugins for cloud sessions and cites the dev-tools reference.
- `grep -l 'README.md#install' plugins/brand-design/README.md plugins/rsi/README.md plugins/code-projects/README.md` lists all three.
- `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors.

## Outcome

2026-12-17 · lane: solo L1 · verdict: closed by reason (delivered by the solo agent (level L1); the ticket's own checks and the fanout gates passed; gate: full) · verifier: verifier-L1 (opus) · base: 6ec1ba4b1f7e
- Changed: see commits
- Commits: 105f91e T-1067: README says how plugins reach cloud sessions and Project threads; 0b738ed T-1067: record lane T-1067-t1067
- Check: 1 `grep -n 'cloud' README.md` shows a line inside `## Install` naming where to enable plugins for c...: pass
- Check: 2 `grep -l 'README.md#install' plugins/brand-design/README.md plugins/rsi/README.md plugins/code-pr...: pass
- Check: 3 `python3 plugins/sdlc/scripts/docs_check.py --root .` reports 0 errors: pass
- Follow-up: note: README.md:23 the click path "Add" after "customize, plugins" is not... -> notes.md
