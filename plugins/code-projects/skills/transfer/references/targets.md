# Transfer targets

What changes for each target, after the common steps in the skill. Checked 2026-12-19; host features move fast, so re-read the host's own docs when a point is in doubt (`dev-tools:claude-code-projects` keeps the quoted Claude Code docs and the cross-harness table).

## To local Claude Code

The local session gets the repository and nothing from the claude.ai project.

| claude.ai project has | local session has instead |
|---|---|
| Project instructions in the session context | the instructions mirror, read only if a route leads to it: link it from the root entry file |
| Project files at `/mnt/project-files/` | nothing; the person downloads what the work needs, or it was moved into the repository in step 4 |
| Threads, the coordinator, decision cards, checklists | one terminal session; questions go in chat; the instructions mirror says how questions to the person are asked, without tool names |
| Connectors on claude.ai | local MCP servers the person configures (`claude mcp add`), or none |
| Plugins enabled on claude.ai | `/plugin install` from the same marketplace, or the repository's `.claude/settings.json` `enabledPlugins` |
| The GitHub App, `gh api` only | the person's own `gh` sign-in, with GraphQL and porcelain (`gh pr`) |
| Environment setup script and network policy | the person's machine: give the setup steps from the repository's setup script |
| Auto mode and project permission rules | the person's local permission mode and `.claude/settings.json` |

Steps for the person, in the pickup prompt: clone (`git clone https://github.com/<owner>/<repo>.git`), run the setup script, run the tests, start `claude` in the folder, paste the prompt. To continue one cloud session's branch rather than start fresh, `claude --teleport <session-id>` pulls it into the checkout.

Check: the local session reads the instructions mirror on its own when asked "how do PRs merge here?". If it does not, the route from the entry file is missing.

## To Codex

Codex reads `AGENTS.md` from the repository root down to the working folder, up to 32 KiB in total, and skills from `.agents/skills/`. It never reads `CLAUDE.md`, `.claude/settings.json`, Claude hooks or `.claude/agents/`.

1. Make `AGENTS.md` canonical and `CLAUDE.md` exactly `@AGENTS.md`. If `CLAUDE.md` holds rules today, move them into `AGENTS.md` first; a repository whose `CLAUDE.md` imports `@docs/INTENT.md` or similar needs the same content routed from `AGENTS.md` by a link, because Codex does not follow `@` imports.
2. Check the size: the concatenated `AGENTS.md` chain under 32 KiB. Route detail out to linked files rather than trimming rules.
3. Link each repository skill into `.agents/skills/<name>` as a relative symlink to its one real copy.
4. Rules that only a Claude hook or a Claude permission rule enforces: back each critical one with a test or a git hook, or write it in `AGENTS.md` as a rule and say it is not enforced in Codex.
5. Codex cloud: the setup script has internet and is cached; the agent phase has none by default. Every download happens in setup. Set the environment's setup script to the repository's own script (`bash scripts/cloud-setup.sh`).
6. Subagents defined in `.claude/agents/*.md` do not exist in Codex. Where the instructions mirror says "the reviewer is a separate session", say how to get one in Codex (a second task), or say the rule does not hold there.
7. The pickup prompt names `AGENTS.md`, not `CLAUDE.md`, and asks Codex to report which entry files it loaded.

Check: start Codex in the repository and ask it to list the instructions it loaded and the skills it can see.

## To another account or sign-in

Nothing account-bound moves. The repository does, if the new account can reach it.

| item | what the person does |
|---|---|
| GitHub access | connect GitHub for the new account and install the Claude GitHub App on every repository involved (or have an owner install it) |
| Repository ownership | if the repository itself moves, transfer it on GitHub (not reversible without the new owner): this is the person's step, never the agent's |
| Project instructions | paste the instructions mirror into the new project's settings; the mirror's header changes its source line to the new project |
| Project files | download from the old project, upload to the new one; only what the work still needs |
| Connectors | add each on the new account and sign in again |
| Secrets | re-enter each by name in the new environment |
| Artifacts and docs | they stay owned by the old account; republish or export the ones the work links to, and update the links in one PR |
| Scheduled tasks | recreate each from its line in the instructions mirror; turn the old one off only after the new one has run once |
| Memory | memory is per account; carry over only the facts the person chooses, into their homes |
| Attribution | PR attribution and assignees may name a different person or login; the instructions mirror says who the person is by role, not by login, where it can |

Check: the new account's first session can clone, push a `claude/` branch, open a draft PR, and read the instructions mirror.

## To a fresh session

Same host, same account: a thread that grew too long, a different model, a new thread for the next phase. Host parts stay where they are, so only the session layer moves.

1. Freeze the session layer (skill step 3).
2. Write the pickup prompt with only the state sections; the reading list is the root entry file.
3. In a claude.ai project, the new thread is started by the coordinator; send it the pickup prompt and name the old thread by link. Resolve the old thread once the new one confirms it has the state.
4. Skip step 7's full proof; ask the new session to restate what is in flight and its first step, and compare.

## Local into a cloud session

Covered by `dev-tools:claude-code-projects` (Prepare a repository, Hand off): VM gaps, setup script, secrets, push rules. Use this skill only for the parts that tool does not cover: the instructions mirror, the inventory, and the five-question proof.
