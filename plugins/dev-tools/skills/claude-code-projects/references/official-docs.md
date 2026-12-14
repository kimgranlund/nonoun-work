# What the Claude Code docs say about cloud sessions

Quoted from the docs on 2026-12-13. Docs change, so re-read the linked page before relying on a quote, and update this file and its date when one differs. There is no dedicated best-practices page for cloud sessions. The [docs map](https://code.claude.com/docs/en/claude_code_docs_map.md) lists every page.

Pages: [cloud-environments](https://code.claude.com/docs/en/cloud-environments) · [claude-code-on-the-web](https://code.claude.com/docs/en/claude-code-on-the-web) · [web-quickstart](https://code.claude.com/docs/en/web-quickstart) · [claude-projects](https://code.claude.com/docs/en/claude-projects) · [data-usage](https://code.claude.com/docs/en/data-usage)

Not read yet: the [security](https://code.claude.com/docs/en/security) page, the settings-in-cloud-sessions section, and the self-hosted environment pages.

## The VM

- "each session gets a fresh virtual machine (VM) running Ubuntu 24.04 on x86_64 ... with your repository cloned and common toolchains pre-installed." (cloud-environments)
- **Preinstalled:**
  - Python, with pip, uv, pytest and ruff
  - Node 22 (the default) and Node 24
  - Ruby 3.1 to 3.3, PHP 8.3, Java 21, Go, Rust, C/C++
  - Docker, PostgreSQL 16, Redis 7.0
  - Chrome for Testing
  - git, gh, jq, ripgrep
- "Toolchains outside this list, such as the .NET SDK, aren't pre-installed ... Install them with a setup script."
- "approximate resource ceilings that may change over time: 4 vCPUs, 16 GB of RAM, 30 GB of disk."
- **Not documented:** an image ID or version.

## Setup script vs SessionStart hook

- "Use a setup script to provision the VM itself: toolchains and CLI tools that aren't pre-installed. Use a SessionStart hook for project setup that should run everywhere, cloud and local, like `npm install`."
- **Setup scripts:**
  - "run as root on Ubuntu 24.04, so `apt install` and most language package managers work."
  - They must "Finish within five minutes".
  - "The environment's variables aren't set yet".
- **Caching:**
  - "Anthropic snapshots the filesystem and reuses that snapshot." "The cache expires, after roughly two days."
  - Background processes, such as databases or `docker compose up`, are not cached; start them in each session.
- **Debugging a failed setup script:** "add `set -x` at the top of the script", and append `|| true` to commands that aren't critical. (web-quickstart)
- **Telling cloud from local:** the docs' pattern is `if [ "$CLAUDE_CODE_REMOTE" != "true" ]; then`. "the session VM's environment carries that variable as `true`, it's never `true` locally."
- **When hooks don't run:**
  - "a session with several repositories doesn't load hooks from any repository's `.claude/settings.json`"
  - "a cloud thread in a project doesn't run hooks from a repository's `.claude/settings.json`, whatever the number of repositories."
  - User-level SessionStart hooks in `~/.claude/settings.json`: "don't expect them in the cloud."

## What carries over

| Item | Cloud | Note |
|---|---|---|
| Repo `CLAUDE.md` | Yes | "Part of the clone" |
| Repo `.claude/skills/`, `agents/`, `commands/`, `rules/` | Yes | "Part of the clone"; project threads "can skip" them |
| Repo `.mcp.json` | Single-repo sessions only | Not in project threads |
| Repo `.claude/settings.json` hooks and `deny`/`ask` rules | Single-repo sessions only | Not in project threads |
| Repo `allow` rules, `additionalDirectories` | No | "These need workspace trust, which the session starts without" |
| User `~/.claude/CLAUDE.md` | No | "Lives on your machine, not in the repo." |
| User `~/.claude/skills/`, agents, commands | No | "Commit them to the repo's .claude/ directory instead." |
| Plugins enabled only in user settings | No | Enable on claude.ai instead |
| `claude mcp add` at local or user scope | No | Written to `~/.claude.json` |
| Server-managed settings | Yes | "Fetched from Anthropic's servers when the session starts." |

- "Cloud sessions automatically load skills you enable on claude.ai."
- Plugins: "Select Add on a plugin to turn it on for your claude.ai account."
- "cloud threads get their MCP tools from the connectors on your claude.ai account."
- "To make your own configuration available in cloud sessions, commit it to the repo."

## Network

- **Access levels:**
  - None: "No outbound network access".
  - Limited: "The default allowlist of package registries, GitHub, and cloud SDKs while Allow package managers is checked, plus any domains you list".
  - Full: "Any domain".
- "A new environment starts at Limited with Allow package managers checked."
- "list one domain per line in the Allowed domains field. A leading `*.` matches every subdomain."
- "Each environment has its own allowed-domains list; there's no organization-level allowlist". An owner can create a shared environment that carries a standard list.
- "existing sessions follow the new setting within about a minute."
- The older names Trusted and Custom now open as Limited.

## Secrets

- "Anyone who uses the environment can read its environment variables and setup script."
- **Network secrets:**
  - "The key is stored outside the session's VM, and Anthropic's agent proxy adds it to requests for the hosts you list".
  - "the key doesn't appear in the session's environment variables."
  - Available on Pro, Max, Ultra, Team and Enterprise plans; not in self-hosted environments.
- **Shared environments:** "Don't include secrets in its variables, because every member's sessions read them."
- **Format:** variables use ".env format, one KEY=value pair per line."
- **GitHub credentials:** "git credentials and signing keys stay outside the sandbox, and a proxy authenticates on the session's behalf." (claude-code-on-the-web)

## Repositories

- "You can add multiple repositories to work across them in one session." (web-quickstart)
- "`--cloud` works with a single repository at a time."
- "Every cloud thread starts with the code and CLAUDE.md of the repositories you add to the project." (claude-projects)
- **Private repos:** cloning one needs the Claude GitHub App installed on that repo, or a `/web-setup` token.
- **Where repo-specific rules go:** "Rules about one repository, such as its build commands, belong in that repository's CLAUDE.md, which every cloud thread reads when the repository is part of the project."

## Branches and PRs

- "Claude clones the GitHub repository you select into an isolated virtual machine, makes changes, and pushes a branch for you to review."
- "Each task gets its own session and its own branch." Project threads "work on a new branch, started from the repository's default branch."
- **Opening a PR:** "Click Create PR. Claude Code creates the pull request with a generated title and description." A draft PR is an option.
- "A cloud thread's sandbox pauses between turns ... uncommitted changes can be lost. On long tasks, ask Claude to commit and push work in progress." (claude-projects)
- **Auto-fix:**
  - "Claude receives GitHub events for the PR including new review comments and CI check failures."
  - "consider disabling auto-fix for repositories where a PR comment can deploy infrastructure or run privileged operations."
- **Not documented:** a branch-naming convention for cloud sessions.

## Moving between terminal and cloud

- "session handoff is one-way: you can pull cloud sessions into your terminal with `--teleport`, but you can't push an existing terminal session to the cloud."
- "The cloud VM clones your current directory's GitHub remote at your current branch, so push first if you have local commits."
- **Teleport requirements:** run it from "a checkout of the same repository, not a fork", and "The branch from the cloud session must have been pushed to the remote."
- "The terminal gets its own copy of the session: new work there stays local and doesn't appear in the cloud session."
- Inside a session, `/teleport` replies with the exact `claude --teleport <session-id>` command to run.
- There is no `--remote` flag; the flags are `--cloud` and `--teleport`.

## Lifetime and retention

- "after a few minutes without activity, a session's VM pauses with its files saved, and a paused VM can later be reclaimed."
- **What comes back when a session is reopened:** conversation history is restored. Background work that was still running is not, including shell commands and subagents.
- **Closing the tab:** the session keeps running "until Claude finishes the current task, then idles."
- "Deleting a session permanently removes the session and its data." Archiving only hides it.
- **Retention:**
  - It depends on the account type; standard commercial retention is a "30-day retention period". (data-usage)
  - "Anthropic stores the session transcript so you can return to the session later."
  - Organizations with zero data retention "cannot use `/web-setup` or other cloud session features."

## Tips from the docs

- **Plan before sending work to the cloud:** use plan mode, then "save the plan to the repo, commit, and push so the cloud VM can clone it". To run tasks in parallel, start each with its own `--cloud` command. (claude-code-on-the-web)
- **Write specific requests:** "Name the file or function ... is better than 'fix tests'", paste the error output, and describe the expected behaviour. (web-quickstart)
