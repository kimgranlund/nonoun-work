---
id: T-0996
title: "Folders get typed ICM files (CONTEXT, INDEX, INSTRUCTIONS, CONTRIBUTING); AGENTS.md and CLAUDE.md stay only at the repo root"
type: feature        # feature | bug | chore | spike | idea
status: done     # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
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

## Plan review
plan review: replan: .sdlc/runtime/tasks/0996-icm-typed-folder-files/plan-reviewer-L1.md (in the lane tree)
plan review: replan: plan: goal coverage: step 5 migrates this repository while the host still runs the installed sdlc 1.6.3, and no step or criterion orders the release against the migration; the plan leaves that choice in its Risks section (planner-L3.md:248). Under the installed scripts `tickets.py check` reports the migrated tree's missing forwarders, and the next `roadmap` (which close and land run) writes them back, so the handoff criterion "no `AGENTS.md` or `CLAUDE.md` remains under `.sdlc/` or `docs/`" cannot hold on main after the ticket closes. Evidence: `cmp` of `plugins/sdlc/scripts/{tickets,onboard,messages,docs_check,dispatch,lanes,roots}.py` against `~/.claude/plugins/cache/nonoun-work/sdlc/1.6.3/scripts/` printed `same` for all seven; in a throwaway worktree at HEAD 1b0d6a496 with `.sdlc/AGENTS.md`, `.sdlc/CLAUDE.md` and the mailbox pair removed, the cached `tickets.py --root .sdlc check` printed `AGENTS.md: forwarder block missing; run tickets.py --root .sdlc roadmap` and `CLAUDE.md: no @AGENTS.md import; run tickets.py --root .sdlc roadmap`, and the cached `tickets.py --root .sdlc roadmap` then left `git status --short` at ` M .sdlc/AGENTS.md` with no deleted path (all four files written back). The spec's own order is dual-read release, writer release, then migration (docs/specs/repo-onboarding/icm-layout.md:162-163, T8 at :204), and `grep -n -i "release before\|version skew\|installed plugin\|release is installed" docs/work/DECISIONS.md` found no ruling. The plan itself predicts that the new D-18 then fires on main after each cached `roadmap` (planner-L3.md:248); that part was not observed, since D-18 does not exist yet.
plan review: replan: step 5: interfaces: Do item 1 runs `migrate-context --apply --path docs/reports/supervisor-live-run/AGENTS.md` for the evidence folder's pair, but `--path` does not lift the evidence folder skip, and step 4's Do never changes that rule (step 4 item 2 covers frozen paths only). Criteria 1 and 5 of step 5 cannot go green with the Do as written. Evidence: `python3 plugins/sdlc/scripts/onboard.py migrate-context --dry-run --path docs/reports/supervisor-live-run/AGENTS.md` on the tree printed `skip docs/reports/supervisor-live-run: report evidence folder`; plugins/sdlc/scripts/onboard.py:1594-1600 returns that skip before it looks at `scope.named`.
plan review: replan: step 2: interfaces: the Do adds `## Typed folder files` to `LAYOUT_TEMPLATE` and also says the existing selftest gates stay unchanged; both cannot hold, and the dependents of `LAYOUT_TEMPLATE` are not named (the Dependents grep covers `render_templates`, `DOCS_CONTEXT_TEMPLATE` and `ROOT_CONTEXT_TEMPLATE` only). A fixture that starts from a fresh `--init` becomes typed, so the step's `check.sh --changed` criterion cannot pass with those gates untouched. Evidence: plugins/sdlc/scripts/onboard.py:616-621 (`LAYOUT_TEMPLATE`); onboard.py:2322-2334, the fresh-init gate, asserts the v2 file list (`CONTRACT_BASE_FILES`), `CONTRACT_VERSION` on the root and docs blocks, and `after == ''` after the root block, which is where the routes block is appended; `grep -c "init=True" plugins/sdlc/scripts/onboard.py` printed 47 call sites (one read, the rest not checked one by one); plugins/sdlc/scripts/docs_check.py:1162 builds its selftest layouts from `onboard.LAYOUT_TEMPLATE`, so D-16 to D-18 turn on in fixtures that hold no routes block.
plan review: replan: plan: goal coverage: step 5 changes the root `AGENTS.md` (the routes block), and the ticket handoff has no scope line that names it, so a land through `lanes.py finish` stops at scope. Evidence: `lanes.scope_text()` on docs/work/0996-icm-typed-folder-files/handoff.md returned `''` and `lanes.named_in(..., 'AGENTS.md')` returned `False`; plugins/sdlc/scripts/lanes.py:1603-1606 stops with `host-loaded root files the <id> handoff does not name`.
plan review: replan: plan: goal coverage: the handoff Goal and its routing criterion name `.sdlc/messages/` as a folder whose entry files the root block declares, but the routes source set (planner-L3.md:40) lists only paths git does not ignore, so a consumer's mailbox `CONTEXT.md` is written, never declared and never checked by D-16. Evidence: a fresh `onboard.py setup --init --yes` plus `tickets.py new` on the tree wrote `.sdlc/messages/CONTEXT.md` and a `.sdlc/messages/.gitignore` holding `*`.
plan review: replan: step 1: acceptance criteria: the step changes three context plugin scripts and one reference, and its only criteria for them are greps; no criterion in step 1 runs the checks that plugin's guidance requires for any change (`python3 scripts/check-packaging.py`, the skill's own tests). The first packaging run is a step 5 guard. Cosmetic, not a replan cause. Evidence: plugins/context/AGENTS.md:33; planner-L3.md:84 and :233.
plan review: replan: step 1: interfaces: `roots.router_target` has no caller in any step's Do, and no script reads a handoff's `router:` value, so step 3 criterion 3 proves the helper and not a reader; its `tickets.py check` conjunct cannot go red on a router value. Cosmetic, not a replan cause. Evidence: plugins/sdlc/scripts/tickets.py:342 (`router` is never validated); `grep -n "router" plugins/sdlc/scripts/*.py` outside tickets.py and roots.py shows only writer and comment lines; `grep -l "^router: .sdlc/AGENTS.md" docs/work/[0-9]*/handoff.md` matched 0 open handoffs.
plan review: decision (maintainer, 2026-12-11): release, then migrate. T-0996 lands the spec, shared names, readers, writers, setup, the root routes block template, the checks and `migrate-context` (planned steps 1 to 4) and does not migrate this repository; a release carrying them is cut and installed, then follow-up ticket T-0999 migrates this repository. The criterion "This repository is migrated" moves to T-0999.
review override: plan-reviewer-L1-2.md: Kim Granlund 2026-12-11: override the second replan; the 3 findings of plan-reviewer-L1-2 go to the step Notes for the builders

