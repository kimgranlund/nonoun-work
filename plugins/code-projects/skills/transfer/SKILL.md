---
name: transfer
description: "Package a Claude Code project to move it to another place: a claude.ai project to local Claude Code or Codex, to another account or sign-in, or to a fresh session. Use for 'move this project', 'hand this off to Codex'. NOT for cloud VM setup (dev-tools:claude-code-projects) or an sdlc task brief (sdlc:handoff)."
---

# Transfer a project

A project lives in more places than its repository. The code travels with `git clone`; the project instructions, project memory, project files, threads, artifacts, connectors, environment settings and scheduled tasks stay with the host and the account. A transfer moves what can travel, writes down what cannot, and proves the receiving session can work without asking the person anything it was already told.

The one rule: **the repository is the bundle.** Durable material approved for the repository’s audience goes there, once, in its home (`code-projects:memory`, The homes table), so that any harness that can clone the repository can pick the project up. Only the moment-in-time state (what is in flight, what is waiting, what the person must redo) goes into a pickup prompt, and that prompt is not committed.

## When to use

| Move | Read next |
|---|---|
| A claude.ai project to a local Claude Code session | [targets](references/targets.md#to-local-claude-code) |
| Any project to Codex (or Pi, or any harness that reads `AGENTS.md`) | [targets](references/targets.md#to-codex) |
| To another claude.ai account, organization or GitHub sign-in | [targets](references/targets.md#to-another-account-or-sign-in) |
| To a fresh session on the same host (a thread that grew too long, a new model) | [targets](references/targets.md#to-a-fresh-session) |
| A local repository into a cloud session | `dev-tools:claude-code-projects` (Hand off), then step 6 here |

## What lives where

Sort every part of the project into one of three layers before moving anything.

| layer | travels with | examples (claude.ai project) | how it moves |
|---|---|---|---|
| Repository | `git clone` | code, `CLAUDE.md`/`AGENTS.md`, entry files, `.claude/skills`, `.claude/agents`, hooks, decisions, the Facts list | check that the target can fetch each required commit |
| Host | the account and the product | project instructions, project memory, project files, threads and chat, artifacts and docs, connectors, environment (setup script, network, secrets), scheduled tasks, enabled plugins and skills, PR subscriptions, the GitHub App install | mirror the durable parts into the repository; list the rest as steps for the person |
| Session | one running session | uncommitted edits, unpushed commits, a thread's checklist, what it waits on, a PR it was driving | record ownership, location and next steps in the pickup prompt |

A host part never moves by copying a host export into the repository whole. Each fact goes to its one home, and the receiving side links to it.

## Steps

### 1. Name the move
Write one line: source, target, and whether the source keeps working afterwards. Three shapes:
- **Move**: the source stops. The repository becomes the only source of truth.
- **Fork**: both keep working. Name which side owns the instructions mirror and which side writes `main`; two writers of the same file is the main way a transfer goes wrong.
- **Visit**: the target works for a while and the work comes back. Treat it as a fork with an end date.

Start read-only. A request to transfer a project grants no blanket permission to publish, merge, message others or change accounts and schedules. Follow existing authorization for each action and destination. Otherwise, prepare the handoff and list pending actions for the person. For a fresh session on the same host, follow [the shorter route](references/targets.md#to-a-fresh-session) now.

### 2. Inventory
List, for this project, every item in the Host and Session rows above, with where it is now. Read, don't guess:
- Project instructions: the session context or the project settings.
- Memory: on or off. Review only project facts within the authorized scope.
- Project files: list the shared folder (on claude.ai, `/mnt/project-files/`).
- Threads: open threads, what each waits on, and every open PR with its owner thread (`gh api --paginate 'repos/<owner>/<repo>/pulls?state=open'`).
- Artifacts and docs the project links to, by title and link.
- Connectors and plugins the workflow calls; scheduled tasks and their schedules.
- Environment: setup script, network policy, the names (never values) of secrets.
- Repository: `git status`, unpushed branches (`git log --branches --not --remotes --oneline`), stashes, worktrees.

Keep the inventory private and uncommitted. Mark inaccessible sources unknown. Before staging or sharing anything, compare the source and destination audiences, including repository readers and the recipients of the prompt. Share only approved material. For restricted inputs, give a safe description of the access needed and leave the contents at the source.

### 3. Freeze the session layer
- Preserve dirty worktrees, stashes and other sessions’ branches. Commit and push only authorized changes on an owned branch after reviewing the staged diff for private content. Record unshared work as source-only.
- Record the owner and next step of each relevant PR. Merge only a specifically authorized PR that passes project review. The target must renew any needed PR subscription.
- Use each thread’s latest status. Flag missing information for follow-up.

### 4. Mirror the host layer into the repository
Prepare one scoped change under the repository’s lane rules. Open a PR only if authorized. Put each item in its home; create no home the repository's profile does not ask for (`code-projects:context`, Profiles and local conventions).

| host item | repository home |
|---|---|
| Project instructions | a mirror file routed from the root entry file (NOISE: `INSTRUCTIONS.md`), with a header line naming the source and date, and saying which side changes first. A fork names its owner side here |
| Project memory (when on) | route approved facts through `code-projects:memory` using the target’s memory setting and designated Facts home |
| A decision made in chat or on a card | a decision record, if it is not one already |
| Project files that are inputs to the code (fixtures, patches, plans) | the folder that uses them, or a plan under the repository's docs; large binaries and screenshots stay out and are listed in the pickup prompt |
| Artifacts and docs | links from the doc that owns the topic; a link stays valid only while the account can open it, so note the owner |
| Scheduled tasks | one line each in the instructions mirror: schedule, prompt summary, report-only or not |
| Connectors, plugins, skills the work needs | a "Needs" list in the root entry file or its setup section: name and what for |
| Environment setup | `scripts/cloud-setup.sh` or the repository's setup script (`dev-tools:claude-code-projects`, Prepare) |

Never commit a secret, a token, a personal email, a session link meant only for the person, or the contents of project memory that the person did not choose to share.

Follow the owner named in the header. While the host owns the instructions, update the mirror and its date when they change. On a permanent move, record who maintains the instructions after cutover.

### 5. Adapt to the target
Each harness reads different files and has different limits. Follow the target's section in [targets](references/targets.md). The common points:
- Claude Code reads `CLAUDE.md`; Codex and Pi read `AGENTS.md`. Preserve local conventions. For a new shared layout, use canonical `AGENTS.md` and a `CLAUDE.md` that imports `@AGENTS.md`.
- Skills: one real copy, linked into `.claude/skills/` and `.agents/skills/` (`dev-tools:claude-code-projects`, `references/cross-harness.md`).
- Rules that live only in a host feature (claude.ai project instructions, a Claude hook, a permission rule) do not bind another harness. Anything critical is backed by a test or a git hook.
- Tool names that only one harness has (`post_message`, `request_decision`, `subscribe_pr_activity`) are rewritten in the mirror as what to do, not which tool does it, or labelled with the harness they belong to.

### 6. Write the pickup prompt
Fill [the pickup prompt](references/pickup-prompt.md). It is the only part of the transfer that holds moment-in-time state, so it carries:
- what to read first (the root entry file, the instructions mirror, the Facts list), by path;
- for each unmerged branch, even without a PR: credential-free remote, branch, commit SHA and how to retrieve it. Flag missing access and source-only edits;
- where the work stands: merged since the last known point, open PRs with their next step, open threads by goal;
- open decisions and what each waits on, by link to where they are asked;
- what the person must do on the target side, with exact names (install the GitHub App, add a connector, re-enter a secret by name, enable a plugin);
- the first task, with its acceptance check, or two or three next options for the person to pick;
- the start check: clone, setup, tests, and what to report when something is missing.

Deliver it to the person as text they can paste, and save a copy only if authorized for that audience. Keep the copy outside the repository where the source project keeps files (on claude.ai, under `handoff/<date>-<target>/` in the project files). Do not commit it: it is out of date the moment the next PR merges.

### 7. Prove it on the target
Give a fresh target session only the repository and the pickup prompt. It must answer these without further hints and show that the required checks pass:
1. What is this project for, and which principles bind every change?
2. How does work run here: lanes, reviews, who merges?
3. What is in flight, and what should I do first?
4. What may I not do without the person?
5. Which checks run before a push, and do they pass here?

Run it as the context route test does (`code-projects:context`, route test): a fresh agent, no hints, and its reads recorded. Verify the target can retrieve each required commit. Trace standing rules to repository files, current work to the pickup prompt and test results to the target run. Correct the source that failed. Mark missing required work or unrun checks unverified. When no target session can be started from here, say so, give the person the five questions to paste after the prompt, and mark the transfer unverified.

### 8. Close the source
- **Move**: keep the source available until the target passes. With authorization, say in the source project which repository commit the transfer is current to; resolve or set aside its threads; leave scheduled tasks off or delete them only with the person's go-ahead (deleting is not reversible).
- **Fork or Visit**: record who owns the instructions mirror and `main` in the mirror header, with the date and any visit end date.
- Say in the last message what was mirrored where, what the person still has to do, and whether step 7 passed.

## What does not transfer, ever

- Chat and thread history. Summarize what a later session needs into its home; the history itself stays.
- Secrets. Name them; the person re-enters each on the target.
- Artifact and doc ownership. Links work only while the owning account can share them; a move to another account re-publishes or exports what must survive.
- Approvals. A person's approval in the source project covers the work it named there. A mirror documents workflow rules. Check authorization separately for the target.
- Memory the person keeps private. Ask before copying a fact from memory into a committed file.

## Worked example: NOISE, claude.ai project to local Claude Code (2026-12-18)

Done by hand before this skill existed. Step 4 was one Quick PR (noise #148) adding `INSTRUCTIONS.md`, the project instructions verbatim under a header naming the claude.ai settings as the source, routed from `AGENTS.md` and `INDEX.md` so `check:index` saw it. Principles, decisions and operating facts were already in `docs/INTENT.md`, `docs/decisions/` and the Facts list in the root `CONTEXT.md`, so nothing else needed mirroring. The pickup prompt pointed at the entry files, the open PRs and the open decisions, listed two or three next options, and gave the clone and `npm ci` steps. What the manual pass missed and this skill adds: the inventory of project files and scheduled tasks, the owner line for a fork, and the five-question proof.

## Checklist
- The move is named as move, fork or visit, with the owner of `main` and the mirror.
- Every host and session item in the inventory is mirrored, finished, or listed for the person.
- No secret, private memory or personal detail is committed.
- The target harness finds the entry file, the skills and the setup script it reads.
- The pickup prompt names remaining actions and stays outside the repository.
- Record the five answers or the same-host fresh-session check. Mark incomplete proof unverified and say why.
