---
id: T-1254
slug: worktree-lifecycle
title: "chore: sdlc: Standardize .wt worktrees and branch cleanup"
type: chore           # feature | bug | chore | spike | idea
status: done        # proposed | ready | claimed | paused | blocked | done | dropped (build progress lives in /board)
size: L3             # L1 | L2 | L3 | L4 (L5 reserved)
priority: P2         # P1 | P2 | P3
depends: []          # T-NNNN, file:<path>, cap:<name>; e.g. [T-0002]
created: 2026-12-21
claimed_by: nonoun-author 2026-12-21
branch: lane/T-1254-t1254
worktree: ../nonoun-work.worktrees/T-1254-t1254
issue: 595
budget_usd: 60
router: .sdlc/CONTEXT.md  # how to claim and close this ticket
---

## Goal

Give Codex, Claude Code and contributors one predictable place for project-managed worktrees and one safe way to retire completed work. For a checkout at `~/Projects/element-capture/`, a picker ticket should open in `~/Projects/element-capture.wt/T-1234-fix-picker/` on `lane/T-1234-fix-picker`.

## Intent

- Make the default `{project-folder-name}.wt/{worktree-name}/` discoverable before an agent runs `git worktree add`.
- Let maintainers see which trees and branches can be retired, which must stay and why.
- Keep existing projects usable without moving anything on upgrade. Host-controlled sandbox placement is outside this policy.

## Context

A review of sibling folders under `~/Projects` found mixed conventions. For example, `nonoun-work-iconographer` was a clean linked checkout with an open PR. The primary checkout was on a branch with a merged PR. Both needed to stay. A folder name, a clean status or a merged PR alone cannot establish eligibility.

The shared resolver already exists. On main at `9807f128`, running `python3 plugins/sdlc/scripts/wtroot.py root` in an ordinary unconfigured checkout returns `<project>.worktrees/`. Project-directed sessions can also bypass it by choosing their own sibling paths. Build on `wtroot.py`, `lanes.py` and `migrate-worktrees.sh`. Preserve the ownership and locking safeguards from #71 and #97.

## Steering Codex

Separate the two creation paths in onboarding.

