---
name: claude-code-projects
description: Prepare a repository for Claude Code cloud sessions (Claude Code Projects, cloud agents, project threads) and hand work between local and cloud sessions without losing it. Covers what the cloud VM does and does not have (repo files only - no ~/.claude skills, plugins, memory or ignored data), the CLAUDE.md/AGENTS.md entry, repo-local skills, a cloud-only SessionStart setup script that probes real capabilities, second private repositories, network allowlists, scripts that must run on both macOS and Linux (shell, Python, Node), secrets, push/PR rules for a discarded VM, sdlc tickets in the cloud, and a paste-ready handoff prompt. Use for "set up this repo for cloud sessions", "can I continue this in the cloud", "write a handoff prompt for a cloud session", "why didn't the cloud session see X", or reviewing a cloud setup. NOT for scheduling cloud tasks (schedule), GitHub Actions or CI design, or general AGENTS.md structure (context:context-system).
---

# Claude Code Projects (cloud sessions)

A cloud session is a fresh Ubuntu 24.04 VM (x86_64, about 4 vCPU, 16 GB, 30 GB disk) with the selected repositories cloned and common toolchains preinstalled (Python with uv, Node 22/24, Go, Rust, Java, Docker, Postgres, Redis, Chrome for Testing, git, gh, jq, ripgrep). Nothing from `~/.claude` arrives. Everything it needs must be in the repo or installed by the repo; everything it makes must be pushed before it ends.

