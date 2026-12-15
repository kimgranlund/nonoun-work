# Cloud session gotchas

Each entry: symptom, cause, fix. Provenance: **documented** (Claude Code docs, checked 2026-12-13), **observed** (seen in a cloud session, with date), **observed locally** (seen on a local machine, applies to cloud by the same mechanism), **unverified** (reported reasoning, not yet seen). Promote or delete entries as evidence arrives.

## What the VM has

- **User-level setup is absent** (documented). `~/.claude/skills`, the plugins cache, auto-memory (`~/.claude/projects/*/memory`) and user `CLAUDE.md` are not on the VM. Rules kept only in memory are lost; plugin agent types (e.g. `brand-design:*`) and plugin MCP servers do not exist. Fix: move project rules into the repo entry; repo `.claude/skills` and `.claude/agents` travel. Skills and plugins enabled on claude.ai do load (documented); plugins enabled only in user settings do not. Whether project-declared plugins (`extraKnownMarketplaces`, `enabledPlugins`) install is **unverified**; probe at session start.
- **`AGENTS.md` alone is not loaded** (documented behaviour). Fix: `CLAUDE.md` = `@AGENTS.md`.
- **Ignored and excluded files never arrive.** `.gitignore`d data and `.git/info/exclude` entries (sdlc often excludes `.sdlc/`, so tickets, roadmap and notes are missing) are absent. Fix: commit what the cloud needs, or declare it local-only in the entry.
- **Local git config does not travel** (by mechanism). `core.hooksPath` is unset in a fresh clone, so pre-commit guards do not run. Fix: `git config core.hooksPath .githooks` in setup.
- **Absolute paths break** (observed locally). `/Users/...`, `~/.claude/skills/<x>/scripts/...`, another repo's `node_modules`. Fix: pre-flight grep; vendor small stdlib checkers or install them.

## Setup and hooks

- **Hooks do not run in multi-repository sessions or project threads** (documented; observed 2026-12-13). Project threads also skip repo permission rules and `.mcp.json`, and can skip repo skills, agents and commands. Fix: put system installs in the environment setup script; the entry's start check calls the repository script by hand.
- **Repo `allow` rules and `additionalDirectories` are ignored** in cloud sessions (documented: no workspace trust).
- **Environment setup script limits** (documented): 5 minutes, no environment variables yet, cached about two days; background services (databases, `docker compose up`) are not cached and start per session.
- **Preinstalled browser of the wrong version** (observed 2026-12-13). A `chromium*` folder under `PLAYWRIGHT_BROWSERS_PATH` satisfied a folder check, but Playwright wanted another build: `Executable doesn't exist at /opt/pw-browsers/...`. Fix: probe a real launch.
- **Default "Limited" network blocks downloads** (documented default; observed 2026-12-13). `cdn.playwright.dev` and `playwright.download.prss.microsoft.com` returned 403. Fix: user adds domains in the environment's network settings. Others projects may need (unverified): `registry.npmjs.org`, `cdn.jsdelivr.net`, `fonts.googleapis.com`, `fonts.gstatic.com`.
- **Project threads may use a different environment** (observed 2026-12-13). A project's threads ran under the built-in Limited environment, not the user's own Default environment that has the allowlist. Fix: set the environment for the project itself, then re-check the network from inside a thread.
- **Duplicate clones of a companion repo** (observed 2026-12-13). Project threads already clone every repo in the project as a sibling folder, and a setup script that also clones it into a nested folder creates two working copies. A commit in the wrong one is lost or forks history. Fix: the entry file names exactly one working copy. Don't symlink the two together if scripts use `relative_to(REPO)`.
- **A setup script that always prints "done" hides failures** (observed 2026-12-13). Fix: collect failures as the script goes, finish with a list of them, and exit non-zero (the hook wrapper still uses `|| true`).
- **Second private repo not reachable** unless the Claude GitHub App is installed on it or a `/web-setup` token exists (documented). Fix: setup warns with the repo name; entry says to stop and ask.
- **The image's browser is not the pinned one** (observed 2026-12-13). Chrome for Testing in the image is a different build from the one Playwright pins, and it wraps text differently. Don't fall back to it silently. Fix: record the renderer version (e.g. `browser.version()`) in the build record, so a freshness check catches a renderer change instead of hiding it in the output hashes.
- **Absolute paths in generated records** (observed 2026-12-13). Records that store absolute locators break on every machine change, and copying from an older record mixes roots that point nowhere. Fix: write paths relative to the repo root (`path.relative_to(ROOT).as_posix()`), and have the validator fail on any path that is absolute or doesn't resolve.
- **Checks that skip a missing tool pass silently.** Fix: report "tool not installed" as failure or "NOT RUN".

