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

Run from the project root. Replace each whole placeholder, including its quotes, with one shell-escaped argument (Python `shlex.quote` handles apostrophes). Read `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/run-operations.md` for readiness and recovery.

1. Resolve the handoff and the question before any launch. Split the arguments into a path, if they name one, and the question, if they ask one, then run `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/task_paths.py --root .sdlc dig ['<path>'] [--question '<question>']` (omit absent parts and the brackets, quote the script path if it contains spaces). It writes nothing. Never treat a source file as the handoff yourself.
   - Exit 1 with `no question to investigate`: launch nothing. Ask the user what to explain about that path, then run the command again with the answer. With no person present (`SDLC_HEADLESS=1`, `SDLC_ROLE` set), report the missing question and stop.
   - Any other exit 1: launch nothing, report the error and stop.
   - `mode new`: create the printed `handoff` path per `${CLAUDE_PLUGIN_ROOT}/skills/handoff-format/SKILL.md`, with `source` in `## Context` if printed and the printed `question` in `## Question`. Never edit the source file. Show the user the path.
   - `mode reuse`: use the printed `handoff`. When its `## Question` is not the printed `question`, write that question there first.
2. Use L1. Pass the resolved handoff to `dispatch.py prepare archaeologist` or the Codex runner, never the source.
3. Follow `${CLAUDE_PLUGIN_ROOT}/agents/factory.md` for your host only. Explain the role and level in `<why>`.
   - Codex: use the adapter exchange with `SDLC_BACKEND=codex SDLC_CODEX_TRANSPORT=subagent SDLC_ROUTING_REASON='<why>' "${CLAUDE_PLUGIN_ROOT}/scripts/run.sh" archaeologist L1 '<handoff.md>'`.
   - Claude: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" prepare archaeologist L1 '<handoff.md>' --routing-reason '<why>'`. On success, pass the JSON's `subagent_type`, `name`, `description`, `model`, `prompt`, `run_in_background` unchanged to `Agent`. On completion, use the notice ID and figures (omit missing figures) and the JSON's `dispatch_file` in `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" record '<dispatch_file>' --agent-id '<id>' --tokens <n> --tool-uses <n> --duration-ms <ms>` (stdin only for a missing transcript).
   - After recording on Claude, run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" prune`, then each listed `TaskStop task_id=<name>` followed by `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/dispatch.py" prune --done '<name>'`.
4. If `record` or the runner exits 0, read the file at the printed result path. Report key lines and path, including any `blocked:` question. On failure report the error and available result, `.limit` or log path. Tell the user if the result is wrong. Never redo or extend it yourself.
