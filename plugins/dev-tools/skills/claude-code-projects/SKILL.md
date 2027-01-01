---
name: claude-code-projects
description: "Set up a repo for Claude Code cloud sessions and local-cloud handoffs: VM gaps, setup script, secrets, push rules. Use for \"why didn't the cloud session see X\". NOT for scheduling (schedule), CI or AGENTS.md structure (context:context-system)."
---

# Claude Code Projects (cloud sessions)

Claude Code documents a fresh Ubuntu 24.04 VM (x86_64, about 4 vCPU, 16 GB RAM, 30 GB disk) with selected repositories and common toolchains. [Probe the actual image](references/scripts.md#probe-then-pin). Local settings do not travel. Commit what the session needs and arrange an authorized way to save its work before it ends.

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

Read the repo first: entry files, `.claude/`, `.gitignore`, the exclusions at `git rev-parse --git-path info/exclude`, setup docs, and what the user does locally. Then make these changes, each as a proposed diff the user approves. With nobody to ask (a scheduled or delegated run), make the changes, but write every user decision (private data in the cloud, push permission) as **undecided** in the entry and list it for the user; never record a permission nobody gave.

1. **Pre-flight audit.** List what lives only on this machine and decide, per item, to move it into the repo, install it in setup, or declare it local-only:
   - Machine paths: run the first grep in [references/scripts.md](references/scripts.md#pre-flight-checks-to-run-locally) (absolute paths, Homebrew, `~/.claude/skills/...` scripts, borrowed `node_modules`).
   - Rules kept only in memory (`~/.claude/projects/*/memory`) or user `CLAUDE.md`: move the ones the project depends on into the repo entry.
   - User skills, plugin agents and plugin MCP servers the workflow calls.
   - Ignored or excluded data the workflow reads (`.gitignore`, `.git/info/exclude`, e.g. `.sdlc/`), sibling repos, large local captures.
   - Scripts that assume macOS (BSD tools, Homebrew paths, `open`, case-insensitive paths, unpinned interpreters): run the pre-flight greps in [references/scripts.md](references/scripts.md#pre-flight-checks-to-run-locally).
   - Local config: `core.hooksPath`, `.claude/settings.json` allow/deny paths (stale after script moves).
2. **Entry file.** Use `CLAUDE.md` for Claude Code. If `AGENTS.md` is canonical, make `CLAUDE.md` exactly `@AGENTS.md`. Preserve existing instructions in the canonical file.
3. **Skills.** Claude Code discovers only `.claude/skills/<name>/SKILL.md`. If skills live elsewhere in the repo, add relative symlinks (`../../skills/<name>`), not copies. Add `.agents/skills/` links too if Codex or Pi will work here ([cross-harness](references/cross-harness.md)). Repo `.claude/agents/*.md` also travel.
4. **Provisioning, in two places** (the docs' split):
   - **Environment setup** (Claude Code environment settings): give the user only the missing system installs from [this example](templates/environment-setup.sh), or skip it if none are needed. It runs as root before the session within five minutes, without the environment's configured variables. Its files are cached for about two days. Keep it independent of the clone. Use `|| true` only on optional steps.
   - **Repository setup:** copy [cloud-setup.sh](templates/cloud-setup.sh) to `scripts/cloud-setup.sh`, keep needed sections and merge the [SessionStart hook](templates/settings.json) into `.claude/settings.json` without replacing existing settings. Ignore generated `.venv/` and `node_modules/`. From the root run `chmod +x scripts/cloud-setup.sh`, then `bash scripts/cloud-setup.sh` twice and probe the dependency itself each time. Stop on failure. The hook runs only with `CLAUDE_CODE_REMOTE=true`. Project threads and multi-repo sessions skip it, so always check at start. Hook access to configured variables is undocumented.
5. **Second repositories.** Choose **one** way, so there is exactly one working copy: (a) add the repo to the session or project, and it is cloned beside the first, with the entry naming that path; or (b) clone it in the repository script into the path the code expects (`https://github.com/<owner>/<repo>.git`), and do **not** add it to the project. Project threads clone every project repo, so under (b) a project that already lists it has two copies: the entry must name the one to use. Either way the Claude GitHub App must be installed on that repo (or a `/web-setup` token present). Keep a nested private repo ignored by the outer repo; never make it a submodule unless the user wants one.
6. **Entry section.** Add [templates/agents-cloud-section.md](templates/agents-cloud-section.md) to the entry file, filled in: start check, local-only inputs, push rule, outer-repo rule, the interpreter to use.
7. **Guard test.** Copy [test_cloud_setup.py](templates/test_cloud_setup.py) to `tests/test_cloud_setup.py`. Set `SKILLS_DIR = None` for no skills. For Claude alone set `LINK_DIRS = [ROOT / '.claude' / 'skills']`. Run `python3 -B tests/test_cloud_setup.py` (or use the project venv). In a disposable copy remove a link, then point it at a different skill if available. Expect failure for each, then restore and rerun.
8. **Tell the user what only they can do**, with exact names:
   - Paste the system installs, if any, in the environment used by this session or project.
   - Network: keep **Limited** with package managers allowed, and add domains one per line (`*.` matches subdomains); changes reach running sessions within about a minute.
   - Secrets: the owner sets a **network secret** for the exact API host. The proxy adds it outside the VM. Keep values out of files, setup, prompts, logs and cloud variables. If the client requires a local key or the proxy cannot supply the required authentication, leave that step local and report NOT RUN.
   - Grant the GitHub App access to every repo involved.
   - Skills, plugins and connectors that are not in the repo: enable them on claude.ai (cloud sessions load claude.ai-enabled skills; project threads take MCP tools from claude.ai connectors).
   - Repo `.claude/settings.json` `allow` rules and `additionalDirectories` are not applied in cloud sessions (no workspace trust); `deny`/`ask` and `.mcp.json` apply in single-repo sessions only.

## Hand off

- **Into cloud:** confirm GitHub App access and push permission first. Commit and push the reviewed inputs. Terminal `claude --cloud` starts a new task on the current remote branch (one repo). Project threads start from the default branch. Check the required commit is there before starting. Fill in the [handoff prompt](templates/handoff-prompt.md) and run the entry checks first.
- **During cloud work:** work on a separate branch. The sandbox can be reclaimed between turns. With permission, commit and push checkpoints. Otherwise pause and ask before relying on VM storage. Open PRs only on request. Beware auto-fix where comments trigger deploys.
- **Out of cloud:** with Claude Code installed locally, run `claude --teleport <session-id>` in a checkout of the same repo after the branch is pushed. Further edits stay local. Otherwise fetch and switch to the pushed task branch in each clean checkout before updating it. Pulling the default branch misses unmerged work.
- **One writer at a time** for append-only logs, hash-pinned artifacts and anything the user is filling in locally.

## Review checklist

- [ ] `CLAUDE.md` loads the canonical entry; the entry has a cloud section.
- [ ] Every repo skill has a relative `.claude/skills` symlink that resolves to that same skill (and `.agents/skills`, if other harnesses are used); a test enforces it, with a negative control run.
- [ ] System tools in the environment setup script (runs in project threads); repo SessionStart hook gated on `CLAUDE_CODE_REMOTE`; script idempotent; each capability probed, not inferred from a folder's existence.
- [ ] Runtimes pinned in the repo (lockfiles, `.nvmrc`/`engines`, Python minimum); scripts call `.venv/bin/python` or `npx`, not the bare system interpreter; shell scripts are portable between GNU and BSD tools and committed executable.
- [ ] No absolute paths or `~/.claude` dependencies in scripts the workflow runs, or each is declared local-only.
- [ ] Every check reports a missing tool as a failure or "NOT RUN", never a pass.
- [ ] Each companion repo has exactly one working copy (added to the project, or cloned by setup, not both), named in the entry; GitHub App installed on it.
- [ ] Network domains, secrets and plugins needed are listed for the user.
- [ ] Entry and handoff agree on push permission (undecided means ask first), branch only for the outer repo, never merge, never `--no-verify`.
- [ ] Local-only inputs named in the entry so the cloud agent asks instead of guessing.
- [ ] Before the first cloud session, the full check has run on Linux with 4 cores, for example in Docker with `--cpus=4` ([why](references/gotchas.md#running-work)).
- [ ] If pushes are authorized, check the actual task branch against `deny` rules ([why](references/gotchas.md#landing-work)).

## Boundaries

- Privacy: the user decides whether private data goes to cloud sessions; record the decision and date in the entry. Ignored data stays off the VM by default. Never put the user's name or email in external requests from the VM.
- `context:context-system` owns entry-file structure and route trials; `schedule` owns scheduled cloud tasks; CI and publishing pipelines are the project's own.