## Outcome

2026-12-11 · lane: full L4 · verdict: closed by reason (4 steps built and verified on a different model family (step 1 sonnet L2, steps 2 to 4 fable L3); full check.sh 69 jobs ok in the lane; this repository's migration moved to T-0999) · verifier: verifier-L3 (fable) · base: 9b9dfe70d5ca
- Changed: see commits
- Commits: none
- Check: step-1#1 spec section greps (red): pass
- Check: step-1#2 TYPED_FILES and typed_declared_text (red): pass
- Check: step-1#3 router_target (red): pass
- Check: step-1#4 reader tuples (red): pass
- Check: step-1#5 docs_check on typed fixture (red): pass
- Check: step-1#6 greps (red): pass
- Check: step-1#7 (guard) role generate --check: pass
- Check: step-1#8 (guard) docs_check --root .: pass
- Check: step-1#9 (guard) git diff --quiet over .sdlc/AGENTS.md, CLAUDE.md, CONTEXT.md, messages, docs/layout.md, d...: pass
- Check: step-1#10 (guard) check-packaging.py: pass
- Check: step-1#11 (guard) context unittest suites: pass
- Check: step-1#12 check.sh --changed $SDLC_BASE_SHA: pass
- Check: step-2#1 (red) `CONTRACT_LAYOUT_TEMPLATE` equals the base `LAYOUT_TEMPLATE`, and `LAYOUT_TEMPLATE` is it p...: pass
- Check: step-2#2 (red) fresh `setup --init --yes` writes a typed repo (typed layout, `docs/INDEX.md`, `docs/CONTRI...: pass
- Check: step-2#3 (red) typed repo with `docs/specs/a.md` and `b.md`: `INDEX.md` lists both, `CONTEXT.md` has no ma...: pass
- Check: step-2#4 (red) an undeclared `docs/specs/INSTRUCTIONS.md` gives `error D-16 docs/specs/INSTRUCTIONS.md`: pass
- Check: step-2#5 (red) a routes link to a missing file gives `error D-17 AGENTS.md: ...docs/specs/CONTRIBUTING.md`: pass
- Check: step-2#6 (red) a nested `docs/specs/AGENTS.md` gives `error D-18 docs/specs/AGENTS.md`, and `DOCS_CHECK_SE...: pass
- Check: step-2#7 (guard) a `- CONTEXT.md`-only repo keeps the v2 set after setup and `tickets.py roadmap` (managed...: pass
- Check: step-2#8 (guard) `python3 plugins/sdlc/scripts/docs_check.py --root .`: pass
- Check: step-2#9 (guard) `git diff --quiet "$SDLC_BASE_SHA" -- .sdlc/AGENTS.md .sdlc/CLAUDE.md .sdlc/CONTEXT.md .s...: pass
- Check: step-2#10 `bash plugins/sdlc/scripts/check.sh --changed "$SDLC_BASE_SHA"`: pass
- Check: step-3#1 (red) fresh `setup --init --yes` writes `.sdlc/CONTEXT.md`, `.sdlc/INSTRUCTIONS.md`, the mailbox ...: pass
- Check: step-3#2 (red) after `tickets.py new` and `supervisor.py init` the stage and supervisor `CONTEXT.md` files...: pass
- Check: step-3#3 (red) with no `.sdlc/AGENTS.md` on disk, a handoff whose `router:` names `.sdlc/AGENTS.md` resolv...: pass
- Check: step-3#4 (red) removing the mailbox line from the routes block makes `docs_check.py` fail with `error D-16...: pass
- Check: step-3#5 (red) `onboard.render_routes` gives the same block with and without `.sdlc/messages/` on disk, th...: pass
- Check: step-3#6 (red) `grep -qF 'INSTRUCTIONS.md' plugins/sdlc/skills/ticket/references/layout-and-router.md`: pass
- Check: step-3#7 (guard) a v2 repo (`## Folder contracts`, no `## Typed folder files`) after `setup --init --yes` ...: pass
- Check: step-3#8 (guard) an undeclared repo after `roadmap` keeps the legacy `.sdlc/AGENTS.md` router with `## Sta...: pass
- Check: step-3#9 (guard) `python3 plugins/sdlc/scripts/docs_check.py --root .`: pass
- Check: step-3#10 (guard) `git diff --quiet "$SDLC_BASE_SHA" -- .sdlc/AGENTS.md .sdlc/CLAUDE.md .sdlc/CONTEXT.md .s...: pass
- Check: step-3#11 `bash plugins/sdlc/scripts/check.sh --changed "$SDLC_BASE_SHA"`: pass
- Check: step-4#1 (red) v2 fixture with hand text in `.sdlc/AGENTS.md`, `migrate-context --apply`, typed end state,...: pass
- Check: step-4#2 (red) dry run names `.sdlc/AGENTS.md` and writes nothing: pass
- Check: step-4#3 (red) rerun is a no-op (amended text, `git add -A` before the first apply): pass
- Check: step-4#4 (red) `git archive HEAD` copy of this repository migrated with `--path docs/reports/supervisor-li...: pass
- Check: step-4#5 (guard) `python3 plugins/sdlc/scripts/docs_check.py --root .`: pass
- Check: step-4#6 (guard) `python3 plugins/sdlc/scripts/tickets.py --root .sdlc check`: pass
- Check: step-4#7 (guard) tree guard over `.sdlc/AGENTS.md .sdlc/CLAUDE.md .sdlc/CONTEXT.md .sdlc/messages docs/lay...: pass
- Check: step-4#8 (guard) `! python3 plugins/sdlc/scripts/onboard.py check 2>&1 | grep -vE '^(current |present |siz...: pass
- Check: step-4#9 (guard) `git diff --quiet "$SDLC_BASE_SHA" -- 'plugins/*/AGENTS.md' 'plugins/*/CLAUDE.md' 'docs/w...: pass
- Check: step-4#10 (guard) `python3 scripts/check-packaging.py >/dev/null && git diff --check "$SDLC_BASE_SHA" -- .`: pass
- Check: step-4#11 (guard) `bash plugins/sdlc/scripts/check.sh`: pass
- Follow-up: note: plugins/sdlc/skills/handoff-format/SKILL.md says "nearest non-root... -> notes.md
- Follow-up: fix-now: plugins/sdlc/scripts/onboard.py:3627 the T-0980 "own layout, no... -> notes.md
- Follow-up: decide: plugins/sdlc/skills/onboard/SKILL.md:54 the standing managed-block... -> notes.md
- Follow-up: decide: .sdlc/runtime/tasks/0996-icm-typed-folder-files/step-2/red-checkpoi... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:3061 the typed .sdlc/CONTEXT.md... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:3016 the Folder layout text now... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/tickets.py:2951 .sdlc/by-hand.md line 48 in a... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/fanout.py:1766 generated_files lists the... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/onboard.py:1619 _sdlc_changes renders the... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/onboard.py:1694 a fresh init now also reports... -> notes.md
- Follow-up: decide: .sdlc/runtime/tasks/0996-icm-typed-folder-files/step-3/red-checkpoi... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/steps.py:827 no red checkpoint was recorded... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/onboard.py:2182 SDLC_ROUTERS and SDLC_PAIRS do... -> notes.md
- Follow-up: note: .sdlc/runtime/tasks/0996-icm-typed-folder-files/step-4/handoff.md:3... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/onboard.py:2598 a rerun that writes nothing... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/onboard.py:1838 TYPED_AFTER is the literal... -> notes.md