Source of truth: the Claude Code docs, [cloud-environments](https://code.claude.com/docs/en/cloud-environments), [claude-code-on-the-web](https://code.claude.com/docs/en/claude-code-on-the-web), [claude-projects](https://code.claude.com/docs/en/claude-projects); quoted in [references/official-docs.md](references/official-docs.md) (checked 2026-12-13); re-read the page when a point is in doubt. The docs' own summary: to make your configuration available in cloud sessions, commit it to the repo.

This skill ships in the `dev-tools` plugin, so a cloud session sees it only when that plugin is available there (enabled on claude.ai or installed by the repo). Use it locally to prepare a repo; the in-session rules it produces go into the repo's own entry file, where the cloud agent reads them either way.

## Route

| Open question | Do |
|---|---|
| Prepare a repo, or review one already prepared | [Prepare](#prepare-a-repository), then the [checklist](#review-checklist) |
| The repo must also work in Codex or Pi (or any harness reading `AGENTS.md` and `.agents/skills`) | [references/cross-harness.md](references/cross-harness.md) |
| What do the Claude Code docs say (quotes, links, what loads where) | [references/official-docs.md](references/official-docs.md) |
| Something was missing or failed in a cloud session | [references/gotchas.md](references/gotchas.md) |
| A script, shell command, Python or Node file must run both locally and in the cloud | [references/scripts.md](references/scripts.md) |
| Move work between local and cloud | [Hand off](#hand-off), using [templates/handoff-prompt.md](templates/handoff-prompt.md) |

## Prepare a repository

Read the repo first: entry files, `.claude/`, `.gitignore`, `.git/info/exclude`, setup docs, and what the user does locally. Then make these changes, each as a proposed diff the user approves. With nobody to ask (a scheduled or delegated run), make the changes, but write every user decision (private data in the cloud, push permission) as **undecided** in the entry and list it for the user; never record a permission nobody gave.

1. **Pre-flight audit.** List what lives only on this machine and decide, per item, to move it into the repo, install it in setup, or declare it local-only:
   - Machine paths: run the first grep in [references/scripts.md](references/scripts.md#pre-flight-checks-to-run-locally) (absolute paths, Homebrew, `~/.claude/skills/...` scripts, borrowed `node_modules`).
   - Rules kept only in memory (`~/.claude/projects/*/memory`) or user `CLAUDE.md`: move the ones the project depends on into the repo entry.
   - User skills, plugin agents and plugin MCP servers the workflow calls.
   - Ignored or excluded data the workflow reads (`.gitignore`, `.git/info/exclude`, e.g. `.sdlc/`), sibling repos, large local captures.
   - Scripts that assume macOS (BSD tools, Homebrew paths, `open`, case-insensitive paths, unpinned interpreters): run the pre-flight greps in [references/scripts.md](references/scripts.md#pre-flight-checks-to-run-locally).
   - Local config: `core.hooksPath`, `.claude/settings.json` allow/deny paths (stale after script moves).
2. **Entry file.** Claude Code reads `CLAUDE.md`; it reads `AGENTS.md` only when no `CLAUDE.md` exists. If `AGENTS.md` is canonical, make `CLAUDE.md` exactly `@AGENTS.md`.
3. **Skills.** Claude Code discovers only `.claude/skills/<name>/SKILL.md`. If skills live elsewhere in the repo, add relative symlinks (`../../skills/<name>`), not copies. Add `.agents/skills/` links too if Codex or Pi will work here ([cross-harness](references/cross-harness.md)). Repo `.claude/agents/*.md` also travel.
4. **Provisioning, in two places** (the docs' split):
   - **Environment setup script** (set in the cloud environment's settings, by the user; start from [templates/environment-setup.sh](templates/environment-setup.sh)): installs what the VM lacks (apt packages, browsers, CLIs). Runs as root before the session, must finish within 5 minutes, sees no environment variables, and its result is snapshotted and reused for about two days. This is the only setup that runs in **project threads and multi-repo sessions**, which skip repository hooks. Give the user the exact lines to paste; append `|| true` to non-critical commands and debug with `set -x`. Keep it independent of the repo (the docs do not say whether the repo is cloned yet when it runs).
   - **Repository script plus SessionStart hook**: adapt [templates/cloud-setup.sh](templates/cloud-setup.sh) and [templates/settings.json](templates/settings.json) for project setup (venv, `npm ci`, companion clone, git hooks). The hook is gated on `CLAUDE_CODE_REMOTE=true` even though the docs suggest hooks for setup that runs everywhere: locally the user runs setup deliberately, and an unattended `npm ci`/clone/pull at every local session start would rewrite a working tree mid-task. Drop the gate only for steps that are cheap and safe locally. Whether the hook sees the environment's variables is undocumented; probe before gating a step on one. Since hooks are skipped in project threads and multi-repo sessions, the entry's start check runs the script by hand. Keep it idempotent; probe capabilities by using them; warn with the fix.
5. **Second repositories.** Choose **one** way, so there is exactly one working copy: (a) add the repo to the session or project, and it is cloned beside the first, with the entry naming that path; or (b) clone it in the repository script into the path the code expects (`https://github.com/<owner>/<repo>.git`), and do **not** add it to the project. Project threads clone every project repo, so under (b) a project that already lists it has two copies: the entry must name the one to use. Either way the Claude GitHub App must be installed on that repo (or a `/web-setup` token present). Keep a nested private repo ignored by the outer repo; never make it a submodule unless the user wants one.
6. **Entry section.** Add [templates/agents-cloud-section.md](templates/agents-cloud-section.md) to the entry file, filled in: start check, local-only inputs, push rule, outer-repo rule, the interpreter to use.
7. **Guard test.** Adapt [templates/test_cloud_setup.py](templates/test_cloud_setup.py) into the repo's test suite, then prove it bites: remove one skill symlink and confirm the test fails, then restore.
8. **Tell the user what only they can do**, with exact names:
   - Paste the environment setup script.
   - Network: keep **Limited** with package managers allowed, and add domains one per line (`*.` matches subdomains); changes reach running sessions within about a minute.
   - Secrets: never in environment variables or the setup script (anyone using the environment can read them). Use **network secrets**, which the proxy injects for named hosts without exposing the key to the VM.
   - Grant the GitHub App access to every repo involved.
   - Skills, plugins and connectors that are not in the repo: enable them on claude.ai (cloud sessions load claude.ai-enabled skills; project threads take MCP tools from claude.ai connectors).
   - Repo `.claude/settings.json` `allow` rules and `additionalDirectories` are not applied in cloud sessions (no workspace trust); `deny`/`ask` and `.mcp.json` apply in single-repo sessions only.

## Hand off

- **Into cloud:** the repo needs a GitHub remote (create it and install the Claude GitHub App first if there is none). Commit and push first; the VM clones the remote at the current branch, so local commits and plans must be pushed (the docs suggest planning locally, saving the plan in the repo and pushing it). Give the user the filled [handoff prompt](templates/handoff-prompt.md). The first cloud message runs the entry file's start checks and reports what is missing.
- **During cloud work:** each task works on its own branch from the default branch. The sandbox pauses between turns and can be reclaimed, losing uncommitted work: commit and push work in progress on long tasks, not only at the end. PRs come from the session's Create PR button or on request; be wary of PR auto-fix on repos where a comment can trigger deploys.
- **Out of cloud:** `claude --teleport <session-id>` pulls a cloud session into a local checkout of the same repo (its branch must be pushed); the local copy then diverges. Otherwise `git pull` and pull each companion repo before editing. Terminal-to-cloud is one-way: `claude --cloud` starts a new cloud task from the current repo, one repository at a time.
- **One writer at a time** for append-only logs, hash-pinned artifacts and anything the user is filling in locally.

## Review checklist

- [ ] `CLAUDE.md` loads the canonical entry; the entry has a cloud section.
- [ ] Every repo skill has a resolving `.claude/skills` symlink (and `.agents/skills`, if other harnesses are used); a test enforces it, with a negative control run.
- [ ] System tools in the environment setup script (runs in project threads); repo SessionStart hook gated on `CLAUDE_CODE_REMOTE`; script idempotent; each capability probed, not inferred from a folder's existence.
- [ ] Runtimes pinned in the repo (lockfiles, `.nvmrc`/`engines`, Python minimum); scripts call `.venv/bin/python` or `npx`, not the bare system interpreter; shell scripts are portable between GNU and BSD tools and committed executable.
- [ ] No absolute paths or `~/.claude` dependencies in scripts the workflow runs, or each is declared local-only.
- [ ] Every check reports a missing tool as a failure or "NOT RUN", never a pass.
- [ ] Each companion repo has exactly one working copy (added to the project, or cloned by setup, not both), named in the entry; GitHub App installed on it.
- [ ] Network domains, secrets and plugins needed are listed for the user.
- [ ] Push rules stated in the entry as the user's standing permission: which repos the agent pushes, branch-only for the outer repo, never merge, never `--no-verify`.
- [ ] Local-only inputs named in the entry so the cloud agent asks instead of guessing.

## Boundaries

- Privacy: the user decides whether private data goes to cloud sessions; record the decision and date in the entry. Ignored data stays off the VM by default. Never put the user's name or email in external requests from the VM.
- `context:context-system` owns entry-file structure and route trials; `schedule` owns scheduled cloud tasks; CI and publishing pipelines are the project's own.
