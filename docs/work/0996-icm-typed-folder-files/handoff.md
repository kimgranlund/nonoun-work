---
id: T-0996
title: "Folders get typed ICM files (CONTEXT, INDEX, INSTRUCTIONS, CONTRIBUTING); AGENTS.md and CLAUDE.md stay only at the repo root"
type: feature        # feature | bug | chore | spike | idea
status: claimed     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L4             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-11
claimed_by: nonoun-author 2026-12-11
branch: lane/T-0996-t0996
worktree: ../nonoun-work.worktrees/T-0996-t0996
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---
## Goal
Every folder that sdlc onboarding writes (`.sdlc/`, its subfolders such as `.sdlc/messages/`, and the `docs/` tree) gets typed ICM files in place of the `AGENTS.md` + `CLAUDE.md` pair: `CONTEXT.md` (purpose and routes, kept), `INDEX.md` (generated contents list), `INSTRUCTIONS.md` (rules for an agent working in the folder) and `CONTRIBUTING.md` (how to add or change a file there), each written only when the folder needs it. `AGENTS.md` and `CLAUDE.md` remain only at the repository root, where the hosts load them. Routing is done from there: the root `AGENTS.md` (which the root `CLAUDE.md` imports) declares each subfolder's entry files by type (for example `.sdlc/`: `CONTEXT.md`, `INSTRUCTIONS.md`; `docs/specs/`: `CONTEXT.md`, `INDEX.md`), and an agent reaches a subfolder's entry file only through that declaration.

## Intent
- Routing is declared at the root (maintainer, 2026-12-11): subfolder entry files are found through the root `CLAUDE.md`/`AGENTS.md` routes, never by host auto-load.
- The maintainer chose this on 2026-12-11 (`docs/work/DECISIONS.md`): the three typed files plus `CONTEXT.md`, host files at the root only, and one ticket for the whole change rather than a spec ticket first.
- It reverses the recommendation in `docs/specs/repo-onboarding/icm-layout.md` (the `.sdlc/AGENTS.md` item, line ~215) to keep `.sdlc/AGENTS.md` as a generated router.
- Lane: full chain, not solo. Reason: cross-cutting scope over about 15 scripts, the onboarding templates, a migration and this repository's own tree (L4).

## Context
- Writers and readers that name `AGENTS.md` (count of mentions): `tickets.py` 245 (the router stamp ~:3252 and allow lists ~:951, :969, :4485), `onboard.py` 217 (template sets v1 and v2, `CONTRACT`, `migrate-context`), `messages.py` 58, `supervisor.py` 31, `docs_check.py` 31, `steps.py` 28, `dispatch.py` 16, `lanes.py` 15, `reorg.py` 13, `roots.py` 9 (~:158), `plan_check.py` 9, `inventory.py` 6, `fanout.py` 5, `check.py` 4, `verify_scope.py` 3.
- 740 handoffs carry `router: .sdlc/AGENTS.md`; closed ones are write-once.
- `docs/` already moved to `CONTEXT.md` per folder (T-0920, T-0921; `onboard.py migrate-context`). This ticket extends that path rather than starting a new one.
- Host loading: Claude Code loads a nested `CLAUDE.md` on first read in its folder, and Codex loads `AGENTS.md` up the tree; neither loads the typed files. The root entry's routes and the planner's `### Read first` carry folder rules instead (`icm-layout.md`, the loading section).
- `plugins/context` skills (`context-system`, `icm-architect`, `context-fog-of-war` `audit.py:26` and `diagnostics.py:201`) state or read entry-file names and must accept the typed files.

## Acceptance criteria
- `docs/specs/repo-onboarding/icm-layout.md` states the four file types, what each holds, when each is written, the root-only host rule, and the migration; the superseded `.sdlc/AGENTS.md` recommendation is marked as changed with the 2026-12-11 decision.
- `onboard.py setup` on a fresh throwaway repo writes no `AGENTS.md` or `CLAUDE.md` below the root, and writes the typed files the spec names for `.sdlc/`, `.sdlc/messages/` and `docs/`.
- The root `AGENTS.md` holds a generated routing block (a managed block `onboard.py setup` refreshes) that declares, per subfolder, which typed entry files exist and when to read each; the root `CLAUDE.md` imports the root `AGENTS.md`, so both hosts get the same routes.
- A check (docs_check or onboard check) fails when a typed entry file below the root is not declared in the root routing block, and when the block declares a file that does not exist; each failure has an observed red run on a mutated copy.
- An explicit migrate command (extending `migrate-context`) moves an existing repo's `.sdlc/` and subfolder pairs to the typed files with a dry-run plan and `--apply`, carrying hand-written text; a rerun is a no-op.
- `tickets.py`, `roots.py`, `messages.py`, `steps.py`, `dispatch.py`, `lanes.py`, `docs_check.py` and the other readers accept the new router path, and still read a handoff whose `router:` names `.sdlc/AGENTS.md`.
- This repository is migrated: no `AGENTS.md` or `CLAUDE.md` remains under `.sdlc/` or `docs/`; the plugin folders' pairs are out of scope.
- A negative control: a check (docs_check or onboard check) reports a nested `AGENTS.md` written by sdlc in a migrated repo, and a mutated copy without the check does not.
- `bash plugins/sdlc/scripts/check.sh` (full) passes.

## Constraints
- Do not rewrite closed handoffs; the old router path stays readable.
- Keep the v1 template set frozen for undeclared repos, as T-0920 did; only a declared or migrated repo renders the new set.
- Plugin folders (`plugins/*/AGENTS.md` + `CLAUDE.md`) in this repository are not changed by this ticket.