- **Desktop Worktree mode.** The app creates the checkout when the chat starts, normally under `$CODEX_HOME/worktrees` with detached HEAD. [Settings → Worktrees → Worktree root](https://learn.chatgpt.com/docs/environments/git-worktrees) changes the managed root. [Settings → Git](https://learn.chatgpt.com/docs/developer-settings) controls branch naming. The docs do not establish a per-project path template or control over generated leaf names. Keep app-owned worktrees separate and leave their lifecycle to Codex. A repo prompt cannot retroactively choose the initial directory.
- **Exact project layout.** Start in Local or CLI. Have the project helper open or reuse the lane, then work in the returned checkout. Put the durable routing rule in the repo's [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md) and offer an optional personal fallback in `~/.codex/AGENTS.md`. Replace the current hard-coded `.worktrees/` guidance in this repo. Do not silently edit global settings. Instructions steer the agent. The helper validates the operation.

## Steering Claude Code

- **Project-managed work.** Keep the shared instructions in `AGENTS.md` and the existing `@AGENTS.md` import in this repo’s `CLAUDE.md`. Provide an optional [user-level Claude Code example](https://code.claude.com/docs/en/memory) for `~/.claude/CLAUDE.md`. Never require access to a contributor’s home directory or change global files during setup.
- **Standalone example.** For a checkout at `~/Projects/element-capture/`, resolve `fix-picker` to `~/Projects/element-capture.wt/fix-picker/` on `claude/fix-picker`. Codex would use `codex/fix-picker` at the same path. These are alternatives. If another owner occupies the path, report the conflict and leave both refs and the checkout untouched.
- **Ticket work.** Both agents use the project’s lane manager and branch policy. For example, an SDLC ticket uses `lane/T-1234-fix-picker` without an extra agent prefix. Preserve configured roots and bare layouts.
- **Host-managed work.** If Claude Code has already created an isolated checkout, stay there. Do not open a second tree, rename its branch, migrate it or sweep it. Respect the host’s lifecycle regardless of where it placed the checkout. Offer `/context all` as an optional manual check of loaded instructions.

## Shared instructions for participating repos

> Before creating a branch or worktree, inspect project instructions, `git worktree list --porcelain`, local changes and lane records. Stay in a host-managed checkout. Otherwise, reuse only a matching task and owner. Use the project resolver and opener where configured. If a required helper or destination is unavailable, report the blocker without choosing a fallback directory.
>
> Honor explicit project conventions first. For standalone work needing isolation, use `<primary-checkout-parent>/<project-folder-name>.wt/<short-kebab-name>/` with `claude/<short-kebab-name>` for Claude Code or `codex/<short-kebab-name>` for Codex. Check path and branch conflicts and report the resolved path, branch and base before editing. Never force reuse or reset existing work.
>
> Preview cleanup and explain each keep/remove decision. Recheck ownership, completion, exact merge evidence, activity and local data before removal. Use the project cleanup command or unforced `git worktree remove`. Never recursively delete trees or prune globally. Local branch deletion requires an explicit request and a separate safety check after successful removal. Leave remote branches alone.

## Acceptance criteria

- [ ] **Codex onboarding.** Ship copyable Local/CLI commands and a fresh-session read-only probe asking for the controlling instructions, owner, proposed path, branch, base and command without creating anything. Demonstrate the expected answers for a new task, an existing matching lane and an app-owned detached checkout. Cover these decisions in `python3 plugins/sdlc/scripts/lanes.py selftest` with disposable fixtures. Assert no new tree or branch for the latter two and no fallback sibling when the configured root is blocked. No Codex session is required for automated verification.
- [ ] **Claude Code onboarding.** Include a read-only example for the same probe in Claude Code. Extend `python3 plugins/sdlc/scripts/lanes.py selftest` with local fixtures for standalone `claude/fix-picker`, a matching registered task, a ticket with an explicit branch, and a host-owned Claude checkout. Assert no extra lane on reuse, no double prefix and no host tree changes on open or sweep. Use an existing Codex-owned `fix-picker` as a negative control. The Claude attempt must fail without changing the path, refs or ownership. No live Claude session is required.
- [ ] **Placement.** Resolve the sibling root from the primary checkout's actual folder name, including from a linked tree. Respect existing `worktree_root` and `lanes_root` overrides, bare-repo layouts and reserved temporary subdirectories. A checkout named differently from its remote still gets the local folder name. Prove with `python3 plugins/sdlc/scripts/wtroot.py selftest` including a linked invocation that would otherwise produce nested roots.
- [ ] **Creation and reuse.** Document and enforce a single mapping for ticket lanes (`lane/T-1234-fix-picker` → `T-1234-fix-picker`), live lanes (`lane/fix-picker` → `fix-picker`) and standalone work (`codex/fix-picker` or `claude/fix-picker` → `fix-picker` by default). Honor explicit branch policy and retain integration, release and detached scratch conventions. Record owner, ticket where applicable, canonical path, branch, base commit and integration target. Reuse only a matching registration. Reject invalid refs, traversal, symlink escapes, occupied paths and branch conflicts without resetting anything. Cover a conflicting owner and an existing branch in `python3 plugins/sdlc/scripts/lanes.py selftest`.
- [ ] **Cleanup preview.** A repo-scoped `lanes.py sweep` dry run lists path, branch, tip, target, owner and a remove/keep reason. Require a completed, owned, clean linked tree and proof its current tip landed in the recorded target. Accept ancestry or verified merge evidence for that exact head and target after squash/rebase. Keep unknown or stale cases, including a new commit after merge. Exercise these cases with local Git histories and stub PR data in `python3 plugins/sdlc/scripts/lanes.py selftest`.
- [ ] **Safe apply.** Recheck eligibility at `--apply`. Protect primary checkouts, active claims, processes, open PRs, locks, staged, unstaged, untracked or user-owned ignored files, unrelated clones, manual trees, host-managed trees and unknown detached trees. Keep temporary cleanup under its existing owner. Use `git worktree remove` without force. Delete a local branch only by explicit opt-in after successful removal if still at the verified tip, unprotected, unused and safely deletable. Never delete remote refs or run a global prune. Prove with `python3 plugins/sdlc/scripts/lanes.py selftest` and `python3 plugins/sdlc/scripts/wtroot.py owner-selftest` including a dirty-after-preview race, a failed removal and a second apply with zero changes.
- [ ] **Compatibility.** Discover legacy roots, including `<project>.worktrees/`. Offer explicit preview-first migration of eligible managed trees via `git worktree move`, updating records only after success. Never infer ownership from a sibling name. Verify a collision, an active tree, an unmanaged sibling and an idempotent rerun with `bash plugins/sdlc/scripts/migrate-worktrees.sh --selftest`.

## Implementation plan

1. **L1 · Define the contract.** Update the resolver, naming examples, agent onboarding and bare-repo guidance together. Keep the shared repo instructions and Claude import in sync. Provide optional global examples for both agents. Give Codex and Claude Code copyable commands to locate, open, inspect and finish a tree. Distinguish project-controlled creation from host-owned sessions.
2. **L2 · Route creation and migration.** Use the shared resolver and registration checks at each creation entry point. Extend legacy discovery and opt-in migration. Apply standalone prefixes only after resolving explicit project policy and host ownership. Add disposable Git fixtures for path precedence, cross-agent collisions and reuse.
3. **L2 · Unify retirement checks.** Share eligibility logic between close, sweep preview and apply. Add the protections and negative cases above. Run all listed selftests and show one dry-run transcript covering a completed tree, an active tree and host-owned trees for both agents.

## Scope

- Files: `plugins/sdlc/**`, `docs/**`, `plugins/dev-tools/skills/git-bare-repo-setup/SKILL.md`, `.sdlc/INSTRUCTIONS.md`, `.sdlc/by-hand.md`, `CHANGELOG.md`, and the host-loaded files that carry the old path: `AGENTS.md`, `.claude/agents/nonoun-author.md`
- Decided at review: `close` and `finish` name one lane, so they stay explicit requests that remove it behind an archive ref. Sharing the ignored-file and process checks with them is T-1262.

## Constraints

Use disposable local repositories and fixture metadata for verification. No live account, CI run, tag push or changes to contributors' existing worktrees are required.


## Outcome

2026-12-21 · lane: solo L3 · verdict: closed by reason (delivered by the solo agent (level L3); one independent batched verifier passed before the merge; gate: full) · verifier: verifier-L3 (fable) · base: 2a45da459315
- Changed: see commits
- Commits: f43fc51 T-1254: record the lane choice (T-1254); 173625e T-1254: record lane T-1254-t1254
- Check: 1 Codex onboarding: pass
- Check: 2 Claude Code onboarding: pass
- Check: 3 Placement: pass
- Check: 4 Creation and reuse: pass
- Check: 5 Cleanup preview: pass
- Check: 6 Safe apply: pass
- Check: 7 Compatibility: pass
- Follow-up: decide: plugins/sdlc/scripts/lanes.py:1334 close, finish and the fanout... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/lanes.py:1318 do_close carries the lane... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/check.sh:64 the criteria name the unsharded... -> notes.md
- Follow-up: note: plugins/sdlc/references/worktrees.md:5 every copyable command... -> notes.md
- Follow-up: note: plugins/sdlc/scripts/wtroot.py:301 the run-folder sweep that... -> notes.md
- Follow-up: note: docs/work/1254-worktree-lifecycle/handoff.md:63 the backticked... -> notes.md
- Follow-up: decide: plugins/sdlc/scripts/fanout.py:1383 a global git worktree prune... -> notes.md