## Running work

- **One shell call is capped at 600 s** (observed locally). Long gates must be split (run per part, under a lock if parallel).
- **Sub-agents die on network blips** (observed locally, `ENOTFOUND`). Record the empty result and re-dispatch.
- **sdlc lanes and claims are local** (by mechanism). Lane worktrees live outside the repo and vanish with the VM; `refs/sdlc/claims/*` are local refs invisible to other machines unless pushed. Lanes need `lane_setup` (e.g. `npm ci`) for dependencies. Plugin scripts live under a versioned cache path: reference `${CLAUDE_PLUGIN_ROOT}`, never the path.
- **GitHub API writes are refused; reads answer** (observed 2026-12-14). In a project thread, `tickets.py new` with `ticket_store: github` failed with `gh: Write access to this GitHub API path is not permitted through this proxy. ... (HTTP 403)`; REST reads (listing issues) worked. Cause: the cloud GitHub proxy refuses REST writes (POST, PATCH, DELETE), not only GraphQL. So nothing that creates, edits, claims or closes an issue, posts a report or creates a remote ref works from the cloud. Fix: keep issue-store tickets and issue posting in a local session; in the cloud, commit and push a branch instead. For a new ticket, sdlc's `tickets.py new` writes a draft under `docs/work/drafts/` (the work root's `drafts/`) in place of the refused issue: fill it in, commit and push it on the `claude/...` branch, and after the merge a local session runs `tickets.py drafts --apply` to file it with its id and issue.
- **Interactive local pages** (forms served on `127.0.0.1` for the user to fill in) cannot be used from the cloud. Keep human-in-the-loop flows local.
- **Publishing** (observed locally). Non-interactive `npm publish` asks for a browser login; tag-triggered OIDC publishing fails with E404 until a trusted publisher is configured per package. Leave publishing to CI or the owner.

## Landing work

- **The VM pauses between turns and is reclaimed after inactivity** (documented). Uncommitted work can be lost, and background shells and subagents are not restored. Commit and push work in progress on long tasks.
- **Landing path differs.** Cloud sessions push a `claude/...` branch and may open a PR; repos with fast-forward-only main (sdlc) must say in the entry which path applies. The agent never merges; the user does.
- **Concurrent edits.** Append-only logs conflict when local and cloud both append; hash-pinned artifacts refuse to apply after a rebuild. Pull first, append last, one writer at a time; do not rebuild pages the user is filling in locally.
- **Generated views drift.** Run the repo's generators and checks before committing.
- **Stale local clone.** After cloud work, pull every repo locally before editing.

## Secrets and privacy

- Environment variables and the setup script are readable by anyone using the environment (documented). Put keys in **network secrets** (injected by the proxy for named hosts, never visible on the VM), never in the repo or variables; serve dev pages without keys when screenshotting (`API_KEY= node serve...`).
- Transcripts are stored so sessions can be reopened, under the account's retention terms (commercial: 30 days); deleting a session removes its data; zero-data-retention organizations cannot use cloud sessions (documented). Record the user's decision to allow private data, with its date, in the entry.
