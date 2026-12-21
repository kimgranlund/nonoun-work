---
name: dig
description: "Explain why code is the way it is: history, decisions, landmines, from git history."
argument-hint: "<handoff.md|path|question>"
allowed-tools: Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py:*), Bash(python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py:*), Agent, Read, Write, Edit, Grep, Glob, AskUserQuestion
---

**Codex host:** Before following this workflow, read the Codex adapter at `${CLAUDE_PLUGIN_ROOT}/skills/sdlc/SKILL.md` and apply its tool, argument, path, and process translations. Claude Code follows the workflow below directly.

Arguments: `$ARGUMENTS`

## Arguments

| Argument | Meaning | Default | Example |
|---|---|---|---|
| `<handoff.md\|path\|question>` | A task handoff to reuse, or the source path (with its question, when given) or the question a new handoff is created from | - | `why does close rename the folder` |

When launching a role, pass `dispatch.py prepare --routing-reason "<why>"` (or set `SDLC_ROUTING_REASON`) with a short explanation of the chosen role and level (user selection, task scope, or escalation evidence). `dispatch.py prepare` (Codex: `run.sh`) reads it and records the resolved model and effort separately. Read run operations at `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/run-operations.md` for readiness and interrupted-attempt recovery.

1. Resolve the handoff and the question before any launch. Split the arguments into a path, if they name one, and the question, if they ask one, then run from the project root `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc dig [<path>] [--question '<question>']` (leave out the part that is absent; single-quote each value). It writes nothing. Never treat a source file as the handoff yourself.
   - Exit 1 with `no question to investigate`: launch nothing. Ask the user what to explain about that path, then run the command again with the answer. With no person present (`SDLC_HEADLESS=1`, `SDLC_ROLE` set), report the missing question and stop.
   - Any other exit 1: launch nothing, report the error and stop.
   - `mode new`: create the printed `handoff` path per `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/SKILL.md`, with the printed `source` path in `## Context` and the printed `question` in `## Question`. Never edit the source file. Show the user the path.
   - `mode reuse`: use the printed `handoff`. When its `## Question` is not the printed `question`, write that question there first.
2. Resolve the level. Always L1.
3. Dispatch the archaeologist at `<level>` on `<handoff.md>` (the resolved `handoff` path) from the project root, the three steps of `${CLAUDE_PLUGIN_ROOT}/agents/factory.md` ("How you run roles"): `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prepare archaeologist <level> <handoff.md>` runs the gates and prints the dispatch JSON; an `Agent` call passes its `subagent_type`, `name`, `description`, `model`, `prompt`, and `run_in_background` unchanged; `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py record <dispatch_file> --agent-id <id> --tokens <n> --tool-uses <n> --duration-ms <ms>`, with the figures from the completion notice and nothing on stdin (stdin only when the role's transcript is missing), reads the result itself, validates and records the result. On Codex run `SDLC_BACKEND=codex ${CLAUDE_PLUGIN_ROOT}/scripts/run.sh archaeologist <level> <handoff.md>` instead. Claude: after `record`, run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py prune`, make each `TaskStop task_id=<name>` call it lists, then `prune --done <name>`; a finished sub-agent stays an idle teammate until stopped.
4. On success `record` exits 0 and prints the result path. Read it and report the key lines in a few bullets plus the path. On failure (`record` exit 1 or 3), report the error and the result or `.limit` file path (Codex: the log path).

Do not redo or extend the agent's work yourself. If the result is wrong, rerun at a higher level or tell the user.
