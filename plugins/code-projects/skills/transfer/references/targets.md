# Transfer targets

What changes for each target, after the common steps in the skill. Host features move fast. Re-read the host's own docs when a point is in doubt (`dev-tools:claude-code-projects` keeps the quoted Claude Code docs and the cross-harness table).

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

Steps for the person, in the pickup prompt: clone (`git clone https://github.com/<owner>/<repo>.git`), start `claude` in the folder, paste the prompt and verify the required commits before setup and tests. To continue one cloud session's branch rather than start fresh, `claude --teleport <session-id>` pulls it into the checkout.

Check: the local session reads the instructions mirror on its own when asked "how do PRs merge here?". If it does not, the route from the entry file is missing.

## To Codex

Codex [discovers project guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md) from the repository root down to the working folder. Check `AGENTS.override.md`, then `AGENTS.md`, then configured fallback names in each directory. Repository skills live in `.agents/skills/`. Do not rely on Claude-specific settings, hooks or agents.

1. Preserve existing entry files and route shared rules from `AGENTS.md`. For example, a repository whose `CLAUDE.md` imports `@docs/INTENT.md` or similar needs the same content routed from `AGENTS.md` by a link, because Codex does not follow `@` imports.
2. Check the combined instructions against `project_doc_max_bytes` (32 KiB by default). Route detail out to linked files rather than trimming rules.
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
| GitHub access | check existing access first. For a public read-only clone, no app is needed. If the workflow needs the Claude GitHub App, request access only to the required repositories |
| Repository ownership | if the repository itself moves, transfer it on GitHub (not reversible without the new owner): this is the person's step, never the agent's |
| Project instructions | paste the instructions mirror into the new project's settings; the mirror's header changes its source line to the new project |
| Project files | transfer only required files approved for the new account and its audience. Check license and sharing restrictions first |
| Connectors | add each on the new account and sign in again |
| Secrets | re-enter each by name in the new environment |
| Artifacts and docs | the old account retains ownership. Export or republish only with permission for the new audience, then update the links |
| Scheduled tasks | stage the replacement disabled and test without side effects. At the agreed cutoff, confirm the old task has stopped before enabling the new one. Verify one run per occurrence |
| Memory | memory is per account; carry over only the facts the person chooses, into their homes |
| Attribution | PR attribution and assignees may name a different person or login; the instructions mirror says who the person is by role, not by login, where it can |

Check clone access and the instructions mirror. Only test a branch push or draft PR with explicit authorization for that repository. Otherwise record write access as unverified.

Proof status (2026-12-19): the pickup route for this target is proven only in simulation, two clones of one local bare remote (`tests/test_transfer_proof.py`); a second account, its push access, PR creation and connectors stay unverified live.

## To a fresh session

Same host, same account: a thread that grew too long, a different model, a new thread for the next phase. Host parts stay where they are, so only the session layer moves.

1. Apply the authorization and sharing rules in steps 1–3 to session state alone. Keep the host and repository layout unchanged.
2. Use the [pickup prompt](pickup-prompt.md) with the root entry file, branch and commit details, current work, open decisions and first task. For unfinished work, point to the brief described in `code-projects:memory` under “Start fresh” when the recipient can access it.
3. Give the person the prompt for the new thread. Include a source thread link only if the audience can use it.
4. Use a shorter proof in place of step 7. Compare the new session’s account of current work and its first step with the prompt. Keep the old thread available until this passes.

## Local into a cloud session

Covered by `dev-tools:claude-code-projects` (Prepare a repository, Hand off): VM gaps, setup script, secrets, push rules. Use this skill only for the parts that tool does not cover: the instructions mirror, the inventory, and the five-question proof.
